"""MetricRecord repository."""

from app.models.metric_record import MetricRecord
from app.models.repositories.abstract_repository import AbstractRepository


class MetricRecordRepository(AbstractRepository[MetricRecord]):
    """Data access layer for MetricRecord entities."""

    model = MetricRecord
