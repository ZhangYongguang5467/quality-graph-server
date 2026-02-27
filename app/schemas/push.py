"""Push notification request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class PushRequest(BaseModel):
    """Schema for triggering a push notification."""

    project_id: str = Field(..., min_length=1, max_length=36)
    stage_name: str = Field(..., min_length=1, max_length=20)
    push_type: str = Field(..., min_length=1, max_length=50)
    template_code: str | None = None
    trigger_type: str | None = None
    recipients: dict | None = None
    content: str | None = None


class PushResponse(BaseModel):
    """Schema for push notification API responses."""

    id: str
    status: str
    pushed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class PushLogResponse(BaseModel):
    """Schema for push log API responses."""

    id: str
    project_id: str
    stage_name: str
    push_type: str
    template_code: str | None
    trigger_type: str | None
    recipients: dict | None
    content: str | None
    status: str
    error_msg: str | None
    retry_count: int
    pushed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
