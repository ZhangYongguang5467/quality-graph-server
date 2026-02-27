"""GitLab metrics collector."""

from typing import Any

from app.services.strategies.collectors.abstract_collector import BaseCollector


class GitLabCollector(BaseCollector):
    """Collects quality metrics from GitLab API."""

    source_system: str = "gitlab"
    collect_type: str = "api"

    async def collect(
        self, project_id: str, stage_name: str, rule_code: str
    ) -> dict[str, Any]:
        raise NotImplementedError

    def transform(self, raw_data: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError
