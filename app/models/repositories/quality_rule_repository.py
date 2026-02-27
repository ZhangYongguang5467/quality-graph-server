"""QualityRule repository."""

from sqlalchemy import select

from app.models.quality_rule import QualityRule
from app.models.repositories.abstract_repository import AbstractRepository


class QualityRuleRepository(AbstractRepository[QualityRule]):
    """Data access layer for QualityRule entities."""

    model = QualityRule

    async def get_active_rules_by_source(self, data_source: str) -> list[QualityRule]:
        """Return all active rules for a given data source."""
        stmt = select(QualityRule).where(
            QualityRule.data_source == data_source,
            QualityRule.is_active.is_(True),
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_all_active_rules(self) -> list[QualityRule]:
        """Return all active rules regardless of data source."""
        stmt = select(QualityRule).where(QualityRule.is_active.is_(True))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_active_rules_by_source_and_stage(
        self, data_source: str, stage_name: str
    ) -> list[QualityRule]:
        """Return active rules for a given data source and stage."""
        stmt = select(QualityRule).where(
            QualityRule.data_source == data_source,
            QualityRule.stage_name == stage_name,
            QualityRule.is_active.is_(True),
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
