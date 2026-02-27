"""Confluence metrics collector."""

import logging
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
    "confluence_space_naming": "_collect_space_naming",
    "confluence_documents_count": "_collect_documents_count",
    "confluence_dual_track_roadmap": "_collect_dual_track_roadmap",
    "confluence_qa_upload": "_collect_qa_upload",
    "confluence_test_script_json": "_collect_test_script_json",
}


class ConfluenceCollector(BaseCollector):
    """Collects quality metrics from Confluence REST API v1."""

    source_system: str = "confluence"
    collect_type: str = "api"

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)
        self.confluence_url = settings.app.CONFLUENCE_URL.rstrip("/")
        self.confluence_token = settings.app.CONFLUENCE_TOKEN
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

        space_key = await self._resolve_confluence_space_key(project_id)
        handler = getattr(self, handler_name)
        raw_data = await handler(space_key)
        raw_data["_rule_code"] = rule_code
        return raw_data

    def transform(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in raw_data.items() if not k.startswith("_")}

    # --- internal helpers ---

    async def _resolve_confluence_space_key(self, project_id: str) -> str:
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise CollectorError(
                f"Project not found: {project_id}",
                error_code=ErrorCode.RESOURCE_NOT_FOUND,
                user_message=ErrorMessage.get_message(ErrorCode.RESOURCE_NOT_FOUND),
            )
        if not project.confluence_space_key:
            raise CollectorError(
                f"Confluence space key not configured for project {project_id}",
                error_code=ErrorCode.CONFLUENCE_SPACE_NOT_CONFIGURED,
                user_message=ErrorMessage.get_message(ErrorCode.CONFLUENCE_SPACE_NOT_CONFIGURED),
            )
        return project.confluence_space_key

    async def _confluence_get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = f"{self.confluence_url}{path}"
        headers = {"Authorization": f"Bearer {self.confluence_token}"}
        try:
            resp = await http_client.request("GET", url, headers=headers, params=params)
            return resp.json()
        except Exception as exc:
            raise CollectorError(
                f"Confluence API error: {path}",
                error_code=ErrorCode.CONFLUENCE_API_ERROR,
                user_message=ErrorMessage.get_message(ErrorCode.CONFLUENCE_API_ERROR),
                original_exception=exc,
            ) from exc

    # --- rule handlers ---

    async def _collect_space_naming(self, space_key: str) -> dict[str, Any]:
        data = await self._confluence_get(f"/rest/api/space/{space_key}")
        return {"name": data.get("name", ""), "key": data.get("key", "")}

    async def _collect_documents_count(self, space_key: str) -> dict[str, Any]:
        data = await self._confluence_get(
            "/rest/api/content",
            params={"spaceKey": space_key, "type": "page", "limit": 0},
        )
        return {"count": data.get("size", 0)}

    async def _collect_dual_track_roadmap(self, space_key: str) -> dict[str, Any]:
        data = await self._confluence_get(
            "/rest/api/content",
            params={"spaceKey": space_key, "type": "page", "title": "双轨制版本路线图"},
        )
        results = data.get("results", [])
        return {"exists": len(results) > 0}

    async def _collect_qa_upload(self, space_key: str) -> dict[str, Any]:
        data = await self._confluence_get(
            "/rest/api/content",
            params={"spaceKey": space_key, "type": "page", "title": "Q&A"},
        )
        results = data.get("results", [])
        return {"exists": len(results) > 0}

    async def _collect_test_script_json(self, space_key: str) -> dict[str, Any]:
        data = await self._confluence_get(
            "/rest/api/content",
            params={"spaceKey": space_key, "type": "attachment", "expand": "version"},
        )
        results = data.get("results", [])
        json_files = [r.get("title", "") for r in results if r.get("title", "").endswith(".json")]
        return {"exists": len(json_files) > 0, "files": json_files}
