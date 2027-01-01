from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.health_tasks.ping")
def ping() -> str:
    """Lightweight connectivity task to verify Celery worker execution."""
    return "pong"
