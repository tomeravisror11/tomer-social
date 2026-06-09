import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from supabase import Client

from app.config import Settings, get_settings
from app.core.repositories import brands as brand_repo
from app.core.repositories.posts import log_audit
from app.deps import AnyMember, TenantContext, get_supabase_admin
from app.schemas.seo import SEORequest, SEOReportOut

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent / "content_agent"))
from seo_agent import SEOAgent  # noqa: E402

router = APIRouter(prefix="/seo", tags=["seo"])


@router.post("", response_model=dict, status_code=201)
async def run_seo(
    body: SEORequest,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    brand = brand_repo.get_brand(db, body.brand_id, ctx.tenant_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    agent = SEOAgent(api_key=settings.ANTHROPIC_API_KEY)
    loop = asyncio.get_event_loop()
    report = await loop.run_in_executor(
        None,
        lambda: agent.analyze(
            topic=body.topic,
            industry=body.industry,
            platforms=body.platforms,
            content_sample=body.content_sample,
            language=body.language,
        ),
    )

    row = db.table("seo_reports").insert({
        "tenant_id": str(ctx.tenant_id),
        "brand_id": str(body.brand_id),
        "topic": report.topic,
        "industry": report.industry,
        "platforms": report.platforms,
        "hashtag_sets": [h.__dict__ for h in report.hashtag_sets],
        "seo_recommendations": [s.__dict__ for s in report.seo_recommendations],
        "trending_keywords": report.trending_keywords,
        "summary": report.summary,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }).execute()

    log_audit(db, ctx.tenant_id, "seo_report", "create", ctx.email,
              details=f"SEO: {body.topic}")

    return {"data": SEOReportOut(**row.data[0]), "error": None}


@router.get("", response_model=dict)
async def list_seo(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
):
    result = (
        db.table("seo_reports")
        .select("id, tenant_id, brand_id, topic, industry, summary, created_at")
        .eq("tenant_id", str(ctx.tenant_id))
        .order("created_at", desc=True)
        .range(offset, offset + limit - 1)
        .execute()
    )
    return {"data": result.data or [], "error": None}


@router.get("/{report_id}", response_model=dict)
async def get_seo(
    report_id: UUID,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    result = (
        db.table("seo_reports")
        .select("*")
        .eq("id", str(report_id))
        .eq("tenant_id", str(ctx.tenant_id))
        .maybe_single()
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"data": SEOReportOut(**result.data), "error": None}

