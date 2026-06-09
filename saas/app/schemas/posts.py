from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class GenerateRequest(BaseModel):
    brand_id: UUID
    topic: str
    platforms: list[str]


class PlatformContentOut(BaseModel):
    platform: str
    content: str


class GenerateResponse(BaseModel):
    topic: str
    post_ids: list[str]
    platforms: list[PlatformContentOut]


class PostCreate(BaseModel):
    brand_id: UUID
    topic: str
    platform: str
    content: str


class PostUpdate(BaseModel):
    content: Optional[str] = None
    status: Optional[str] = None
    scheduled_at: Optional[datetime] = None


class PostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    brand_id: UUID
    topic: str
    platform: str
    content: str
    status: str
    created_by: Optional[UUID] = None
    created_at: datetime
    scheduled_at: Optional[datetime] = None
    published_at: Optional[datetime] = None


class ScheduleRequest(BaseModel):
    scheduled_at: datetime


class CalendarDay(BaseModel):
    date: str
    posts: list[PostOut]
