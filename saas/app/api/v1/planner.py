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
from app.schemas.planner import PlanRequest, PlannerReportOut

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent / "content_agent"))
from planner_agent import PlannerAgent  # noqa: E402

router = APIRouter(prefix="/planner", tags=["planner"])


@router.post("", response_model=dict, status_code=201)
async def create_plan(
    body: PlanRequest,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    brand = brand_repo.get_brand(db, body.brand_id, ctx.tenant_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    agent = PlannerAgent(api_key=settings.ANTHROPIC_API_KEY)
    loop = asyncio.get_event_loop()
    report = await loop.run_in_executor(
        None,
        lambda: agent.plan(
            feature_description=body.feature_description,
            industry=brand.get("industry", "Social Media Marketing"),
            brand_name=brand.get("brand_name", "My Brand"),
            target_audience=brand.get("target_audience", "general audience"),
            run_sub_agents=body.run_sub_agents,
        ),
    )

    row = db.table("planner_reports").insert({
        "tenant_id": str(ctx.tenant_id),
        "brand_id": str(body.brand_id),
        "feature_name": report.feature_name,
        "objective": report.objective,
        "complexity": report.complexity,
        "phases": [p.__dict__ for p in report.phases],
        "agent_tasks": [a.__dict__ for a in report.agent_tasks],
        "files_to_create": report.files_to_create,
        "files_to_modify": report.files_to_modify,
        "db_changes": report.db_changes,
        "security_notes": report.security_notes,
        "success_criteria": report.success_criteria,
        "summary": report.summary,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }).execute()

    log_audit(db, ctx.tenant_id, "planner_report", "create", ctx.email,
              details=f"Plan: {body.feature_description[:80]}")

    return {"data": PlannerReportOut(**row.data[0]), "error": None}


@router.get("", response_model=dict)
async def list_plans(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    limit: int = Query(20, le=100),
):
    result = (
        db.table("planner_reports")
        .select("id, tenant_id, brand_id, feature_name, complexity, summary, created_at")
        .eq("tenant_id", str(ctx.tenant_id))
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    return {"data": result.data or [], "error": None}


@router.get("/{plan_id}", response_model=dict)
async def get_plan(
    plan_id: UUID,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    result = (
        db.table("planner_reports")
        .select("*")
        .eq("id", str(plan_id))
        .eq("tenant_id", str(ctx.tenant_id))
        .maybe_single()
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Plan not found")
    return {"data": PlannerReportOut(**result.data), "error": None}

