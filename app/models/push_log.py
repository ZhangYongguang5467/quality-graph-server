"""PushLog ORM model — records notification push attempts."""

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class PushLog(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Tracks each notification push with status and retry info."""

    __tablename__ = "push_logs"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    stage_name: Mapped[str] = mapped_column(String(20), nullable=False)
    push_type: Mapped[str] = mapped_column(String(50), nullable=False)
    template_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    trigger_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    recipients: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending"
    )
    error_msg: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    pushed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        Index("idx_pl_project_stage", "project_id", "stage_name"),
        Index("idx_pl_status", "status"),
        Index("idx_pl_pushed_at", "pushed_at"),
    )
