"""Offline metrics collector for manually pushed data."""

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.app_exceptions import CollectorError
from app.exceptions.error_codes import ErrorCode, ErrorMessage
from app.models.repositories.project_repository import ProjectRepository
from app.services.strategies.collectors.abstract_collector import BaseCollector

logger = logging.getLogger(__name__)


class OfflineCollector(BaseCollector):
    """Accepts metric data pushed via API instead of pulling from external systems.

    Data is set externally via set_data() before execute() is called.
    Only rule_codes prefixed with ``offline_`` are accepted.
    """

    source_system: str = "offline"
    collect_type: str = "manual"

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)
        self.project_repo = ProjectRepository(session)
        self._pending_data: dict[str, Any] = {}

    def set_data(self, data: dict[str, Any]) -> None:
        """Set the metric data to be collected (called by the API layer)."""
        self._pending_data = data

    async def collect(
        self, project_id: str, stage_name: str, rule_code: str
    ) -> dict[str, Any]:
        if not rule_code.startswith("offline_"):
            raise CollectorError(
                f"Invalid rule_code for offline collector: {rule_code}",
                error_code=ErrorCode.OFFLINE_DATA_INVALID,
                user_message=ErrorMessage.get_message(ErrorCode.OFFLINE_DATA_INVALID),
            )

        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise CollectorError(
                f"Project not found: {project_id}",
                error_code=ErrorCode.RESOURCE_NOT_FOUND,
                user_message=ErrorMessage.get_message(ErrorCode.RESOURCE_NOT_FOUND),
            )

        if not self._pending_data:
            raise CollectorError(
                "No offline data provided",
                error_code=ErrorCode.OFFLINE_DATA_INVALID,
                user_message=ErrorMessage.get_message(ErrorCode.OFFLINE_DATA_INVALID),
            )

        raw = dict(self._pending_data)
        raw["_rule_code"] = rule_code
        return raw

    def transform(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in raw_data.items() if not k.startswith("_")}
