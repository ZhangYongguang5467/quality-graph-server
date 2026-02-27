"""StageChangeLog repository."""

from app.models.repositories.abstract_repository import AbstractRepository
from app.models.stage_change_log import StageChangeLog


class StageChangeLogRepository(AbstractRepository[StageChangeLog]):
    """Data access layer for StageChangeLog entities."""

    model = StageChangeLog
