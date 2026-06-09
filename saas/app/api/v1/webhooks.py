from datetime import datetime, timezone
from typing import Annotated

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from supabase import Client

from app.config import Settings, get_settings
from app.core.email_service import EmailService
from app.core.repositories import tenants as tenant_repo
from app.deps import get_supabase_admin

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

PLAN_FROM_PRICE: dict[str, str] = {}  # populated at runtime from settings

PLAN_LIMITS = {
    "starter": {"max_brands": 5, "max_members": 3},
    "growth":  {"max_brands": 25, "max_members": 999},
}


@router.post("/stripe", response_model=dict)
async def stripe_webhook(
    request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")

    try:
        event = stripe.Webhook.construct_event(payload, sig, settings.STRIPE_WEBHOOK_SECRET)
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid Stripe signature")

    # Idempotency — skip already-processed events
    existing = (
        db.table("billing_events")
        .select("id")
        .eq("stripe_event_id", event["id"])
        .maybe_single()
        .execute()
    )
    if existing and existing.data:
        return {"data": {"status": "already_processed"}, "error": None}

    # Store event
    db.table("billing_events").insert({
        "stripe_event_id": event["id"],
        "event_type": event["type"],
        "payload": event.to_dict(),
    }).execute()

    # Dispatch
    etype = event["type"]
    # Convert StripeObject → plain dict so handlers can use .get()
    data = event.to_dict()["data"]["object"]

    if etype == "checkout.session.completed":
        _handle_checkout(db, settings, data)
    elif etype == "customer.subscription.updated":
        _handle_sub_updated(db, settings, data)
    elif etype == "customer.subscription.deleted":
        _handle_sub_deleted(db, data)
    elif etype in {"invoice.payment_succeeded", "invoice.paid"}:
        _handle_invoice_paid(db, settings, data)
    elif etype == "invoice.payment_failed":
        _handle_invoice_failed(db, settings, data)

    return {"data": {"status": "ok"}, "error": None}


def _get_tenant_by_customer(db: Client, customer_id: str) -> dict | None:
    result = (
        db.table("tenants")
        .select("*")
        .eq("stripe_customer_id", customer_id)
        .maybe_single()
        .execute()
    )
    return result.data if result else None


def _handle_checkout(db: Client, settings: Settings, session: dict) -> None:
    tenant_id = session.get("metadata", {}).get("tenant_id")
    if not tenant_id:
        return

    updates = {
        "cc_collected": True,
        "stripe_sub_id": session.get("subscription"),
        "stripe_customer_id": session.get("customer"),
    }
    from uuid import UUID
    tenant_repo.update_tenant(db, UUID(tenant_id), updates)


def _handle_sub_updated(db: Client, settings: Settings, sub: dict) -> None:
    customer_id = sub.get("customer")
    tenant = _get_tenant_by_customer(db, customer_id)
    if not tenant:
        return

    price_id = sub["items"]["data"][0]["price"]["id"] if sub.get("items") else None
    plan = "starter"
    if price_id == settings.STRIPE_GROWTH_PRICE_ID:
        plan = "growth"
    elif price_id == settings.STRIPE_STARTER_PRICE_ID:
        plan = "starter"

    limits = PLAN_LIMITS.get(plan, PLAN_LIMITS["starter"])
    sub_ends_at = None
    if sub.get("current_period_end"):
        sub_ends_at = datetime.fromtimestamp(sub["current_period_end"], tz=timezone.utc).isoformat()

    from uuid import UUID
    tenant_repo.update_tenant(db, UUID(tenant["id"]), {
        "plan": plan,
        "stripe_sub_id": sub["id"],
        "sub_ends_at": sub_ends_at,
        "cc_collected": True,
        **limits,
    })


def _handle_sub_deleted(db: Client, sub: dict) -> None:
    customer_id = sub.get("customer")
    tenant = _get_tenant_by_customer(db, customer_id)
    if not tenant:
        return
    from uuid import UUID
    tenant_repo.update_tenant(db, UUID(tenant["id"]), {
        "plan": "cancelled",
        "max_brands": 0,
        "max_members": 0,
    })


def _handle_invoice_paid(db: Client, settings: Settings, invoice: dict) -> None:
    customer_id = invoice.get("customer")
    tenant = _get_tenant_by_customer(db, customer_id)
    if not tenant:
        return

    period_end_ts = invoice.get("period_end")
    period_end_iso = datetime.fromtimestamp(period_end_ts, tz=timezone.utc).isoformat() if period_end_ts else None

    db.table("invoices").insert({
        "tenant_id": tenant["id"],
        "stripe_invoice_id": invoice["id"],
        "amount_cents": invoice.get("amount_paid", 0),
        "currency": invoice.get("currency", "usd"),
        "status": "paid",
        "invoice_url": invoice.get("hosted_invoice_url"),
        "period_start": datetime.fromtimestamp(
            invoice["period_start"], tz=timezone.utc
        ).isoformat() if invoice.get("period_start") else None,
        "period_end": period_end_iso,
    }).execute()

    # Get owner email and send receipt
    owner = (
        db.table("memberships").select("users(email)")
        .eq("tenant_id", tenant["id"]).eq("role", "owner")
        .maybe_single().execute()
    )
    if owner and owner.data:
        email = (owner.data.get("users") or {}).get("email")
        if email:
            amount_usd = invoice.get("amount_paid", 0) / 100
            period_label = period_end_iso[:10] if period_end_iso else "—"
            try:
                EmailService(settings).send_invoice_paid(email, amount_usd, period_label)
            except Exception:
                pass


def _handle_invoice_failed(db: Client, settings: Settings, invoice: dict) -> None:
    stripe_invoice_id = invoice.get("id")
    if not stripe_invoice_id:
        return
    db.table("invoices").update({"status": "uncollectible"}).eq(
        "stripe_invoice_id", stripe_invoice_id
    ).execute()

    # Send payment failed email
    customer_id = invoice.get("customer")
    tenant = _get_tenant_by_customer(db, customer_id)
    if not tenant:
        return
    owner = (
        db.table("memberships").select("users(email)")
        .eq("tenant_id", tenant["id"]).eq("role", "owner")
        .maybe_single().execute()
    )
    if owner and owner.data:
        email = (owner.data.get("users") or {}).get("email")
        if email:
            amount_usd = invoice.get("amount_due", 0) / 100
            try:
                EmailService(settings).send_payment_failed(email, amount_usd)
            except Exception:
                pass
