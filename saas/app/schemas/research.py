from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ResearchRequest(BaseModel):
    brand_id: UUID
    industry: str
    topic: str
    target_audience: str = ""
    platforms: list[str] = []
    competitors: list[str] = []
    language: str = "Hebrew"


class ResearchReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    brand_id: Optional[UUID] = None
    industry: str
    topic: str
    target_audience: str
    competitors: list[str]
    platforms: list[str]
    trends: list[Any]
    content_ideas: list[Any]
    platform_strategies: list[Any]
    summary: str
    created_at: datetime
