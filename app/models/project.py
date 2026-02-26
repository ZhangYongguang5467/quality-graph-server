"""Project and ProjectMember ORM models."""

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.enums.project_stage import ProjectStage
from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Project(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Project entity."""

    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    stage: Mapped[str] = mapped_column(
        String(20), nullable=False, default=ProjectStage.PROPOSAL.value
    )
    gitlab_project_id: Mapped[str | None] = mapped_column(String(50), nullable=True)


class ProjectMember(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Project member association."""

    __tablename__ = "project_members"

    project_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    user_name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)
