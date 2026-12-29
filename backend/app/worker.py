"""Auto sync. Run: celery -A app.worker worker -B  (add --pool=solo on Windows)"""
from celery import Celery

from . import config, service

celery = Celery("pulse", broker=config.REDIS_URL)
celery.conf.beat_schedule = {"sync-jira": {"task": "app.worker.sync_jira", "schedule": 900.0}}


@celery.task
def sync_jira() -> str:
    return service.sync_now().status
