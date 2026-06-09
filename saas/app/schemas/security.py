from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel


class SafetyAlertOut(BaseModel):
    severity: str
    post_id: Optional[str] = None
    field: str
    pattern: str
    snippet: str
    recommendation: str


class SecurityReportOut(BaseModel):
    scanned_posts: int
    alerts: list[SafetyAlertOut]
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    generated_at: datetime


class AuditEntryOut(BaseModel):
    id: UUID
    entity_type: str
    entity_id: Optional[UUID] = None
    action: str
    actor_email: str
    details: str
    created_at: datetime
