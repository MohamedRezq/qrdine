import logging
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name='app.workers.tasks.messaging.send_campaign_task', bind=True, max_retries=3)
def send_campaign_task(self, campaign_id: str):
    """Send a campaign to all matching customers via SMS/WhatsApp."""
    try:
        import asyncio
        asyncio.run(_send_campaign(campaign_id))
    except Exception as exc:
        logger.error('Campaign send failed: %s', exc)
        raise self.retry(exc=exc, countdown=60 * (self.request.retries + 1))


async def _send_campaign(campaign_id: str):
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    from sqlalchemy import select
    from app.core.config import settings
    from app.models.campaign import Campaign
    from app.models.customer import Customer
    from datetime import datetime, UTC

    engine = create_async_engine(settings.DATABASE_URL)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as session:
        result = await session.execute(select(Campaign).where(Campaign.id == campaign_id))
        campaign = result.scalar_one_or_none()
        if not campaign:
            return

        # Get customers matching segment
        q = select(Customer).where(Customer.tenant_id == campaign.tenant_id)
        seg = campaign.segment_config

        if seg.get('tier'):
            q = q.where(Customer.tier == seg['tier'])
        if seg.get('min_spend'):
            q = q.where(Customer.total_spend >= seg['min_spend'])

        customers_result = await session.execute(q)
        customers = customers_result.scalars().all()

        sent = 0
        for customer in customers:
            try:
                # In production: call Unifonic or 360dialog
                logger.info('Sending to %s: %s', customer.phone, campaign.message_body[:50])
                sent += 1
            except Exception as e:
                logger.warning('Failed to send to %s: %s', customer.phone, e)

        campaign.status = 'sent'
        campaign.total_sent = sent
        campaign.total_delivered = sent
        campaign.sent_at = datetime.now(UTC)
        await session.commit()

    await engine.dispose()
