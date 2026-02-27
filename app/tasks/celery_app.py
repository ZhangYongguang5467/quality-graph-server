"""Celery application configuration with beat schedule and task autodiscovery."""

from celery import Celery
from celery.schedules import crontab

from app.config.settings import settings

celery_app = Celery(
    "quality_graph",
    broker=settings.app.CELERY_BROKER_URL,
    backend=settings.app.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    # Serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    # Timezone
    timezone="UTC",
    enable_utc=True,
    # Task tracking
    task_track_started=True,
    # Retry policy defaults
    task_default_retry_delay=60,
    task_max_retries=3,
    # Result expiry (24 hours)
    result_expires=86400,
    # Worker prefetch (1 task at a time for fairness)
    worker_prefetch_multiplier=1,
    # Late ack (only ack after task completes)
    task_acks_late=True,
    # Reject on worker lost (requeue task)
    task_reject_on_worker_lost=True,
)

# Autodiscover tasks in app.tasks package
celery_app.autodiscover_tasks(["app.tasks"])

# Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    "collect-metrics-hourly": {
        "task": "app.tasks.collect_tasks.collect_all_metrics",
        "schedule": crontab(minute=0),  # every hour at :00
        "options": {"queue": "default"},
    },
}
