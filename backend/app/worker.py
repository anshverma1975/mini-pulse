"""Auto sync. Needs two terminals:
celery -A app.worker worker  (add --pool=solo on Windows)
celery -A app.worker beat
"""
import ssl

from celery import Celery

from . import config, service

celery = Celery("pulse", broker=config.REDIS_URL)
if config.REDIS_URL.startswith("rediss://"):  # upstash uses TLS
    celery.conf.broker_use_ssl = {"ssl_cert_reqs": ssl.CERT_REQUIRED}
celery.conf.beat_schedule = {"sync-jira": {"task": "app.worker.sync_jira", "schedule": 900.0}}


@celery.task
def sync_jira() -> str:
    return service.sync_now().status
