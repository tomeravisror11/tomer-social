from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PlanRequest(BaseModel):
    brand_id: UUID
    feature_description: str
    run_sub_agents: bool = True


class PlannerReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    brand_id: Optional[UUID] = None
    feature_name: str
    objective: str
    complexity: str
    phases: list[Any]
    agent_tasks: list[Any]
    files_to_create: list[str]
    files_to_modify: list[str]
    db_changes: list[str]
    security_notes: list[str]
    success_criteria: list[str]
    summary: str
    created_at: datetime
