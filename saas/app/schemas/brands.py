from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class BrandCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    brand_name: str
    industry: str = ""
    tone: str = ""
    target_audience: str = ""
    key_values: list[str] = []
    language: str = "Hebrew"
    avoid: list[str] = []


class BrandUpdate(BaseModel):
    brand_name: Optional[str] = None
    industry: Optional[str] = None
    tone: Optional[str] = None
    target_audience: Optional[str] = None
    key_values: Optional[list[str]] = None
    language: Optional[str] = None
    avoid: Optional[list[str]] = None


class BrandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    brand_name: str
    industry: str
    tone: str
    target_audience: str
    key_values: list[str]
    language: str
    avoid: list[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
