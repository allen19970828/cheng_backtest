"""Celery 應用定"""
from celery import Celery
from ..config import CELERY_BROKER_URL, CELERY_RESULT_BACKEND

app = Celery(
    "cheng_backtest",
    broker=CELERY_BROKER_URL,
    backend=CELERY_RESULT_BACKEND,
)

app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    result_expires=86400 * 7,
)

# Auto-discover tasks
app.autodiscover_tasks(["app.tasks"])
