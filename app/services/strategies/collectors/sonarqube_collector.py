"""SonarQube metrics collector."""

import base64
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
    "sonarqube_measures": "_collect_measures",
    "sonarqube_quality_gate": "_collect_quality_gate",
    "sonarqube_scan_history": "_collect_scan_history",
}


class SonarQubeCollector(BaseCollector):
    """Collects quality metrics from SonarQube API."""

    source_system: str = "sonarqube"
    collect_type: str = "api"

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)
        self.sonarqube_url = settings.app.SONARQUBE_URL.rstrip("/")
        self.sonarqube_token = settings.app.SONARQUBE_TOKEN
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

        sonarqube_project_key = await self._resolve_sonarqube_project_key(project_id)
        handler = getattr(self, handler_name)
        raw_data = await handler(sonarqube_project_key)
        raw_data["_rule_code"] = rule_code
        return raw_data

    def transform(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        rule_code = raw_data.get("_rule_code", "")
        transform_name = f"_transform_{rule_code}"
        transformer = getattr(self, transform_name, None)
        if transformer:
            return transformer(raw_data)
        data = {k: v for k, v in raw_data.items() if not k.startswith("_")}
        return data

    # --- internal helpers ---

    async def _resolve_sonarqube_project_key(self, project_id: str) -> str:
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise CollectorError(
                f"Project not found: {project_id}",
                error_code=ErrorCode.RESOURCE_NOT_FOUND,
                user_message=ErrorMessage.get_message(ErrorCode.RESOURCE_NOT_FOUND),
            )
        if not project.sonarqube_project_key:
            raise CollectorError(
                f"SonarQube project key not configured for project {project_id}",
                error_code=ErrorCode.SONARQUBE_PROJECT_NOT_CONFIGURED,
                user_message=ErrorMessage.get_message(ErrorCode.SONARQUBE_PROJECT_NOT_CONFIGURED),
            )
        return project.sonarqube_project_key

    async def _sonarqube_get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = f"{self.sonarqube_url}{path}"
        credentials = base64.b64encode(f"{self.sonarqube_token}:".encode()).decode()
        headers = {"Authorization": f"Basic {credentials}"}
        try:
            resp = await http_client.request("GET", url, headers=headers, params=params)
            return resp.json()
        except Exception as exc:
            raise CollectorError(
                f"SonarQube API error: {path}",
                error_code=ErrorCode.SONARQUBE_API_ERROR,
                user_message=ErrorMessage.get_message(ErrorCode.SONARQUBE_API_ERROR),
                original_exception=exc,
            ) from exc

    # --- rule handlers ---

    async def _collect_measures(self, project_key: str) -> dict[str, Any]:
        metric_keys = (
            "bugs,vulnerabilities,duplicated_lines_density,code_smells,"
            "cognitive_complexity,coverage,ncloc,sqale_index,"
            "reliability_rating,security_rating"
        )
        data = await self._sonarqube_get(
            "/api/measures/component",
            params={"component": project_key, "metricKeys": metric_keys},
        )
        measures = data.get("component", {}).get("measures", [])
        result: dict[str, Any] = {}
        for m in measures:
            result[m["metric"]] = m["value"]
        return result

    async def _collect_quality_gate(self, project_key: str) -> dict[str, Any]:
        data = await self._sonarqube_get(
            "/api/qualitygates/project_status",
            params={"projectKey": project_key},
        )
        project_status = data.get("projectStatus", {})
        status = project_status.get("status", "UNKNOWN")
        conditions = project_status.get("conditions", [])
        return {"status": status, "conditions": conditions}

    async def _collect_scan_history(self, project_key: str) -> dict[str, Any]:
        data = await self._sonarqube_get(
            "/api/project_analyses/search",
            params={"project": project_key, "ps": 10},
        )
        analyses = data.get("analyses", [])
        return {"analyses": analyses, "total": len(analyses)}

    # --- transform helpers ---

    def _transform_sonarqube_measures(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in raw_data.items() if not k.startswith("_")}

    def _transform_sonarqube_quality_gate(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {"status": raw_data["status"], "conditions": raw_data["conditions"]}

    def _transform_sonarqube_scan_history(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        return {"analyses": raw_data["analyses"], "total": raw_data["total"]}
