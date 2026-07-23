import logging
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name='app.workers.tasks.loyalty.expire_points')
def expire_points():
    """Expire loyalty points past their expiry date."""
    import asyncio
    asyncio.run(_expire_points())


@celery_app.task(name='app.workers.tasks.loyalty.check_winback')
def check_winback():
    """Issue win-back offers to inactive customers."""
    import asyncio
    asyncio.run(_check_winback())


@celery_app.task(name='app.workers.tasks.loyalty.send_birthday_offers')
def send_birthday_offers():
    """Send birthday offers to customers whose birthday is today."""
    import asyncio
    asyncio.run(_send_birthday_offers())


async def _expire_points():
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    from sqlalchemy import select
    from app.core.config import settings
    from app.models.loyalty import LoyaltyTransaction
    from app.models.customer import Customer
    from datetime import datetime, UTC

    engine = create_async_engine(settings.DATABASE_URL)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as session:
        now = datetime.now(UTC)
        # Only find earn transactions that haven't been expired yet
        result = await session.execute(
            select(LoyaltyTransaction).where(
                LoyaltyTransaction.expires_at <= now,
                LoyaltyTransaction.type == 'earn',
            )
        )
        expired = result.scalars().all()

        for txn in expired:
            # Check if we already created an expire transaction for this earn
            existing = await session.execute(
                select(LoyaltyTransaction).where(
                    LoyaltyTransaction.customer_id == txn.customer_id,
                    LoyaltyTransaction.type == 'expire',
                    LoyaltyTransaction.description == f'Expired points from txn {txn.id}',
                )
            )
            if existing.scalar_one_or_none():
                continue  # Already expired, skip (idempotent)

            customer_result = await session.execute(
                select(Customer).where(Customer.id == txn.customer_id)
            )
            customer = customer_result.scalar_one_or_none()
            if customer and customer.points_balance > 0:
                points_to_expire = min(txn.points, customer.points_balance)
                customer.points_balance -= points_to_expire
                expiry_txn = LoyaltyTransaction(
                    tenant_id=txn.tenant_id,
                    customer_id=txn.customer_id,
                    type='expire',
                    points=-points_to_expire,
                    balance_after=customer.points_balance,
                    description=f'Expired points from txn {txn.id}',
                )
                session.add(expiry_txn)
        await session.commit()
    await engine.dispose()
    logger.info('Point expiry check completed')


async def _check_winback():
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    from sqlalchemy import select, func
    from app.core.config import settings
    from app.models.loyalty import LoyaltyOffer, CustomerOffer
    from app.models.customer import Customer
    from datetime import datetime, UTC, timedelta, date
    import secrets

    engine = create_async_engine(settings.DATABASE_URL)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as session:
        offers_result = await session.execute(
            select(LoyaltyOffer).where(LoyaltyOffer.trigger == 'winback', LoyaltyOffer.is_active == True)
        )
        today = date.today()
        for offer in offers_result.scalars():
            days_inactive = offer.trigger_days_inactive or 30
            cutoff = datetime.now(UTC) - timedelta(days=days_inactive)

            customers_result = await session.execute(
                select(Customer).where(
                    Customer.tenant_id == offer.tenant_id,
                    Customer.last_order_at <= cutoff,
                )
            )
            for customer in customers_result.scalars():
                # Idempotent: check if already issued today
                existing = await session.execute(
                    select(CustomerOffer).where(
                        CustomerOffer.customer_id == customer.id,
                        CustomerOffer.offer_id == offer.id,
                        func.date(CustomerOffer.issued_at) == today,
                    )
                )
                if existing.scalar_one_or_none():
                    continue

                # Check max uses
                total_existing = await session.execute(
                    select(func.count(CustomerOffer.id)).where(
                        CustomerOffer.customer_id == customer.id,
                        CustomerOffer.offer_id == offer.id,
                    )
                )
                if total_existing.scalar_one() >= offer.max_uses_per_customer:
                    continue

                code = f'WIN{secrets.token_hex(4).upper()}'
                co = CustomerOffer(
                    tenant_id=offer.tenant_id,
                    customer_id=customer.id,
                    offer_id=offer.id,
                    code=code,
                    expires_at=datetime.now(UTC) + timedelta(days=offer.valid_days_after_issue),
                )
                session.add(co)
        await session.commit()
    await engine.dispose()
    logger.info('Winback check completed')


async def _send_birthday_offers():
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    from sqlalchemy import select, func
    from app.core.config import settings
    from app.models.loyalty import LoyaltyOffer, CustomerOffer
    from app.models.customer import Customer
    from datetime import datetime, UTC, timedelta, date
    import secrets

    engine = create_async_engine(settings.DATABASE_URL)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    today_str = datetime.now(UTC).strftime('%m-%d')
    today = date.today()

    async with session_factory() as session:
        offers_result = await session.execute(
            select(LoyaltyOffer).where(LoyaltyOffer.trigger == 'birthday', LoyaltyOffer.is_active == True)
        )
        for offer in offers_result.scalars():
            customers_result = await session.execute(
                select(Customer).where(
                    Customer.tenant_id == offer.tenant_id,
                    Customer.birth_date.like(f'%-{today_str}'),
                )
            )
            for customer in customers_result.scalars():
                # Idempotent: check if already issued today
                existing = await session.execute(
                    select(CustomerOffer).where(
                        CustomerOffer.customer_id == customer.id,
                        CustomerOffer.offer_id == offer.id,
                        func.date(CustomerOffer.issued_at) == today,
                    )
                )
                if existing.scalar_one_or_none():
                    continue

                code = f'BDAY{secrets.token_hex(3).upper()}'
                co = CustomerOffer(
                    tenant_id=offer.tenant_id,
                    customer_id=customer.id,
                    offer_id=offer.id,
                    code=code,
                    expires_at=datetime.now(UTC) + timedelta(days=offer.valid_days_after_issue),
                )
                session.add(co)
        await session.commit()
    await engine.dispose()
    logger.info('Birthday offers check completed')
