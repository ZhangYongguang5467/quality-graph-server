"""Celery tasks for metrics collection."""

import asyncio
import logging

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


async def _collect_all_async() -> dict[str, str]:
    """Query active projects and fan out collection tasks."""
    from sqlalchemy import select

    from app.database.database_setup import async_session_factory
    from app.models.project import Project

    async with async_session_factory() as session:
        stmt = select(Project).where(Project.status == "active")
        result = await session.execute(stmt)
        projects = list(result.scalars().all())

    logger.info(f"Found {len(projects)} active projects for collection")
    for project in projects:
        collect_project_metrics.delay(project.id)

    return {"status": "dispatched", "project_count": str(len(projects))}


async def _collect_project_async(project_id: str) -> dict[str, str]:
    """Delegate collection to CollectionService."""
    from app.database.database_setup import async_session_factory
    from app.services.collection_service import CollectionService

    async with async_session_factory() as session:
        service = CollectionService(session)
        summary = await service.collect_project(project_id)

    return {
        "status": "completed" if summary.failed == 0 and summary.skipped == 0 else "completed_with_issues",
        "project_id": summary.project_id,
        "stage_name": summary.stage_name,
        "total": str(summary.total),
        "succeeded": str(summary.succeeded),
        "failed": str(summary.failed),
        "skipped": str(summary.skipped),
    }



@celery_app.task(
    name="app.tasks.collect_tasks.collect_all_metrics",
    bind=True,
    max_retries=3,
    default_retry_delay=120,
)
def collect_all_metrics(self) -> dict[str, str]:
    """Periodic task: collect quality metrics for all active projects."""
    logger.info("Starting scheduled metrics collection for all projects")
    try:
        result = asyncio.run(_collect_all_async())
        logger.info("Scheduled metrics collection dispatched")
        return result
    except Exception as exc:
        logger.error(f"Scheduled metrics collection failed: {exc}")
        raise self.retry(exc=exc) from exc


@celery_app.task(
    name="app.tasks.collect_tasks.collect_project_metrics",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def collect_project_metrics(self, project_id: str) -> dict[str, str]:
    """Collect metrics for a single project using configured collectors."""
    logger.info(f"Collecting metrics for project {project_id}")
    try:
        result = asyncio.run(_collect_project_async(project_id))
        logger.info(f"Metrics collection completed for project {project_id}")
        return result
    except Exception as exc:
        logger.error(f"Metrics collection failed for project {project_id}: {exc}")
        raise self.retry(exc=exc) from exc
