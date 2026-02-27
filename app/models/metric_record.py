"""MetricRecord ORM model — stores collected quality metric data."""

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class MetricRecord(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A single metric data point collected from an external source."""

    __tablename__ = "metric_records"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    stage_name: Mapped[str] = mapped_column(String(20), nullable=False)
    rule_code: Mapped[str] = mapped_column(String(100), nullable=False)
    metric_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    source_system: Mapped[str | None] = mapped_column(String(100), nullable=True)
    collect_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    collected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_valid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    __table_args__ = (
        Index("idx_mr_project_stage", "project_id", "stage_name"),
        Index("idx_mr_rule", "rule_code"),
        Index("idx_mr_collected_at", "collected_at"),
    )
