"""External webhook handlers: Foodics POS integration."""
import hashlib
import hmac
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.models.customer import Customer
from app.models.order import Order, OrderItem
from app.models.tenant import Tenant
from app.services.loyalty import earn_points, get_or_create_program

logger = logging.getLogger(__name__)

router = APIRouter(prefix='/webhooks', tags=['webhooks'])


@router.post('/foodics')
async def foodics_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Handle Foodics POS order events — sync orders and award loyalty points."""
    body = await request.body()

    # Verify signature
    if settings.FOODICS_WEBHOOK_SECRET:
        signature = request.headers.get('x-foodics-signature', '')
        expected = hmac.new(
            settings.FOODICS_WEBHOOK_SECRET.encode(),
            body,
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise HTTPException(status_code=403, detail='Invalid signature')

    data = await request.json()
    event_type = data.get('event')

    if event_type == 'order.completed':
        await _handle_foodics_order(db, data.get('data', {}))

    return {'status': 'ok'}


async def _handle_foodics_order(db: AsyncSession, order_data: dict):
    """Process a completed Foodics order: create order record + award points."""
    # Find tenant by Foodics business ID or configured mapping
    business_id = order_data.get('business_id')
    if not business_id:
        return

    # Look up tenant with Foodics as POS provider
    result = await db.execute(
        select(Tenant).where(Tenant.pos_provider == 'foodics')
    )
    tenant = result.scalar_one_or_none()
    if not tenant:
        logger.warning('No tenant found for Foodics business %s', business_id)
        return

    # Extract customer phone from Foodics data
    customer_phone = order_data.get('customer', {}).get('phone')
    if not customer_phone:
        return  # Can't match without phone

    # Find or skip customer
    result = await db.execute(
        select(Customer).where(
            Customer.tenant_id == tenant.id,
            Customer.phone == customer_phone,
        )
    )
    customer = result.scalar_one_or_none()
    if not customer:
        return  # Not enrolled in loyalty

    # Check if this Foodics order was already synced
    foodics_ref = str(order_data.get('reference', order_data.get('id', '')))
    existing = await db.execute(
        select(Order).where(
            Order.tenant_id == tenant.id,
            Order.customer_notes == f'foodics:{foodics_ref}',
        )
    )
    if existing.scalar_one_or_none():
        return  # Already processed (idempotent)

    total = float(order_data.get('total_price', 0))
    from sqlalchemy import func
    result = await db.execute(
        select(func.coalesce(func.max(Order.order_number), 0)).where(Order.tenant_id == tenant.id)
    )
    next_num = result.scalar_one() + 1

    order = Order(
        tenant_id=tenant.id,
        branch_id=tenant.branches[0].id if hasattr(tenant, 'branches') and tenant.branches else None,
        customer_id=customer.id,
        order_number=next_num,
        channel='pos_offline',
        status='completed',
        subtotal=total,
        discount_amount=0,
        tax_amount=0,
        total=total,
        payment_status='paid',
        points_earned=0,
        points_redeemed=0,
        loyalty_discount=0,
        customer_name=customer.name,
        customer_phone=customer_phone,
        customer_notes=f'foodics:{foodics_ref}',
    )
    db.add(order)
    await db.flush()

    # Award loyalty points
    program = await get_or_create_program(db, tenant.id)
    await earn_points(db, order, customer, program)

    # Update customer stats
    customer.total_orders += 1
    customer.total_spend += total
    from datetime import datetime, UTC
    customer.last_order_at = datetime.now(UTC)

    await db.flush()
    logger.info('Foodics order %s synced for customer %s, earned %d points', foodics_ref, customer_phone, order.points_earned)
