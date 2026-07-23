"""Payment endpoints: initiate payment + Paymob webhook callback."""
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.order import Order
from app.services.payment import create_payment_intention, verify_paymob_callback

logger = logging.getLogger(__name__)

router = APIRouter(prefix='/payments', tags=['payments'])


@router.post('/initiate/{order_id}')
async def initiate_payment(order_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail='Order not found')
    if order.payment_status == 'paid':
        raise HTTPException(status_code=400, detail='Order already paid')

    payment = await create_payment_intention(
        order_id=str(order.id),
        amount_egp=order.total,
        customer_name=order.customer_name,
        customer_phone=order.customer_phone,
        payment_method=order.payment_method or 'card',
    )

    if not payment['payment_url']:
        return {'message': 'Payment gateway not configured', 'payment_url': None}

    return payment


@router.post('/webhook/paymob')
async def paymob_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Paymob sends transaction result here after payment attempt."""
    data = await request.json()

    if not verify_paymob_callback(data):
        logger.warning('Invalid Paymob HMAC signature')
        raise HTTPException(status_code=403, detail='Invalid signature')

    obj = data.get('obj', data)
    success = obj.get('success', False)
    merchant_order_id = obj.get('order', {}).get('merchant_order_id')

    if not merchant_order_id:
        logger.warning('No merchant_order_id in Paymob callback')
        return {'status': 'ignored'}

    try:
        order_uuid = UUID(merchant_order_id)
    except ValueError:
        return {'status': 'ignored'}

    result = await db.execute(select(Order).where(Order.id == order_uuid))
    order = result.scalar_one_or_none()
    if not order:
        logger.warning('Order %s not found for Paymob callback', merchant_order_id)
        return {'status': 'ignored'}

    if success:
        order.payment_status = 'paid'
        logger.info('Payment successful for order %s', order.order_number)
    else:
        order.payment_status = 'failed'
        logger.warning('Payment failed for order %s: %s', order.order_number, obj.get('data', {}).get('message'))

    await db.flush()
    return {'status': 'processed'}
