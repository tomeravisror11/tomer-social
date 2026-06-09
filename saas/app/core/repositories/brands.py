from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from supabase import Client


def list_brands(db: Client, tenant_id: UUID) -> list[dict]:
    result = (
        db.table("brands")
        .select("*")
        .eq("tenant_id", str(tenant_id))
        .eq("is_active", True)
        .order("created_at", desc=False)
        .execute()
    )
    return result.data or []


def get_brand(db: Client, brand_id: UUID, tenant_id: UUID) -> Optional[dict]:
    result = (
        db.table("brands")
        .select("*")
        .eq("id", str(brand_id))
        .eq("tenant_id", str(tenant_id))
        .maybe_single()
        .execute()
    )
    return result.data


def create_brand(db: Client, tenant_id: UUID, data: dict) -> dict:
    result = db.table("brands").insert({
        **data,
        "tenant_id": str(tenant_id),
        "is_active": True,
    }).execute()
    return result.data[0]


def update_brand(db: Client, brand_id: UUID, tenant_id: UUID, data: dict) -> dict:
    result = (
        db.table("brands")
        .update({**data, "updated_at": datetime.now(timezone.utc).isoformat()})
        .eq("id", str(brand_id))
        .eq("tenant_id", str(tenant_id))
        .execute()
    )
    return result.data[0]


def delete_brand(db: Client, brand_id: UUID, tenant_id: UUID) -> None:
    db.table("brands").update({"is_active": False}).eq("id", str(brand_id)).eq(
        "tenant_id", str(tenant_id)
    ).execute()


def count_brands(db: Client, tenant_id: UUID) -> int:
    result = (
        db.table("brands")
        .select("id", count="exact")
        .eq("tenant_id", str(tenant_id))
        .eq("is_active", True)
        .execute()
    )
    return result.count or 0
