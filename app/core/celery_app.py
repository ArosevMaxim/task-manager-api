from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "task_manager",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks.scheduler"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,
    result_expires=3600,
)

celery_app.conf.beat_schedule = {
    "spawn-recurring-tasks": {
        "task": "app.tasks.scheduler.spawn_recurring",
        "schedule": crontab(minute="*/5"),
    },
    "auto-start-due-tasks": {
        "task": "app.tasks.scheduler.auto_start",
        "schedule": crontab(minute="*/5"),
    },
}
