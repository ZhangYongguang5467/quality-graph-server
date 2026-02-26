"""GitLab metrics collector."""

from typing import Any

from app.services.strategies.collectors.abstract_collector import BaseCollector


class GitLabCollector(BaseCollector):
    """Collects quality metrics from GitLab API."""

    async def collect(self, project_id: str) -> dict[str, Any]:
        raise NotImplementedError
