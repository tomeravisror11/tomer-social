from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class SEORequest(BaseModel):
    brand_id: UUID
    topic: str
    industry: str
    platforms: list[str] = []
    content_sample: str = ""
    language: str = "Hebrew"


class SEOReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    brand_id: Optional[UUID] = None
    topic: str
    industry: str
    platforms: list[str]
    hashtag_sets: list[Any]
    seo_recommendations: list[Any]
    trending_keywords: list[str]
    summary: str
    created_at: datetime
