"""ProjectStage ORM model — tracks per-project stage progression."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ProjectStageRecord(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Records each stage a project enters, with status and timestamps."""

    __tablename__ = "project_stages"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    stage_name: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_started"
    )
    entered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        UniqueConstraint("project_id", "stage_name", name="uq_project_stage"),
        Index("idx_ps_project_stage", "project_id", "stage_name"),
        Index("idx_ps_status", "status"),
    )
