"""Celery application configuration."""

from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "governance_copilot",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks.jobs"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "run-quality-checks-hourly": {
            "task": "app.tasks.jobs.run_quality_checks",
            "schedule": crontab(minute=0),
        },
        "sync-openmetadata-daily": {
            "task": "app.tasks.jobs.sync_openmetadata",
            "schedule": crontab(hour=2, minute=0),
        },
        "reindex-embeddings-daily": {
            "task": "app.tasks.jobs.reindex_embeddings",
            "schedule": crontab(hour=3, minute=0),
        },
    },
)
