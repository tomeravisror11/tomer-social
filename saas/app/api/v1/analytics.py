import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from supabase import Client

from app.config import Settings, get_settings
from app.deps import AnyMember, TenantContext, get_supabase_admin
from app.schemas.analytics import AnalyticsReportOut, MetricsIn, PlatformSummaryOut

import anthropic as anthropic_sdk

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent / "content_agent"))
from analytics_agent import INSIGHTS_SYSTEM, _build_insights_prompt  # noqa: E402
from analytics_report import PostMetrics, PlatformSummary  # noqa: E402

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _build_platform_summary(rows: list[dict]) -> list[PlatformSummaryOut]:
    by_platform: dict[str, dict] = {}
    for r in rows:
        p = r["platform"]
        if p not in by_platform:
            by_platform[p] = dict(platform=p, post_count=0, total_views=0, total_likes=0,
                                  total_comments=0, total_shares=0, total_saves=0, total_clicks=0)
        s = by_platform[p]
        s["post_count"] += 1
        for k in ["views", "likes", "comments", "shares", "saves", "clicks"]:
            s[f"total_{k}"] += r.get(k, 0)

    result = []
    for s in by_platform.values():
        total_interactions = s["total_likes"] + s["total_comments"] + s["total_shares"]
        rate = (total_interactions / s["total_views"] * 100) if s["total_views"] > 0 else 0.0
        result.append(PlatformSummaryOut(**s, avg_engagement_rate=round(rate, 2)))
    return result


@router.get("/report", response_model=dict)
async def get_report(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    settings: Annotated[Settings, Depends(get_settings)],
    brand_id: Optional[UUID] = Query(None),
    period: Optional[str] = Query(None, description="e.g. '30d', '7d'"),
):
    q = db.table("post_metrics").select("*").eq("tenant_id", str(ctx.tenant_id))
    if brand_id:
        # join via posts
        post_ids_q = (
            db.table("posts").select("id").eq("tenant_id", str(ctx.tenant_id))
            .eq("brand_id", str(brand_id)).execute()
        )
        ids = [r["id"] for r in (post_ids_q.data or [])]
        if not ids:
            return {"data": AnalyticsReportOut(
                brand_id=brand_id, period=period, platforms=[],
                top_posts=[], ai_insights="׳׳™׳ ׳ ׳×׳•׳ ׳™׳ ׳–׳׳™׳ ׳™׳.",
                generated_at=datetime.now(timezone.utc),
            ), "error": None}
        q = q.in_("post_id", ids)

    result = q.execute()
    rows = result.data or []

    platform_summaries = _build_platform_summary(rows)
    top_posts = sorted(rows, key=lambda r: r.get("views", 0), reverse=True)[:5]

    if not rows:
        insights = "אין נתוני ביצועים עדיין. השתמש ב-POST /analytics/metrics/{post_id} כדי להוסיף נתונים."
    else:
        ps_objects = [
            PlatformSummary(
                platform=s.platform,
                post_count=s.post_count,
                total_views=s.total_views,
                total_likes=s.total_likes,
                total_comments=s.total_comments,
                total_shares=s.total_shares,
                total_saves=s.total_saves,
                total_clicks=s.total_clicks,
                avg_engagement_rate=s.avg_engagement_rate,
            )
            for s in platform_summaries
        ]
        pm_objects = [
            PostMetrics(
                post_id=r["post_id"],
                platform=r["platform"],
                topic=r.get("topic", ""),
                views=r.get("views", 0),
                likes=r.get("likes", 0),
                comments=r.get("comments", 0),
                shares=r.get("shares", 0),
                saves=r.get("saves", 0),
                clicks=r.get("clicks", 0),
                recorded_at=r.get("recorded_at", ""),
            )
            for r in top_posts
        ]

        prompt = _build_insights_prompt(ps_objects, pm_objects, "Hebrew")
        client = anthropic_sdk.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        loop = asyncio.get_event_loop()
        message = await loop.run_in_executor(
            None,
            lambda: client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1024,
                system=INSIGHTS_SYSTEM,
                messages=[{"role": "user", "content": prompt}],
            ),
        )
        insights = message.content[0].text.strip()

    return {
        "data": AnalyticsReportOut(
            brand_id=brand_id,
            period=period,
            platforms=platform_summaries,
            top_posts=top_posts,
            ai_insights=insights,
            generated_at=datetime.now(timezone.utc),
        ),
        "error": None,
    }


@router.post("/metrics/{post_id}", response_model=dict, status_code=201)
async def record_metrics(
    post_id: UUID,
    body: MetricsIn,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    db.table("post_metrics").upsert({
        "tenant_id": str(ctx.tenant_id),
        "post_id": str(post_id),
        "platform": body.platform,
        "topic": body.topic,
        "views": body.views,
        "likes": body.likes,
        "comments": body.comments,
        "shares": body.shares,
        "saves": body.saves,
        "clicks": body.clicks,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }, on_conflict="post_id").execute()

    return {"data": {"message": "Metrics recorded"}, "error": None}


@router.get("/top-posts", response_model=dict)
async def top_posts(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    n: int = Query(10, le=50),
):
    result = (
        db.table("post_metrics")
        .select("*")
        .eq("tenant_id", str(ctx.tenant_id))
        .order("views", desc=True)
        .limit(n)
        .execute()
    )
    return {"data": result.data or [], "error": None}

