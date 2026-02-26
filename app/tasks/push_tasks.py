"""Celery async tasks for push notifications."""

from app.tasks.celery_app import celery_app


@celery_app.task(name="push_notification")
def push_notification(project_id: str, data: dict) -> None:
    """Send push notification asynchronously.

    Args:
        project_id: Target project identifier.
        data: Notification payload.
    """
    raise NotImplementedError
