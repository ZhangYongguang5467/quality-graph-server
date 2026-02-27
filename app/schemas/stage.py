"""Stage request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class StageCreate(BaseModel):
    """Schema for creating a project stage record."""

    project_id: str = Field(..., min_length=1, max_length=36)
    stage_name: str = Field(..., min_length=1, max_length=20)
    status: str = "not_started"


class StageResponse(BaseModel):
    """Schema for project stage API responses."""

    id: str
    project_id: str
    stage_name: str
    status: str
    entered_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StageChangeLogResponse(BaseModel):
    """Schema for stage change log API responses."""

    id: str
    project_id: str
    from_stage: str | None
    to_stage: str
    trigger_event: str | None
    changed_by: str | None
    changed_at: datetime

    model_config = {"from_attributes": True}
