"""Project member request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class MemberCreate(BaseModel):
    """Schema for adding a project member."""

    user_name: str = Field(..., min_length=1, max_length=100)
    role: str = Field(..., min_length=1, max_length=50)
    phone: str | None = None
    dingtalk_id: str | None = None


class MemberResponse(BaseModel):
    """Schema for project member API responses."""

    id: str
    project_id: str
    user_name: str
    role: str
    phone: str | None
    dingtalk_id: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
