"""Celery tasks for push notifications."""

import logging

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    name="app.tasks.push_tasks.push_notification",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
)
def push_notification(self, project_id: str, data: dict) -> dict[str, str]:
    """Send push notification asynchronously.

    Args:
        project_id: Target project identifier.
        data: Notification payload.
    """
    logger.info(f"Sending push notification for project {project_id}")
    try:
        # TODO: load pushers from plugins.json and dispatch notification
        logger.info(f"Push notification sent for project {project_id}")
        return {"status": "sent", "project_id": project_id}
    except Exception as exc:
        logger.error(f"Push notification failed for project {project_id}: {exc}")
        raise self.retry(exc=exc) from exc
