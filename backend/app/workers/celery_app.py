from celery import Celery
from celery.schedules import crontab
from kombu import Queue

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "monitorpulse",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.workers.health_tasks",
        "app.workers.monitoring_tasks",
        "app.workers.notification_tasks",
        "app.workers.ssl_tasks",
        "app.workers.ai_tasks",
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
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=45,
    task_time_limit=60,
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
        "dispatch-due-monitors-every-15s": {
            "task": "app.workers.monitoring_tasks.dispatch_due_monitors",
            "schedule": 15.0,
            "options": {"queue": "monitoring"},
        },
        "dispatch-ssl-checks-every-6h": {
            "task": "app.workers.ssl_tasks.dispatch_ssl_checks",
            "schedule": crontab(minute=0, hour="*/6"),
            "options": {"queue": "ssl"},
        },
    },
)
