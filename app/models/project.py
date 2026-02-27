"""Project and ProjectMember ORM models."""

from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.enums.project_stage import ProjectStage
from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Project(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Project entity."""

    __tablename__ = "projects"

    project_name: Mapped[str] = mapped_column(String(200), nullable=False)
    project_code: Mapped[str] = mapped_column(
        String(100), unique=True, index=True, nullable=False
    )
    project_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_stage: Mapped[str] = mapped_column(
        String(20), nullable=False, default=ProjectStage.PROPOSAL.value
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active"
    )
    milestone_plan: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    dingtalk_webhook_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )
    gitlab_project_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    sonarqube_project_key: Mapped[str | None] = mapped_column(String(100), nullable=True)
    zentao_project_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    confluence_space_key: Mapped[str | None] = mapped_column(String(100), nullable=True)


class ProjectMember(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Project member association."""

    __tablename__ = "project_members"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    dingtalk_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    __table_args__ = (
        UniqueConstraint("project_id", "user_name", "role", name="uq_member_project_user_role"),
    )
