from celery import Celery

from app.config.settings import settings

celery_app = Celery(
    "quality_graph",
    broker=settings.app.CELERY_BROKER_URL,
    backend=settings.app.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)
