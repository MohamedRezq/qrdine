"""Referral system: when a referred customer completes first order, reward referrer."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer import Customer
from app.models.loyalty import LoyaltyOffer, LoyaltyTransaction
from app.services.loyalty import _issue_trigger_offer


async def process_referral_reward(
    db: AsyncSession,
    tenant_id,
    customer: Customer,
    order_id,
) -> None:
    """Award referral bonus to the referrer when referred customer places first order."""
    if not customer.referred_by:
        return
    if customer.total_orders != 1:
        return  # Only reward on first order

    referrer_result = await db.execute(
        select(Customer).where(Customer.id == customer.referred_by)
    )
    referrer = referrer_result.scalar_one_or_none()
    if not referrer:
        return

    # Check if referral bonus already given
    existing = await db.execute(
        select(LoyaltyTransaction).where(
            LoyaltyTransaction.customer_id == referrer.id,
            LoyaltyTransaction.type == 'referral',
            LoyaltyTransaction.description.like(f'%referred {customer.phone}%'),
        )
    )
    if existing.scalar_one_or_none():
        return  # Already rewarded

    # Find referral_bonus offer
    offer_result = await db.execute(
        select(LoyaltyOffer).where(
            LoyaltyOffer.tenant_id == tenant_id,
            LoyaltyOffer.trigger == 'referral_bonus',
            LoyaltyOffer.is_active == True,
        )
    )
    offer = offer_result.scalar_one_or_none()

    bonus_points = offer.bonus_points if offer else 50  # Default 50 points

    referrer.points_balance += bonus_points
    referrer.total_points_earned += bonus_points

    txn = LoyaltyTransaction(
        tenant_id=tenant_id,
        customer_id=referrer.id,
        type='referral',
        points=bonus_points,
        balance_after=referrer.points_balance,
        description=f'Referral bonus: referred {customer.phone}',
    )
    db.add(txn)

    # Also issue referral offer to referrer if defined
    await _issue_trigger_offer(db, tenant_id, referrer, 'referral_bonus')
    await db.flush()
