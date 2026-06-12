from celery import Celery
from src.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "remitbridge",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "src.workers.payment_tasks",
        "src.workers.notification_tasks",
        "src.workers.monitoring_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "process-scheduled-payments": {
            "task": "src.workers.payment_tasks.process_scheduled_payments",
            "schedule": 60.0,  # every minute
        },
        "retry-failed-payments": {
            "task": "src.workers.payment_tasks.retry_failed_payments",
            "schedule": 300.0,  # every 5 minutes
        },
        "flush-pending-notifications": {
            "task": "src.workers.notification_tasks.flush_pending_notifications",
            "schedule": 30.0,
        },
    },
)
