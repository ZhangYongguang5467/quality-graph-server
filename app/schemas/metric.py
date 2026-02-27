"""Metric request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class MetricCreate(BaseModel):
    """Schema for creating a metric record."""

    project_id: str = Field(..., min_length=1, max_length=36)
    stage_name: str = Field(..., min_length=1, max_length=20)
    rule_code: str = Field(..., min_length=1, max_length=100)
    metric_data: dict | None = None
    source_system: str | None = None
    collect_type: str | None = None
    collected_at: datetime | None = None
    is_valid: bool = True


class MetricResponse(BaseModel):
    """Schema for metric record API responses."""

    id: str
    project_id: str
    stage_name: str
    rule_code: str
    metric_data: dict | None
    source_system: str | None
    collect_type: str | None
    collected_at: datetime | None
    is_valid: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
