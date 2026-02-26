"""Project request/response schemas."""

from pydantic import BaseModel, Field

from app.enums.project_stage import ProjectStage


class ProjectCreate(BaseModel):
    """Schema for creating a project."""

    name: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    gitlab_project_id: str | None = None


class ProjectUpdate(BaseModel):
    """Schema for updating a project."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None


class ProjectResponse(BaseModel):
    """Schema for project API responses."""

    id: str
    name: str
    description: str | None
    stage: ProjectStage
    gitlab_project_id: str | None
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}
