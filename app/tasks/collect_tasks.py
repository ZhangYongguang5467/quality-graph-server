"""Celery tasks for metrics collection."""

import logging

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    name="app.tasks.collect_tasks.collect_all_metrics",
    bind=True,
    max_retries=3,
    default_retry_delay=120,
)
def collect_all_metrics(self) -> dict[str, str]:
    """Periodic task: collect quality metrics for all active projects.

    This task is triggered by Celery Beat on the hourly schedule.
    It dispatches individual collect_project_metrics tasks per project.
    """
    logger.info("Starting scheduled metrics collection for all projects")
    # TODO: query active projects and fan out collect_project_metrics per project
    logger.info("Scheduled metrics collection completed")
    return {"status": "completed"}


@celery_app.task(
    name="app.tasks.collect_tasks.collect_project_metrics",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def collect_project_metrics(self, project_id: str) -> dict[str, str]:
    """Collect metrics for a single project using configured collectors.

    Args:
        project_id: The project to collect metrics for.
    """
    logger.info(f"Collecting metrics for project {project_id}")
    try:
        # TODO: load collectors from plugins.json and run collection
        logger.info(f"Metrics collection completed for project {project_id}")
        return {"status": "completed", "project_id": project_id}
    except Exception as exc:
        logger.error(f"Metrics collection failed for project {project_id}: {exc}")
        raise self.retry(exc=exc) from exc
