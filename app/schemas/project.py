"""Project request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.enums.project_stage import ProjectStage


class ProjectCreate(BaseModel):
    """Schema for creating a project."""

    project_name: str = Field(..., min_length=1, max_length=200)
    project_code: str = Field(..., min_length=1, max_length=100)
    project_type: str | None = None
    description: str | None = None
    milestone_plan: dict | None = None
    dingtalk_webhook_url: str | None = None
    gitlab_project_id: str | None = None
    sonarqube_project_key: str | None = None
    zentao_project_id: str | None = None
    confluence_space_key: str | None = None


class ProjectUpdate(BaseModel):
    """Schema for updating a project."""

    project_name: str | None = Field(default=None, min_length=1, max_length=200)
    project_type: str | None = None
    description: str | None = None
    status: str | None = None
    milestone_plan: dict | None = None
    dingtalk_webhook_url: str | None = None
    gitlab_project_id: str | None = None
    sonarqube_project_key: str | None = None
    zentao_project_id: str | None = None
    confluence_space_key: str | None = None


class ProjectResponse(BaseModel):
    """Schema for project API responses."""

    id: str
    project_name: str
    project_code: str
    project_type: str | None
    description: str | None
    current_stage: ProjectStage
    status: str
    milestone_plan: dict | None
    dingtalk_webhook_url: str | None
    gitlab_project_id: str | None
    sonarqube_project_key: str | None
    zentao_project_id: str | None
    confluence_space_key: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
