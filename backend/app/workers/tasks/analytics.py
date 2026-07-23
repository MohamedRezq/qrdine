import logging
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name='app.workers.tasks.analytics.aggregate_daily')
def aggregate_daily():
    """Compute daily analytics snapshot and store in analytics table."""
    logger.info('Aggregating daily analytics...')
    # Implementation: read orders from yesterday, compute metrics, store in daily_analytics table
