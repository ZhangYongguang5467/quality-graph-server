"""QualityRule repository."""

from app.models.quality_rule import QualityRule
from app.models.repositories.abstract_repository import AbstractRepository


class QualityRuleRepository(AbstractRepository[QualityRule]):
    """Data access layer for QualityRule entities."""

    model = QualityRule
