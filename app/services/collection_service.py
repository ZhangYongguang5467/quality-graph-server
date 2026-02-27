"""Collection orchestration service: stage-aware rule dispatch and structured result summary."""

import logging
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.repositories.project_repository import ProjectRepository
from app.models.repositories.quality_rule_repository import QualityRuleRepository
from app.services.stage_strategy_manager import StageStrategyManager
from app.services.strategies.collectors.abstract_collector import BaseCollector

logger = logging.getLogger(__name__)


@dataclass
class CollectionSummary:
    """Structured result of a single project collection run."""

    project_id: str
    stage_name: str
    total: int = 0
    succeeded: int = 0
    failed: int = 0
    skipped: int = 0
    errors: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "project_id": self.project_id,
            "stage_name": self.stage_name,
            "total": self.total,
            "succeeded": self.succeeded,
            "failed": self.failed,
            "skipped": self.skipped,
            "errors": self.errors,
        }


class CollectionService:
    """Orchestrates metric collection for projects with stage-aware rule filtering."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.project_repo = ProjectRepository(session)
        self.rule_repo = QualityRuleRepository(session)
        self._collector_map: dict[str, BaseCollector] | None = None

    def _build_collector_map(self) -> dict[str, BaseCollector]:
        """Build a source_system → collector index for O(1) lookup."""
        if self._collector_map is not None:
            return self._collector_map
        manager = StageStrategyManager()
        collectors = manager.load_collectors(self.session)
        self._collector_map = {c.source_system: c for c in collectors}
        return self._collector_map

    async def collect_project(self, project_id: str) -> CollectionSummary:
        """Run stage-filtered collection for a single project."""
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            logger.warning(f"Project {project_id} not found, skipping")
            return CollectionSummary(project_id=project_id, stage_name="", skipped=1)

        if project.status != "active":
            logger.info(f"Project {project_id} is inactive, skipping")
            return CollectionSummary(
                project_id=project_id, stage_name=project.current_stage, skipped=1
            )

        stage_name = project.current_stage
        collector_map = self._build_collector_map()

        # Fetch rules filtered by stage for each source system
        all_rules = []
        for source_system in collector_map:
            rules = await self.rule_repo.get_active_rules_by_source_and_stage(
                source_system, stage_name
            )
            all_rules.extend(rules)

        summary = CollectionSummary(
            project_id=project_id,
            stage_name=stage_name,
            total=len(all_rules),
        )

        for rule in all_rules:
            collector = collector_map.get(rule.data_source)
            if not collector:
                summary.skipped += 1
                continue
            try:
                await collector.execute(project_id, stage_name, rule.rule_code)
                summary.succeeded += 1
            except Exception as exc:
                summary.failed += 1
                summary.errors.append(
                    {"rule_code": rule.rule_code, "error": str(exc)}
                )
                logger.error(
                    f"Collection failed for project={project_id} "
                    f"rule={rule.rule_code}: {exc}"
                )

        await self.session.commit()
        logger.info(
            f"Collection for project {project_id}: "
            f"{summary.succeeded}/{summary.total} succeeded, "
            f"{summary.failed} failed, {summary.skipped} skipped"
        )
        return summary

    async def collect_all(self) -> dict:
        """Collect metrics for all active projects."""
        from sqlalchemy import select

        from app.models.project import Project

        stmt = select(Project).where(Project.status == "active")
        result = await self.session.execute(stmt)
        projects = list(result.scalars().all())

        logger.info(f"Found {len(projects)} active projects for collection")
        summaries = []
        for project in projects:
            summary = await self.collect_project(project.id)
            summaries.append(summary.to_dict())

        return {"project_count": len(projects), "summaries": summaries}
