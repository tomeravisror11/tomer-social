"""
APScheduler jobs for trial email sequence and subscription reminders.
Started as a FastAPI background lifespan task.
Uses billing_events table for idempotency — each (tenant_id, event_key) combo
is only fired once.
"""
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from supabase import create_client

from app.config import get_settings
from app.core.email_service import EmailService


def _already_sent(db, tenant_id: str, event_key: str) -> bool:
    result = (
        db.table("billing_events")
        .select("id")
        .eq("stripe_event_id", f"email-{tenant_id}-{event_key}")
        .maybe_single()
        .execute()
    )
    return result is not None and result.data is not None


def _mark_sent(db, tenant_id: str, event_key: str) -> None:
    db.table("billing_events").insert({
        "stripe_event_id": f"email-{tenant_id}-{event_key}",
        "event_type": f"internal.email.{event_key}",
        "payload": {"tenant_id": tenant_id, "event_key": event_key},
    }).execute()


def check_trial_sequences() -> None:
    settings = get_settings()
    db = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY)
    email_svc = EmailService(settings)
    now = datetime.now(timezone.utc)

    result = db.table("tenants").select(
        "id, plan, trial_ends_at, cc_collected"
    ).eq("plan", "trial").execute()

    for tenant in result.data or []:
        tenant_id = tenant["id"]
        if not tenant.get("trial_ends_at"):
            continue

        trial_ends = datetime.fromisoformat(tenant["trial_ends_at"])
        days_left = (trial_ends - now).days
        days_elapsed = 14 - days_left

        # Get owner email
        member = (
            db.table("memberships")
            .select("users(email)")
            .eq("tenant_id", tenant_id)
            .eq("role", "owner")
            .maybe_single()
            .execute()
        )
        if not member or not member.data:
            continue
        email = (member.data.get("users") or {}).get("email")
        if not email:
            continue

        if days_elapsed >= 3 and not _already_sent(db, tenant_id, "day3"):
            post_count_res = db.table("posts").select("id", count="exact").eq(
                "tenant_id", tenant_id).execute()
            count = post_count_res.count or 0
            email_svc.send_trial_day3(email, count)
            _mark_sent(db, tenant_id, "day3")

        elif days_elapsed >= 7 and not tenant.get("cc_collected") and not _already_sent(db, tenant_id, "day7_cc"):
            email_svc.send_trial_day7_cc_required(email)
            _mark_sent(db, tenant_id, "day7_cc")

        elif days_left == 4 and not _already_sent(db, tenant_id, "day10"):
            email_svc.send_trial_day10(email, 4)
            _mark_sent(db, tenant_id, "day10")

        elif days_left == 1 and not _already_sent(db, tenant_id, "day13"):
            email_svc.send_trial_day13(email)
            _mark_sent(db, tenant_id, "day13")

        elif days_left < 0 and not _already_sent(db, tenant_id, "expired"):
            email_svc.send_trial_expired(email)
            _mark_sent(db, tenant_id, "expired")


def create_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(
        check_trial_sequences,
        trigger="interval",
        hours=6,
        id="trial_email_sequence",
        replace_existing=True,
    )
    return scheduler
