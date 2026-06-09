import asyncio
import json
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
from app.schemas.research import ResearchRequest, ResearchReportOut

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent / "content_agent"))
from research_agent import ResearchAgent  # noqa: E402

router = APIRouter(prefix="/research", tags=["research"])


@router.post("", response_model=dict, status_code=201)
async def run_research(
    body: ResearchRequest,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    brand = brand_repo.get_brand(db, body.brand_id, ctx.tenant_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    agent = ResearchAgent(api_key=settings.ANTHROPIC_API_KEY)
    loop = asyncio.get_event_loop()
    try:
        report = await loop.run_in_executor(
            None,
            lambda: agent.research(
                industry=body.industry,
                topic=body.topic,
                target_audience=body.target_audience,
                platforms=body.platforms,
                competitors=body.competitors,
                language=body.language,
            ),
        )
    except Exception as e:
        import traceback
        print("RESEARCH ERROR:", traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Research agent failed: {e}")

    row = db.table("research_reports").insert({
        "tenant_id": str(ctx.tenant_id),
        "brand_id": str(body.brand_id),
        "industry": report.industry,
        "topic": report.topic,
        "target_audience": report.target_audience,
        "competitors": report.competitors,
        "platforms": report.platforms,
        "trends": [t.__dict__ for t in report.trends],
        "content_ideas": [c.__dict__ for c in report.content_ideas],
        "platform_strategies": [p.__dict__ for p in report.platform_strategies],
        "summary": report.summary,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }).execute()

    log_audit(db, ctx.tenant_id, "research_report", "create", ctx.email,
              details=f"Research: {body.topic}")

    return {"data": ResearchReportOut(**row.data[0]), "error": None}


@router.get("", response_model=dict)
async def list_research(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
):
    result = (
        db.table("research_reports")
        .select("id, tenant_id, brand_id, industry, topic, summary, created_at")
        .eq("tenant_id", str(ctx.tenant_id))
        .order("created_at", desc=True)
        .range(offset, offset + limit - 1)
        .execute()
    )
    return {"data": result.data or [], "error": None}


@router.get("/{report_id}", response_model=dict)
async def get_research(
    report_id: UUID,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    result = (
        db.table("research_reports")
        .select("*")
        .eq("id", str(report_id))
        .eq("tenant_id", str(ctx.tenant_id))
        .maybe_single()
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"data": ResearchReportOut(**result.data), "error": None}

