from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from supabase import Client

from app.core.feature_gates import check_brand_limit
from app.core.repositories import brands as brand_repo
from app.core.repositories import tenants as tenant_repo
from app.deps import AnyMember, TenantContext, get_supabase_admin, require_role
from app.schemas.brands import BrandCreate, BrandOut, BrandUpdate

router = APIRouter(prefix="/brands", tags=["brands"])


@router.get("", response_model=dict)
async def list_brands(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    brands = brand_repo.list_brands(db, ctx.tenant_id)
    return {"data": [BrandOut(**b) for b in brands], "error": None}


@router.post("", response_model=dict, status_code=201)
async def create_brand(
    body: BrandCreate,
    ctx: Annotated[TenantContext, Depends(require_role("owner", "admin"))],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    tenant = tenant_repo.get_tenant(db, ctx.tenant_id)
    current_count = brand_repo.count_brands(db, ctx.tenant_id)
    check_brand_limit(tenant["plan"], current_count)

    brand = brand_repo.create_brand(db, ctx.tenant_id, body.model_dump())
    return {"data": BrandOut(**brand), "error": None}


@router.get("/{brand_id}", response_model=dict)
async def get_brand(
    brand_id: UUID,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    brand = brand_repo.get_brand(db, brand_id, ctx.tenant_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")
    return {"data": BrandOut(**brand), "error": None}


@router.put("/{brand_id}", response_model=dict)
async def update_brand(
    brand_id: UUID,
    body: BrandUpdate,
    ctx: Annotated[TenantContext, Depends(require_role("owner", "admin"))],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    brand = brand_repo.update_brand(db, brand_id, ctx.tenant_id, updates)
    return {"data": BrandOut(**brand), "error": None}


@router.delete("/{brand_id}", response_model=dict)
async def delete_brand(
    brand_id: UUID,
    ctx: Annotated[TenantContext, Depends(require_role("owner", "admin"))],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    brand_repo.delete_brand(db, brand_id, ctx.tenant_id)
    return {"data": {"message": "Brand deleted"}, "error": None}

