import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from supabase import Client

from app.core.repositories import posts as post_repo
from app.core.repositories.posts import log_audit
from app.deps import AnyMember, TenantContext, get_supabase_admin
from app.schemas.security import AuditEntryOut, SafetyAlertOut, SecurityReportOut

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent / "content_agent"))
from security_agent import scan_content as _scan_content  # noqa: E402

router = APIRouter(prefix="/security", tags=["security"])


@router.post("/scan-post/{post_id}", response_model=dict)
async def scan_post(
    post_id: UUID,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    post = post_repo.get_post(db, post_id, ctx.tenant_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    alerts_raw = _scan_content(post["content"])
    alerts = [SafetyAlertOut(**a.__dict__) for a in alerts_raw]

    log_audit(db, ctx.tenant_id, "post", "security_scan", ctx.email, post_id,
              f"Found {len(alerts)} alerts")

    return {
        "data": SecurityReportOut(
            scanned_posts=1,
            alerts=alerts,
            critical_count=sum(1 for a in alerts if a.severity == "CRITICAL"),
            high_count=sum(1 for a in alerts if a.severity == "HIGH"),
            medium_count=sum(1 for a in alerts if a.severity == "MEDIUM"),
            low_count=sum(1 for a in alerts if a.severity == "LOW"),
            generated_at=datetime.now(timezone.utc),
        ),
        "error": None,
    }


@router.post("/scan-drafts", response_model=dict)
async def scan_drafts(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    brand_id: UUID = Query(...),
):
    drafts = post_repo.list_posts(db, ctx.tenant_id, status="draft", brand_id=brand_id)
    if not drafts:
        return {"data": {"message": "No drafts to scan", "alerts": []}, "error": None}

    all_alerts = []
    for post in drafts:
        raw = _scan_content(post["content"])
        for alert in raw:
            d = alert.__dict__.copy()
            d["post_id"] = post["id"]
            all_alerts.append(SafetyAlertOut(**d))

    log_audit(db, ctx.tenant_id, "security", "bulk_scan", ctx.email,
              details=f"Scanned {len(drafts)} drafts, {len(all_alerts)} alerts")

    return {
        "data": SecurityReportOut(
            scanned_posts=len(drafts),
            alerts=all_alerts,
            critical_count=sum(1 for a in all_alerts if a.severity == "CRITICAL"),
            high_count=sum(1 for a in all_alerts if a.severity == "HIGH"),
            medium_count=sum(1 for a in all_alerts if a.severity == "MEDIUM"),
            low_count=sum(1 for a in all_alerts if a.severity == "LOW"),
            generated_at=datetime.now(timezone.utc),
        ),
        "error": None,
    }


@router.get("/audit-log", response_model=dict)
async def get_audit_log(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    limit: int = Query(50, le=200),
    entity_type: str = Query(None),
):
    q = db.table("audit_log").select("*").eq("tenant_id", str(ctx.tenant_id))
    if entity_type:
        q = q.eq("entity_type", entity_type)
    result = q.order("created_at", desc=True).limit(limit).execute()
    entries = [AuditEntryOut(**e) for e in (result.data or [])]
    return {"data": entries, "error": None}

