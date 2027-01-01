from celery import Celery
from kombu import Queue

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "monitorpulse",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.workers.health_tasks",
    ],
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    result_expires=3600,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_default_queue="monitoring",
    task_queues=(
        Queue("monitoring"),
        Queue("notifications"),
        Queue("ssl"),
        Queue("ai"),
    ),
    task_routes={
        "app.workers.monitoring_tasks.*": {"queue": "monitoring"},
        "app.workers.notification_tasks.*": {"queue": "notifications"},
        "app.workers.ssl_tasks.*": {"queue": "ssl"},
        "app.workers.ai_tasks.*": {"queue": "ai"},
        "app.workers.health_tasks.*": {"queue": "monitoring"},
    },
    beat_schedule={
        # Phase 6 will register the database-driven monitor dispatcher here
    },
)
