"""ZenTao metrics collector."""

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.exceptions.app_exceptions import CollectorError
from app.exceptions.error_codes import ErrorCode, ErrorMessage
from app.models.repositories.metric_record_repository import MetricRecordRepository
from app.models.repositories.project_repository import ProjectRepository
from app.services.strategies.collectors.abstract_collector import BaseCollector
from app.utils import http_client

logger = logging.getLogger(__name__)

_RULE_HANDLERS: dict[str, str] = {
    "zentao_bug_stats": "_collect_bug_stats",
    "zentao_bug_defect_density": "_collect_bug_defect_density",
    "zentao_task_status": "_collect_task_status",
    "zentao_all_bugs_closed": "_collect_all_bugs_closed",
    "zentao_bug_resolution": "_collect_bug_resolution",
}

_INVALID_RESOLUTIONS: set[str] = {"bydesign", "duplicate", "notrepro"}


class ZenTaoCollector(BaseCollector):
    """Collects quality metrics from ZenTao API."""

    source_system: str = "zentao"
    collect_type: str = "api"

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)
        self.zentao_url = settings.app.ZENTAO_URL.rstrip("/")
        self.zentao_token = settings.app.ZENTAO_TOKEN
        self.project_repo = ProjectRepository(session)
        self.metric_record_repo = MetricRecordRepository(session)

    # --- public interface (Template Method hooks) ---

    async def collect(
        self, project_id: str, stage_name: str, rule_code: str
    ) -> dict[str, Any]:
        handler_name = _RULE_HANDLERS.get(rule_code)
        if not handler_name:
            raise CollectorError(
                f"Unknown rule_code: {rule_code}",
                error_code=ErrorCode.COLLECT_FAILED,
                user_message=ErrorMessage.get_message(ErrorCode.COLLECT_FAILED),
            )

        zentao_project_id = await self._resolve_zentao_project_id(project_id)
        handler = getattr(self, handler_name)
        raw_data = await handler(zentao_project_id, project_id)
        raw_data["_rule_code"] = rule_code
        return raw_data

    def transform(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        rule_code = raw_data.get("_rule_code", "")
        transform_name = f"_transform_{rule_code}"
        transformer = getattr(self, transform_name, None)
        if transformer:
            return transformer(raw_data)
        return {k: v for k, v in raw_data.items() if not k.startswith("_")}

    # --- internal helpers ---

    async def _resolve_zentao_project_id(self, project_id: str) -> str:
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise CollectorError(
                f"Project not found: {project_id}",
                error_code=ErrorCode.RESOURCE_NOT_FOUND,
                user_message=ErrorMessage.get_message(ErrorCode.RESOURCE_NOT_FOUND),
            )
        if not project.zentao_project_id:
            raise CollectorError(
                f"ZenTao project ID not configured for project {project_id}",
                error_code=ErrorCode.ZENTAO_PROJECT_NOT_CONFIGURED,
                user_message=ErrorMessage.get_message(ErrorCode.ZENTAO_PROJECT_NOT_CONFIGURED),
            )
        return project.zentao_project_id

    async def _zentao_get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = f"{self.zentao_url}{path}"
        headers = {"Token": self.zentao_token}
        try:
            resp = await http_client.request("GET", url, headers=headers, params=params)
            return resp.json()
        except Exception as exc:
            raise CollectorError(
                f"ZenTao API error: {path}",
                error_code=ErrorCode.ZENTAO_API_ERROR,
                user_message=ErrorMessage.get_message(ErrorCode.ZENTAO_API_ERROR),
                original_exception=exc,
            ) from exc

    # --- rule handlers ---

    async def _collect_bug_stats(
        self, zentao_project_id: str, project_id: str
    ) -> dict[str, Any]:
        data = await self._zentao_get(
            "/bugs", params={"product": zentao_project_id, "limit": 500}
        )
        bugs: list[dict[str, Any]] = data.get("bugs", [])
        total = len(bugs)
        invalid = sum(
            1 for b in bugs if b.get("resolution") in _INVALID_RESOLUTIONS
        )
        valid = total - invalid
        active = sum(1 for b in bugs if b.get("status") == "active")
        valid_rate = round(valid / total * 100, 2) if total > 0 else 0.0
        active_rate = round(active / total * 100, 2) if total > 0 else 0.0
        return {
            "total": total,
            "invalid": invalid,
            "valid": valid,
            "active": active,
            "valid_rate": valid_rate,
            "active_rate": active_rate,
        }

    async def _collect_bug_defect_density(
        self, zentao_project_id: str, project_id: str
    ) -> dict[str, Any]:
        data = await self._zentao_get(
            "/bugs", params={"product": zentao_project_id, "limit": 500}
        )
        bugs: list[dict[str, Any]] = data.get("bugs", [])
        total = len(bugs)
        invalid = sum(
            1 for b in bugs if b.get("resolution") in _INVALID_RESOLUTIONS
        )
        valid = total - invalid

        record = await self.metric_record_repo.get_latest_by_rule_code(
            project_id, "sonarqube_measures"
        )
        ncloc = (
            int(record.metric_data.get("ncloc", 0))
            if record and record.metric_data
            else 0
        )
        density = round(valid / ncloc * 1000, 2) if ncloc > 0 else 0.0
        return {
            "valid_bug_count": valid,
            "ncloc": ncloc,
            "defect_density": density,
        }

    async def _collect_task_status(
        self, zentao_project_id: str, project_id: str
    ) -> dict[str, Any]:
        data = await self._zentao_get(
            f"/projects/{zentao_project_id}/tasks", params={"limit": 500}
        )
        tasks: list[dict[str, Any]] = data.get("tasks", [])
        total = len(tasks)
        status_dist: dict[str, int] = {}
        for t in tasks:
            status = t.get("status", "unknown")
            status_dist[status] = status_dist.get(status, 0) + 1
        return {"total": total, "status_distribution": status_dist}

    async def _collect_all_bugs_closed(
        self, zentao_project_id: str, project_id: str
    ) -> dict[str, Any]:
        data = await self._zentao_get(
            "/bugs",
            params={"product": zentao_project_id, "status": "active"},
        )
        bugs: list[dict[str, Any]] = data.get("bugs", [])
        active_count = len(bugs)
        return {"all_closed": active_count == 0, "active_count": active_count}

    async def _collect_bug_resolution(
        self, zentao_project_id: str, project_id: str
    ) -> dict[str, Any]:
        data = await self._zentao_get(
            "/bugs", params={"product": zentao_project_id, "limit": 500}
        )
        bugs: list[dict[str, Any]] = data.get("bugs", [])
        total = len(bugs)
        resolution_dist: dict[str, int] = {}
        for b in bugs:
            resolution = b.get("resolution", "none")
            resolution_dist[resolution] = resolution_dist.get(resolution, 0) + 1
        return {"total": total, "resolution_distribution": resolution_dist}

    # --- transform helpers ---

    def _transform_zentao_bug_stats(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in raw_data.items() if not k.startswith("_")}

    def _transform_zentao_bug_defect_density(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in raw_data.items() if not k.startswith("_")}

    def _transform_zentao_task_status(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in raw_data.items() if not k.startswith("_")}

    def _transform_zentao_all_bugs_closed(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in raw_data.items() if not k.startswith("_")}

    def _transform_zentao_bug_resolution(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in raw_data.items() if not k.startswith("_")}
