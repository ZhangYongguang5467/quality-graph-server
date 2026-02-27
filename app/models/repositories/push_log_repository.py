"""PushLog repository."""

from app.models.push_log import PushLog
from app.models.repositories.abstract_repository import AbstractRepository


class PushLogRepository(AbstractRepository[PushLog]):
    """Data access layer for PushLog entities."""

    model = PushLog
