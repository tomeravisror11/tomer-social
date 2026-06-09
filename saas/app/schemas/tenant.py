from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TenantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    plan: str
    max_brands: int
    max_members: int
    trial_ends_at: Optional[datetime] = None
    sub_ends_at: Optional[datetime] = None
    cc_collected: bool
    created_at: datetime


class MemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    email: str
    full_name: Optional[str] = None
    role: str
    created_at: datetime


class InviteRequest(BaseModel):
    email: str
    role: str = "member"


class TenantUpdate(BaseModel):
    name: Optional[str] = None
