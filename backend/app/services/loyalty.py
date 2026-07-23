"""Loyalty business logic: earn points, redeem, tier upgrades, offer validation."""
import math
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer import Customer
from app.models.loyalty import CustomerOffer, LoyaltyOffer, LoyaltyProgram, LoyaltyTransaction
from app.models.order import Order

VAT_RATE = 0.14  # Egypt 14% VAT


def calculate_vat(subtotal: float, discount: float) -> float:
    taxable = max(subtotal - discount, 0)
    return round(taxable * VAT_RATE, 2)


async def get_or_create_program(db: AsyncSession, tenant_id) -> LoyaltyProgram:
    result = await db.execute(
        select(LoyaltyProgram).where(LoyaltyProgram.tenant_id == tenant_id)
    )
    program = result.scalar_one_or_none()
    if not program:
        program = LoyaltyProgram(tenant_id=tenant_id)
        db.add(program)
        await db.flush()
    return program


def _tier_multiplier(program: LoyaltyProgram, tier: str) -> float:
    return {
        'bronze': program.bronze_multiplier,
        'silver': program.silver_multiplier,
        'gold': program.gold_multiplier,
        'platinum': program.platinum_multiplier,
    }.get(tier, 1.0)


def _calculate_tier(program: LoyaltyProgram, total_points_earned: int) -> str:
    if total_points_earned >= program.platinum_threshold:
        return 'platinum'
    if total_points_earned >= program.gold_threshold:
        return 'gold'
    if total_points_earned >= program.silver_threshold:
        return 'silver'
    return 'bronze'


async def earn_points(
    db: AsyncSession,
    order: Order,
    customer: Customer,
    program: LoyaltyProgram,
) -> int:
    """Award loyalty points for a completed order. Returns points earned."""
    if not program.is_active:
        return 0
    if order.subtotal < program.min_order_to_earn:
        return 0

    base_points = order.subtotal * program.points_per_egp
    tier_mult = _tier_multiplier(program, customer.tier)
    points = math.floor(base_points * tier_mult)

    if points <= 0:
        return 0

    expires_at = datetime.now(UTC) + timedelta(days=program.points_expire_after_days)

    customer.points_balance += points
    customer.total_points_earned += points

    txn = LoyaltyTransaction(
        tenant_id=order.tenant_id,
        customer_id=customer.id,
        order_id=order.id,
        type='earn',
        points=points,
        balance_after=customer.points_balance,
        description=f'Earned from order #{order.order_number}',
        expires_at=expires_at,
    )
    db.add(txn)

    # Check tier upgrade
    new_tier = _calculate_tier(program, customer.total_points_earned)
    if new_tier != customer.tier:
        old_tier = customer.tier
        customer.tier = new_tier
        # Issue tier upgrade offer if one exists
        await _issue_trigger_offer(db, order.tenant_id, customer, 'tier_upgrade')

    order.points_earned = points
    await db.flush()
    return points


async def validate_redemption(
    db: AsyncSession,
    tenant_id,
    customer: Customer,
    points_to_redeem: int,
    subtotal: float,
) -> tuple[bool, float, str]:
    """Validate and calculate redemption discount. Returns (valid, discount_amount, error_msg)."""
    if points_to_redeem <= 0:
        return True, 0.0, ''

    program = await get_or_create_program(db, tenant_id)
    if not program.is_active:
        return False, 0.0, 'Loyalty program is not active'
    if customer.points_balance < points_to_redeem:
        return False, 0.0, f'Insufficient points. Balance: {customer.points_balance}'
    if points_to_redeem < program.min_points_to_redeem:
        return False, 0.0, f'Minimum {program.min_points_to_redeem} points required'

    discount = points_to_redeem / program.points_per_egp_redeem
    max_discount = subtotal * (program.max_redeem_percent / 100)
    discount = min(discount, max_discount)
    discount = round(discount, 2)

    return True, discount, ''


async def redeem_points(
    db: AsyncSession,
    order: Order,
    customer: Customer,
    points_to_redeem: int,
    discount: float,
) -> None:
    """Deduct points from customer and record the redemption."""
    customer.points_balance -= points_to_redeem

    txn = LoyaltyTransaction(
        tenant_id=order.tenant_id,
        customer_id=customer.id,
        order_id=order.id,
        type='redeem',
        points=-points_to_redeem,
        balance_after=customer.points_balance,
        description=f'Redeemed on order #{order.order_number}',
    )
    db.add(txn)

    order.points_redeemed = points_to_redeem
    order.loyalty_discount = discount
    order.discount_amount += discount
    await db.flush()


async def validate_offer_code(
    db: AsyncSession,
    tenant_id,
    code: str,
) -> tuple[CustomerOffer | None, str]:
    """Validate an offer code. Returns (offer_instance, error_msg)."""
    result = await db.execute(
        select(CustomerOffer).where(
            CustomerOffer.code == code,
            CustomerOffer.tenant_id == tenant_id,
        )
    )
    co = result.scalar_one_or_none()
    if not co:
        return None, 'Invalid offer code'
    if co.used_at is not None:
        return None, 'Offer code already used'
    if co.expires_at < datetime.now(UTC):
        return None, 'Offer code expired'

    # Load the parent offer
    offer_result = await db.execute(
        select(LoyaltyOffer).where(LoyaltyOffer.id == co.offer_id)
    )
    offer = offer_result.scalar_one_or_none()
    if not offer or not offer.is_active:
        return None, 'Offer is no longer active'

    return co, ''


def calculate_offer_discount(offer: LoyaltyOffer, subtotal: float) -> float:
    """Calculate discount from an offer."""
    if offer.discount_percent:
        return round(subtotal * (offer.discount_percent / 100), 2)
    if offer.discount_amount:
        return min(round(offer.discount_amount, 2), subtotal)
    return 0.0


async def apply_offer(
    db: AsyncSession,
    order: Order,
    customer_offer: CustomerOffer,
    offer: LoyaltyOffer,
    subtotal: float,
) -> float:
    """Apply an offer discount and mark it used. Returns discount amount."""
    discount = calculate_offer_discount(offer, subtotal)
    customer_offer.used_at = datetime.now(UTC)
    order.discount_amount += discount

    # Award bonus points if offer includes them
    if offer.bonus_points and offer.bonus_points > 0:
        result = await db.execute(
            select(Customer).where(Customer.id == customer_offer.customer_id)
        )
        customer = result.scalar_one_or_none()
        if customer:
            customer.points_balance += offer.bonus_points
            customer.total_points_earned += offer.bonus_points
            txn = LoyaltyTransaction(
                tenant_id=order.tenant_id,
                customer_id=customer.id,
                order_id=order.id,
                type='bonus',
                points=offer.bonus_points,
                balance_after=customer.points_balance,
                description=f'Bonus from offer: {offer.name}',
            )
            db.add(txn)

    await db.flush()
    return discount


async def _issue_trigger_offer(
    db: AsyncSession,
    tenant_id,
    customer: Customer,
    trigger: str,
) -> None:
    """Issue a customer offer for a given trigger type (welcome, tier_upgrade, etc.)."""
    result = await db.execute(
        select(LoyaltyOffer).where(
            LoyaltyOffer.tenant_id == tenant_id,
            LoyaltyOffer.trigger == trigger,
            LoyaltyOffer.is_active == True,
        )
    )
    for offer in result.scalars():
        # Check max uses
        existing = await db.execute(
            select(CustomerOffer).where(
                CustomerOffer.customer_id == customer.id,
                CustomerOffer.offer_id == offer.id,
            )
        )
        used_count = len(existing.scalars().all())
        if used_count >= offer.max_uses_per_customer:
            continue

        code = f'{trigger[:3].upper()}{secrets.token_hex(4).upper()}'
        co = CustomerOffer(
            tenant_id=tenant_id,
            customer_id=customer.id,
            offer_id=offer.id,
            code=code,
            expires_at=datetime.now(UTC) + timedelta(days=offer.valid_days_after_issue),
        )
        db.add(co)
    await db.flush()


async def issue_welcome_offer(db: AsyncSession, tenant_id, customer: Customer) -> None:
    """Issue welcome offer for a newly registered customer."""
    await _issue_trigger_offer(db, tenant_id, customer, 'welcome')
