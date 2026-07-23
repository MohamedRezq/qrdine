from celery import Celery
from app.core.config import settings

celery_app = Celery(
    'qrdine',
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        'app.workers.tasks.messaging',
        'app.workers.tasks.loyalty',
        'app.workers.tasks.analytics',
    ],
)

celery_app.conf.update(
    task_serializer='json',
    result_serializer='json',
    accept_content=['json'],
    timezone='Africa/Cairo',
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        'expire-points-daily': {
            'task': 'app.workers.tasks.loyalty.expire_points',
            'schedule': 86400.0,  # every 24h
        },
        'winback-check-daily': {
            'task': 'app.workers.tasks.loyalty.check_winback',
            'schedule': 86400.0,
        },
        'birthday-offers-daily': {
            'task': 'app.workers.tasks.loyalty.send_birthday_offers',
            'schedule': 86400.0,
        },
    },
)
