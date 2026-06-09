from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from supabase import Client


def create_tenant(
    db: Client,
    *,
    name: str,
    slug: str,
    trial_days: int = 14,
) -> dict:
    trial_ends_at = (datetime.now(timezone.utc) + timedelta(days=trial_days)).isoformat()
    result = db.table("tenants").insert({
        "name": name,
        "slug": slug,
        "plan": "trial",
        "trial_ends_at": trial_ends_at,
        "cc_collected": False,
        "max_brands": 1,
        "max_members": 1,
    }).execute()
    return result.data[0]


def get_tenant(db: Client, tenant_id: UUID) -> Optional[dict]:
    result = db.table("tenants").select("*").eq("id", str(tenant_id)).single().execute()
    return result.data


def get_tenant_by_slug(db: Client, slug: str) -> Optional[dict]:
    result = db.table("tenants").select("*").eq("slug", slug).maybe_single().execute()
    return result.data if result else None


def update_tenant(db: Client, tenant_id: UUID, data: dict) -> dict:
    result = (
        db.table("tenants")
        .update({**data, "updated_at": datetime.now(timezone.utc).isoformat()})
        .eq("id", str(tenant_id))
        .execute()
    )
    return result.data[0]


def create_user(db: Client, *, user_id: UUID, email: str, full_name: str) -> dict:
    result = db.table("users").insert({
        "id": str(user_id),
        "email": email,
        "full_name": full_name,
    }).execute()
    return result.data[0]


def create_membership(
    db: Client,
    *,
    tenant_id: UUID,
    user_id: UUID,
    role: str = "owner",
) -> dict:
    result = db.table("memberships").insert({
        "tenant_id": str(tenant_id),
        "user_id": str(user_id),
        "role": role,
    }).execute()
    return result.data[0]


def get_membership(db: Client, user_id: UUID) -> Optional[dict]:
    result = (
        db.table("memberships")
        .select("*, tenants(*)")
        .eq("user_id", str(user_id))
        .maybe_single()
        .execute()
    )
    return result.data if result else None


def list_members(db: Client, tenant_id: UUID) -> list[dict]:
    result = (
        db.table("memberships")
        .select("*, users(email, full_name)")
        .eq("tenant_id", str(tenant_id))
        .execute()
    )
    return result.data or []


def slug_exists(db: Client, slug: str) -> bool:
    result = db.table("tenants").select("id").eq("slug", slug).maybe_single().execute()
    return result is not None and result.data is not None
