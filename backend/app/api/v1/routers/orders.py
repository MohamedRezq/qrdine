from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentStaff, DB
from app.models.customer import Customer
from app.models.order import Order, OrderItem
from app.schemas.common import PaginatedResponse, Pagination
from app.schemas.order import OrderCreate, OrderRead, OrderStatusUpdate
from app.api.v1.routers.ws import broadcast_order_update
from app.services.loyalty import earn_points, get_or_create_program
from app.services.referral import process_referral_reward

router = APIRouter(prefix='/orders', tags=['orders'])

VALID_TRANSITIONS = {
    'pending': ['confirmed', 'cancelled'],
    'confirmed': ['preparing', 'cancelled'],
    'preparing': ['ready', 'cancelled'],
    'ready': ['served'],
    'served': ['completed'],
}


@router.get('', response_model=PaginatedResponse[OrderRead])
async def list_orders(
    staff: CurrentStaff,
    db: DB,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    status: str | None = None,
    branch_id: UUID | None = None,
):
    q = select(Order).where(Order.tenant_id == staff.tenant_id).options(selectinload(Order.items))

    if status:
        q = q.where(Order.status == status)
    if branch_id:
        q = q.where(Order.branch_id == branch_id)

    count_q = select(func.count()).select_from(q.subquery())
    total = (await db.execute(count_q)).scalar_one()

    q = q.order_by(Order.created_at.desc()).offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(q)
    orders = result.scalars().all()

    return PaginatedResponse(
        data=orders,
        pagination=Pagination(
            page=page,
            per_page=per_page,
            total=total,
            total_pages=(total + per_page - 1) // per_page,
            has_next=page * per_page < total,
            has_prev=page > 1,
        ),
    )


@router.get('/{order_id}', response_model=OrderRead)
async def get_order(order_id: UUID, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id, Order.tenant_id == staff.tenant_id)
        .options(selectinload(Order.items))
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail='Order not found')
    return order


@router.patch('/{order_id}/status', response_model=OrderRead)
async def update_order_status(order_id: UUID, body: OrderStatusUpdate, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id, Order.tenant_id == staff.tenant_id)
        .options(selectinload(Order.items))
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail='Order not found')

    # Validate status transition
    allowed = VALID_TRANSITIONS.get(order.status, [])
    if body.status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f'Cannot move from {order.status} to {body.status}. Allowed: {allowed}',
        )

    from datetime import datetime, UTC
    order.status = body.status
    if body.status == 'confirmed':
        order.confirmed_at = datetime.now(UTC)
    elif body.status == 'ready':
        order.ready_at = datetime.now(UTC)
    elif body.status == 'served':
        order.served_at = datetime.now(UTC)

    # Award loyalty points when order is completed
    if body.status == 'completed' and order.customer_id:
        customer_result = await db.execute(
            select(Customer).where(Customer.id == order.customer_id)
        )
        customer = customer_result.scalar_one_or_none()
        if customer:
            program = await get_or_create_program(db, order.tenant_id)
            await earn_points(db, order, customer, program)
            await process_referral_reward(db, order.tenant_id, customer, order.id)

    await db.flush()

    # Broadcast status change via WebSocket
    await broadcast_order_update(
        str(order.tenant_id),
        str(order.id),
        {
            'event': 'order_status_changed',
            'order_id': str(order.id),
            'order_number': order.order_number,
            'status': order.status,
            'points_earned': order.points_earned,
        },
    )

    return order
