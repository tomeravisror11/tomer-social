import asyncio
import sys
from pathlib import Path
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from supabase import Client

from app.config import Settings, get_settings
from app.core.repositories import brands as brand_repo
from app.core.repositories import posts as post_repo
from app.deps import AnyMember, TenantContext, get_supabase_admin

# Allow importing from content_agent/
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent / "content_agent"))
from agent import ContentAgent  # noqa: E402
from brand_voice import BrandVoice  # noqa: E402

from app.schemas.posts import (
    GenerateRequest,
    GenerateResponse,
    PlatformContentOut,
    PostOut,
    PostUpdate,
    ScheduleRequest,
)

router = APIRouter(prefix="/posts", tags=["posts"])


@router.post("/generate", response_model=dict, status_code=201)
async def generate_posts(
    body: GenerateRequest,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    brand = brand_repo.get_brand(db, body.brand_id, ctx.tenant_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    bv = BrandVoice(
        brand_name=brand["brand_name"],
        industry=brand["industry"],
        tone=brand["tone"],
        target_audience=brand["target_audience"],
        key_values=brand["key_values"],
        language=brand["language"],
        avoid=brand["avoid"],
    )

    agent = ContentAgent(api_key=settings.ANTHROPIC_API_KEY, brand_voice=bv)

    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, agent.generate, body.topic, body.platforms)

    post_ids = []
    platform_outs = []
    for pc in result.platforms:
        row = post_repo.create_post(db, ctx.tenant_id, {
            "brand_id": str(body.brand_id),
            "topic": result.topic,
            "platform": pc.platform,
            "content": pc.content,
            "status": "draft",
            "created_by": str(ctx.user_id),
        })
        post_ids.append(row["id"])
        platform_outs.append(PlatformContentOut(platform=pc.platform, content=pc.content))

    post_repo.log_audit(
        db, ctx.tenant_id,
        entity_type="post", action="generate",
        actor_email=ctx.email,
        details=f"Generated {len(post_ids)} posts for topic: {body.topic}",
    )

    return {
        "data": GenerateResponse(topic=result.topic, post_ids=post_ids, platforms=platform_outs),
        "error": None,
    }


@router.get("", response_model=dict)
async def list_posts(
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
    status: Optional[str] = Query(None),
    platform: Optional[str] = Query(None),
    brand_id: Optional[UUID] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
):
    posts = post_repo.list_posts(
        db, ctx.tenant_id,
        status=status, platform=platform, brand_id=brand_id,
        limit=limit, offset=offset,
    )
    return {"data": [PostOut(**p) for p in posts], "error": None}


@router.get("/calendar/{year}/{month}", response_model=dict)
async def calendar_month(
    year: int,
    month: int,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    if not (1 <= month <= 12):
        raise HTTPException(status_code=400, detail="Month must be 1-12")
    posts = post_repo.get_calendar_month(db, ctx.tenant_id, year, month)
    # Group by date
    by_day: dict[str, list] = {}
    for p in posts:
        day = (p.get("scheduled_at") or p["created_at"])[:10]
        by_day.setdefault(day, []).append(PostOut(**p))
    return {"data": [{"date": d, "posts": ps} for d, ps in sorted(by_day.items())], "error": None}


@router.get("/{post_id}", response_model=dict)
async def get_post(
    post_id: UUID,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    post = post_repo.get_post(db, post_id, ctx.tenant_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return {"data": PostOut(**post), "error": None}


@router.patch("/{post_id}", response_model=dict)
async def update_post(
    post_id: UUID,
    body: PostUpdate,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    post = post_repo.get_post(db, post_id, ctx.tenant_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    updated = post_repo.update_post(db, post_id, ctx.tenant_id, updates)
    return {"data": PostOut(**updated), "error": None}


@router.delete("/{post_id}", response_model=dict)
async def delete_post(
    post_id: UUID,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    post = post_repo.get_post(db, post_id, ctx.tenant_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    post_repo.delete_post(db, post_id, ctx.tenant_id)
    post_repo.log_audit(db, ctx.tenant_id, "post", "delete", ctx.email, post_id)
    return {"data": {"message": "Post deleted"}, "error": None}


@router.post("/{post_id}/schedule", response_model=dict)
async def schedule_post(
    post_id: UUID,
    body: ScheduleRequest,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    post = post_repo.get_post(db, post_id, ctx.tenant_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    updated = post_repo.update_post(db, post_id, ctx.tenant_id, {
        "status": "scheduled",
        "scheduled_at": body.scheduled_at.isoformat(),
    })
    post_repo.log_audit(db, ctx.tenant_id, "post", "schedule", ctx.email, post_id,
                        f"Scheduled at {body.scheduled_at}")
    return {"data": PostOut(**updated), "error": None}


@router.post("/{post_id}/publish", response_model=dict)
async def publish_post(
    post_id: UUID,
    ctx: Annotated[TenantContext, AnyMember],
    db: Annotated[Client, Depends(get_supabase_admin)],
):
    from datetime import datetime, timezone
    post = post_repo.get_post(db, post_id, ctx.tenant_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    updated = post_repo.update_post(db, post_id, ctx.tenant_id, {
        "status": "published",
        "published_at": datetime.now(timezone.utc).isoformat(),
    })
    post_repo.log_audit(db, ctx.tenant_id, "post", "publish", ctx.email, post_id)
    return {"data": PostOut(**updated), "error": None}

