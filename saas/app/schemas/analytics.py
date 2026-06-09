from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class MetricsIn(BaseModel):
    post_id: UUID
    platform: str
    topic: str = ""
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
    clicks: int = 0


class PlatformSummaryOut(BaseModel):
    platform: str
    post_count: int
    total_views: int
    total_likes: int
    total_comments: int
    total_shares: int
    total_saves: int
    total_clicks: int
    avg_engagement_rate: float


class AnalyticsReportOut(BaseModel):
    brand_id: Optional[UUID] = None
    period: Optional[str] = None
    platforms: list[PlatformSummaryOut]
    top_posts: list[Any]
    ai_insights: str
    generated_at: datetime
