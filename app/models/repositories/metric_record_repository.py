"""MetricRecord repository."""

from sqlalchemy import select

from app.models.metric_record import MetricRecord
from app.models.repositories.abstract_repository import AbstractRepository


class MetricRecordRepository(AbstractRepository[MetricRecord]):
    """Data access layer for MetricRecord entities."""

    model = MetricRecord

    async def get_latest_by_rule_code(
        self, project_id: str, rule_code: str
    ) -> MetricRecord | None:
        stmt = (
            select(MetricRecord)
            .where(
                MetricRecord.project_id == project_id,
                MetricRecord.rule_code == rule_code,
            )
            .order_by(MetricRecord.collected_at.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
