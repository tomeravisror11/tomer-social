from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from supabase import Client


def list_posts(
    db: Client,
    tenant_id: UUID,
    *,
    status: Optional[str] = None,
    platform: Optional[str] = None,
    brand_id: Optional[UUID] = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict]:
    q = db.table("posts").select("*").eq("tenant_id", str(tenant_id))
    if status:
        q = q.eq("status", status)
    if platform:
        q = q.eq("platform", platform)
    if brand_id:
        q = q.eq("brand_id", str(brand_id))
    result = q.order("created_at", desc=True).range(offset, offset + limit - 1).execute()
    return result.data or []


def get_post(db: Client, post_id: UUID, tenant_id: UUID) -> Optional[dict]:
    result = (
        db.table("posts")
        .select("*")
        .eq("id", str(post_id))
        .eq("tenant_id", str(tenant_id))
        .maybe_single()
        .execute()
    )
    return result.data


def create_post(db: Client, tenant_id: UUID, data: dict) -> dict:
    result = db.table("posts").insert({
        **data,
        "tenant_id": str(tenant_id),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }).execute()
    return result.data[0]


def update_post(db: Client, post_id: UUID, tenant_id: UUID, data: dict) -> dict:
    result = (
        db.table("posts")
        .update(data)
        .eq("id", str(post_id))
        .eq("tenant_id", str(tenant_id))
        .execute()
    )
    return result.data[0]


def delete_post(db: Client, post_id: UUID, tenant_id: UUID) -> None:
    db.table("posts").delete().eq("id", str(post_id)).eq("tenant_id", str(tenant_id)).execute()


def get_calendar_month(db: Client, tenant_id: UUID, year: int, month: int) -> list[dict]:
    start = f"{year:04d}-{month:02d}-01"
    # next month
    next_month = month + 1 if month < 12 else 1
    next_year = year if month < 12 else year + 1
    end = f"{next_year:04d}-{next_month:02d}-01"

    result = (
        db.table("posts")
        .select("*")
        .eq("tenant_id", str(tenant_id))
        .gte("scheduled_at", start)
        .lt("scheduled_at", end)
        .order("scheduled_at")
        .execute()
    )
    return result.data or []


def log_audit(
    db: Client,
    tenant_id: UUID,
    entity_type: str,
    action: str,
    actor_email: str,
    entity_id: Optional[UUID] = None,
    details: str = "",
) -> None:
    db.table("audit_log").insert({
        "tenant_id": str(tenant_id),
        "entity_type": entity_type,
        "entity_id": str(entity_id) if entity_id else None,
        "action": action,
        "actor_email": actor_email,
        "details": details,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }).execute()
