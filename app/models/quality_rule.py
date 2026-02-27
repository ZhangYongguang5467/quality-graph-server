"""QualityRule ORM model — configurable quality check rules per stage."""

from sqlalchemy import JSON, Boolean, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class QualityRule(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Defines a quality rule that can be evaluated against collected metrics."""

    __tablename__ = "quality_rules"

    stage_name: Mapped[str] = mapped_column(String(20), nullable=False)
    rule_code: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    rule_name: Mapped[str] = mapped_column(String(200), nullable=False)
    check_items: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    data_source: Mapped[str | None] = mapped_column(String(100), nullable=True)
    threshold: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    collect_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )

    __table_args__ = (
        Index("idx_qr_stage", "stage_name"),
        Index("idx_qr_collect_type", "collect_type"),
    )
