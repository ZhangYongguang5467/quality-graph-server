"""Abstract base class for metric collectors (Template Method pattern)."""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.app_exceptions import CollectorError
from app.exceptions.error_codes import ErrorCode, ErrorMessage
from app.models.metric_record import MetricRecord
from app.models.repositories.metric_record_repository import MetricRecordRepository

logger = logging.getLogger(__name__)


@dataclass
class CollectResult:
    """Result of a single metric collection."""

    rule_code: str
    stage_name: str
    source_system: str
    collect_type: str
    raw_data: dict[str, Any] = field(default_factory=dict)
    metric_data: dict[str, Any] = field(default_factory=dict)
    is_valid: bool = True


class BaseCollector(ABC):
    """Abstract base class for metric collectors.

    Implements the Template Method pattern:
        execute → collect → validate → transform → save
    """

    source_system: str = ""
    collect_type: str = ""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.metric_record_repo = MetricRecordRepository(session)

    async def execute(
        self, project_id: str, stage_name: str, rule_code: str
    ) -> list[CollectResult]:
        """Public Template Method: collect → validate → transform → save."""
        # Step 1: Collect raw data
        try:
            raw_data = await self.collect(project_id, stage_name, rule_code)
        except CollectorError:
            raise
        except Exception as exc:
            raise CollectorError(
                f"Collection failed for {self.source_system}/{rule_code}",
                error_code=ErrorCode.COLLECT_FAILED,
                user_message=ErrorMessage.get_message(ErrorCode.COLLECT_FAILED),
                original_exception=exc,
            ) from exc

        # Step 2: Validate
        is_valid = self.validate(raw_data)

        # Step 3: Transform (skip if invalid)
        metric_data: dict[str, Any] = {}
        if is_valid:
            try:
                metric_data = self.transform(raw_data)
            except Exception as exc:
                raise CollectorError(
                    f"Transform failed for {self.source_system}/{rule_code}",
                    error_code=ErrorCode.COLLECT_TRANSFORM_FAILED,
                    user_message=ErrorMessage.get_message(ErrorCode.COLLECT_TRANSFORM_FAILED),
                    original_exception=exc,
                ) from exc

        result = CollectResult(
            rule_code=rule_code,
            stage_name=stage_name,
            source_system=self.source_system,
            collect_type=self.collect_type,
            raw_data=raw_data,
            metric_data=metric_data,
            is_valid=is_valid,
        )

        # Step 4: Save
        await self._save(project_id, result)

        return [result]

    @abstractmethod
    async def collect(
        self, project_id: str, stage_name: str, rule_code: str
    ) -> dict[str, Any]:
        """Fetch raw data from the external source. Implemented by subclasses."""
        ...

    def validate(self, raw_data: dict[str, Any]) -> bool:
        """Validate collected raw data. Override for custom validation."""
        return bool(raw_data)

    @abstractmethod
    def transform(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        """Transform raw data into metric_data format. Implemented by subclasses."""
        ...

    async def _save(self, project_id: str, result: CollectResult) -> MetricRecord:
        """Persist a CollectResult as a MetricRecord."""
        record = MetricRecord(
            project_id=project_id,
            stage_name=result.stage_name,
            rule_code=result.rule_code,
            metric_data=result.metric_data,
            source_system=result.source_system,
            collect_type=result.collect_type,
            collected_at=datetime.now(UTC),
            is_valid=result.is_valid,
        )
        return await self.metric_record_repo.create(record)
