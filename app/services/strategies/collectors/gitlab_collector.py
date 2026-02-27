"""GitLab metrics collector."""

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.exceptions.app_exceptions import CollectorError
from app.exceptions.error_codes import ErrorCode, ErrorMessage
from app.models.repositories.project_repository import ProjectRepository
from app.services.strategies.collectors.abstract_collector import BaseCollector
from app.utils import http_client

logger = logging.getLogger(__name__)

_RULE_HANDLERS: dict[str, str] = {
    "gitlab_mr_merge_rate": "_collect_mr_merge_rate",
    "gitlab_mr_review_coverage": "_collect_mr_review_coverage",
    "gitlab_pipeline_success_rate": "_collect_pipeline_success_rate",
    "gitlab_commit_frequency": "_collect_commit_frequency",
}


class GitLabCollector(BaseCollector):
    """Collects quality metrics from GitLab API."""

    source_system: str = "gitlab"
    collect_type: str = "api"

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)
        self.gitlab_url = settings.app.GITLAB_URL.rstrip("/")
        self.gitlab_token = settings.app.GITLAB_TOKEN
        self.project_repo = ProjectRepository(session)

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

        gitlab_project_id = await self._resolve_gitlab_project_id(project_id)
        handler = getattr(self, handler_name)
        raw_data = await handler(gitlab_project_id)
        raw_data["_rule_code"] = rule_code
        return raw_data

    def transform(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        rule_code = raw_data.get("_rule_code", "")
        transform_name = f"_transform_{rule_code}"
        transformer = getattr(self, transform_name, None)
        if transformer:
            return transformer(raw_data)
        # Default: strip internal key and return as-is
        data = {k: v for k, v in raw_data.items() if not k.startswith("_")}
        return data

    # --- internal helpers ---

    async def _resolve_gitlab_project_id(self, project_id: str) -> str:
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise CollectorError(
                f"Project not found: {project_id}",
                error_code=ErrorCode.RESOURCE_NOT_FOUND,
                user_message=ErrorMessage.get_message(ErrorCode.RESOURCE_NOT_FOUND),
            )
        if not project.gitlab_project_id:
            raise CollectorError(
                f"GitLab project ID not configured for project {project_id}",
                error_code=ErrorCode.GITLAB_PROJECT_NOT_CONFIGURED,
                user_message=ErrorMessage.get_message(ErrorCode.GITLAB_PROJECT_NOT_CONFIGURED),
            )
        return project.gitlab_project_id

    async def _gitlab_get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = f"{self.gitlab_url}/api/v4{path}"
        headers = {"PRIVATE-TOKEN": self.gitlab_token}
        try:
            resp = await http_client.request("GET", url, headers=headers, params=params)
            return resp.json()
        except Exception as exc:
            raise CollectorError(
                f"GitLab API error: {path}",
                error_code=ErrorCode.GITLAB_API_ERROR,
                user_message=ErrorMessage.get_message(ErrorCode.GITLAB_API_ERROR),
                original_exception=exc,
            ) from exc

    async def _gitlab_get_paginated(
        self, path: str, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        params = dict(params or {})
        params.setdefault("per_page", 100)
        params["page"] = 1
        all_items: list[dict[str, Any]] = []

        url = f"{self.gitlab_url}/api/v4{path}"
        headers = {"PRIVATE-TOKEN": self.gitlab_token}

        try:
            while True:
                resp = await http_client.request(
                    "GET", url, headers=headers, params=params
                )
                items = resp.json()
                if not isinstance(items, list):
                    break
                all_items.extend(items)
                total_pages = int(resp.headers.get("x-total-pages", "1"))
                if params["page"] >= total_pages:
                    break
                params["page"] += 1
        except CollectorError:
            raise
        except Exception as exc:
            raise CollectorError(
                f"GitLab API pagination error: {path}",
                error_code=ErrorCode.GITLAB_API_ERROR,
                user_message=ErrorMessage.get_message(ErrorCode.GITLAB_API_ERROR),
                original_exception=exc,
            ) from exc

        return all_items

    @staticmethod
    def _thirty_days_ago() -> str:
        return (datetime.now(UTC) - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")

    # --- rule handlers ---

    async def _collect_mr_merge_rate(self, gitlab_project_id: str) -> dict[str, Any]:
        since = self._thirty_days_ago()
        mrs = await self._gitlab_get_paginated(
            f"/projects/{gitlab_project_id}/merge_requests",
            params={"state": "all", "created_after": since},
        )
        total = len(mrs)
        merged = sum(1 for mr in mrs if mr.get("state") == "merged")
        rate = round(merged / total * 100, 2) if total > 0 else 0.0
        return {"total": total, "merged": merged, "rate": rate}

    async def _collect_mr_review_coverage(self, gitlab_project_id: str) -> dict[str, Any]:
        since = self._thirty_days_ago()
        mrs = await self._gitlab_get_paginated(
            f"/projects/{gitlab_project_id}/merge_requests",
            params={"state": "all", "created_after": since},
        )
        total = len(mrs)
        reviewed = 0
        for mr in mrs:
            approvals = await self._gitlab_get(
                f"/projects/{gitlab_project_id}/merge_requests/{mr['iid']}/approvals"
            )
            if approvals.get("approved_by"):
                reviewed += 1
        rate = round(reviewed / total * 100, 2) if total > 0 else 0.0
        return {"total": total, "reviewed": reviewed, "rate": rate}

    async def _collect_pipeline_success_rate(self, gitlab_project_id: str) -> dict[str, Any]:
        since = self._thirty_days_ago()
        pipelines = await self._gitlab_get_paginated(
            f"/projects/{gitlab_project_id}/pipelines",
            params={"updated_after": since},
        )
        total = len(pipelines)
        success = sum(1 for p in pipelines if p.get("status") == "success")
        rate = round(success / total * 100, 2) if total > 0 else 0.0
        return {"total": total, "success": success, "rate": rate}

    async def _collect_commit_frequency(self, gitlab_project_id: str) -> dict[str, Any]:
        since = self._thirty_days_ago()
        commits = await self._gitlab_get_paginated(
            f"/projects/{gitlab_project_id}/repository/commits",
            params={"since": since},
        )
        total = len(commits)
        frequency = round(total / 30, 2)
        return {"total": total, "frequency": frequency}

    # --- transform helpers ---

    def _transform_gitlab_mr_merge_rate(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {"total": raw_data["total"], "merged": raw_data["merged"], "rate": raw_data["rate"]}

    def _transform_gitlab_mr_review_coverage(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {"total": raw_data["total"], "reviewed": raw_data["reviewed"], "rate": raw_data["rate"]}

    def _transform_gitlab_pipeline_success_rate(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {"total": raw_data["total"], "success": raw_data["success"], "rate": raw_data["rate"]}

    def _transform_gitlab_commit_frequency(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {"total": raw_data["total"], "frequency": raw_data["frequency"]}
