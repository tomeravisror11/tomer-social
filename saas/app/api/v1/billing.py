from typing import Annotated

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from supabase import Client

from app.config import Settings, get_settings
from app.core.repositories import tenants as tenant_repo
from app.deps import AnyMember, TenantContext, get_supabase_admin
from app.schemas.tenant import TenantOut

router = APIRouter(prefix="/billing", tags=["billing"])


def _stripe(settings: Settings) -> None:
    stripe.api_key = settings.STRIPE_SECRET_KEY


@router.post("/create-checkout", response_model=dict)
async def create_checkout(
    price_id: str,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    _stripe(settings)
    tenant = tenant_repo.get_tenant(db, ctx.tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    # Get or create Stripe customer
    customer_id = tenant.get("stripe_customer_id")
    if not customer_id:
        customer = stripe.Customer.create(
            email=ctx.email,
            metadata={"tenant_id": str(ctx.tenant_id)},
        )
        customer_id = customer.id
        tenant_repo.update_tenant(db, ctx.tenant_id, {"stripe_customer_id": customer_id})

    valid_prices = {settings.STRIPE_STARTER_PRICE_ID, settings.STRIPE_GROWTH_PRICE_ID}
    if price_id not in valid_prices:
        raise HTTPException(status_code=400, detail="Invalid price ID")

    trial_days = settings.TRIAL_DAYS if tenant.get("plan") == "trial" else 0
    session = stripe.checkout.Session.create(
        customer=customer_id,
        payment_method_types=["card"],
        line_items=[{"price": price_id, "quantity": 1}],
        mode="subscription",
        subscription_data={"trial_period_days": trial_days} if trial_days else {},
        success_url=f"{settings.APP_URL}/billing/success?session_id={{CHECKOUT_SESSION_ID}}",
        cancel_url=f"{settings.APP_URL}/billing/cancel",
        metadata={"tenant_id": str(ctx.tenant_id)},
    )
    return {"data": {"checkout_url": session.url}, "error": None}


@router.post("/create-portal", response_model=dict)
async def create_portal(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    _stripe(settings)
    tenant = tenant_repo.get_tenant(db, ctx.tenant_id)
    customer_id = tenant.get("stripe_customer_id") if tenant else None
    if not customer_id:
        raise HTTPException(status_code=400, detail="No billing account found. Subscribe first.")

    session = stripe.billing_portal.Session.create(
        customer=customer_id,
        return_url=f"{settings.APP_URL}/billing",
    )
    return {"data": {"portal_url": session.url}, "error": None}


@router.get("/subscription", response_model=dict)
async def get_subscription(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    tenant = tenant_repo.get_tenant(db, ctx.tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return {
        "data": {
            "plan": tenant.get("plan"),
            "trial_ends_at": tenant.get("trial_ends_at"),
            "sub_ends_at": tenant.get("sub_ends_at"),
            "cc_collected": tenant.get("cc_collected"),
            "max_brands": tenant.get("max_brands"),
            "max_members": tenant.get("max_members"),
        },
        "error": None,
    }

