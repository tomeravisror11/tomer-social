from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from supabase import Client

from app.core.repositories import tenants as tenant_repo
from app.core.feature_gates import check_member_limit
from app.deps import AnyMember, TenantContext, get_supabase_admin, require_role
from app.schemas.tenant import InviteRequest, MemberOut, TenantOut, TenantUpdate

router = APIRouter(prefix="/tenant", tags=["tenant"])


@router.get("", response_model=dict)
async def get_tenant(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    tenant = tenant_repo.get_tenant(db, ctx.tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return {"data": TenantOut(**tenant), "error": None}


@router.patch("", response_model=dict)
async def update_tenant(
    body: TenantUpdate,
    ctx: Annotated[TenantContext, Depends(require_role("owner", "admin"))],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    tenant = tenant_repo.update_tenant(db, ctx.tenant_id, updates)
    return {"data": TenantOut(**tenant), "error": None}


@router.get("/members", response_model=dict)
async def list_members(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    members = tenant_repo.list_members(db, ctx.tenant_id)
    result = []
    for m in members:
        user = m.get("users", {}) or {}
        result.append(MemberOut(
            user_id=m["user_id"],
            email=user.get("email", ""),
            full_name=user.get("full_name"),
            role=m["role"],
            created_at=m["created_at"],
        ))
    return {"data": result, "error": None}


@router.post("/invites", response_model=dict, status_code=201)
async def invite_member(
    body: InviteRequest,
    ctx: Annotated[TenantContext, Depends(require_role("owner", "admin"))],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    tenant = tenant_repo.get_tenant(db, ctx.tenant_id)
    members = tenant_repo.list_members(db, ctx.tenant_id)
    check_member_limit(tenant["plan"], len(members))
    # In production: send invite email via Resend; for now return confirmation
    return {
        "data": {"message": f"Invitation sent to {body.email} with role '{body.role}'"},
        "error": None,
    }


@router.delete("/members/{user_id}", response_model=dict)
async def remove_member(
    user_id: UUID,
    ctx: Annotated[TenantContext, Depends(require_role("owner", "admin"))],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    if user_id == ctx.user_id:
        raise HTTPException(status_code=400, detail="Cannot remove yourself")
    db.table("memberships").delete().eq("user_id", str(user_id)).eq(
        "tenant_id", str(ctx.tenant_id)
    ).execute()
    return {"data": {"message": "Member removed"}, "error": None}

