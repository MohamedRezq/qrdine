from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import and_, func, select

from app.core.deps import CurrentStaff, DB
from app.models.customer import Customer
from app.models.loyalty import CustomerOffer, LoyaltyOffer, LoyaltyProgram, LoyaltyTransaction
from app.models.order import Order
from app.schemas.loyalty import (
    CustomerOfferRead,
    LoyaltyOfferCreate,
    LoyaltyOfferRead,
    LoyaltyProgramRead,
    LoyaltyProgramUpdate,
)

router = APIRouter(prefix='/loyalty', tags=['loyalty'])


@router.get('/program', response_model=LoyaltyProgramRead)
async def get_loyalty_program(staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(LoyaltyProgram).where(LoyaltyProgram.tenant_id == staff.tenant_id)
    )
    program = result.scalar_one_or_none()
    if not program:
        program = LoyaltyProgram(tenant_id=staff.tenant_id)
        db.add(program)
        await db.flush()
    return program


@router.put('/program', response_model=LoyaltyProgramRead)
async def update_loyalty_program(body: LoyaltyProgramUpdate, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(LoyaltyProgram).where(LoyaltyProgram.tenant_id == staff.tenant_id)
    )
    program = result.scalar_one_or_none()
    if not program:
        program = LoyaltyProgram(tenant_id=staff.tenant_id)
        db.add(program)

    for field, value in body.model_dump(exclude_none=True).items():
        setattr(program, field, value)
    await db.flush()
    return program


@router.get('/offers', response_model=list[LoyaltyOfferRead])
async def list_offers(staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(LoyaltyOffer).where(LoyaltyOffer.tenant_id == staff.tenant_id)
    )
    return result.scalars().all()


@router.post('/offers', response_model=LoyaltyOfferRead, status_code=201)
async def create_offer(body: LoyaltyOfferCreate, staff: CurrentStaff, db: DB):
    offer = LoyaltyOffer(tenant_id=staff.tenant_id, **body.model_dump())
    db.add(offer)
    await db.flush()
    return offer


@router.patch('/offers/{offer_id}', response_model=LoyaltyOfferRead)
async def update_offer(offer_id: UUID, body: dict, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(LoyaltyOffer).where(
            LoyaltyOffer.id == offer_id,
            LoyaltyOffer.tenant_id == staff.tenant_id,
        )
    )
    offer = result.scalar_one_or_none()
    if not offer:
        raise HTTPException(status_code=404, detail='Offer not found')
    allowed = {'name', 'description', 'is_active', 'discount_percent', 'discount_amount',
               'bonus_points', 'valid_days_after_issue', 'max_uses_per_customer', 'trigger_days_inactive'}
    for field, value in body.items():
        if field in allowed:
            setattr(offer, field, value)
    await db.flush()
    return offer


@router.delete('/offers/{offer_id}', status_code=204)
async def delete_offer(offer_id: UUID, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(LoyaltyOffer).where(
            LoyaltyOffer.id == offer_id,
            LoyaltyOffer.tenant_id == staff.tenant_id,
        )
    )
    offer = result.scalar_one_or_none()
    if not offer:
        raise HTTPException(status_code=404, detail='Offer not found')
    await db.delete(offer)


@router.get('/roi')
async def get_loyalty_roi(staff: CurrentStaff, db: DB, period: str = Query('30d', pattern='^(7d|30d|90d)$')):
    days = {'7d': 7, '30d': 30, '90d': 90}[period]
    since = date.today() - timedelta(days=days)
    tid = staff.tenant_id

    # Total completed orders in period
    base_filter = and_(
        Order.tenant_id == tid,
        Order.status == 'completed',
        func.date(Order.created_at) >= since,
    )

    # Loyalty orders = orders with a linked customer
    total_result = await db.execute(
        select(
            func.count(Order.id).label('total'),
            func.coalesce(func.sum(Order.total), 0).label('total_revenue'),
            func.coalesce(func.avg(Order.total), 0).label('avg_total'),
        ).where(base_filter)
    )
    totals = total_result.one()

    loyalty_result = await db.execute(
        select(
            func.count(Order.id).label('total'),
            func.coalesce(func.sum(Order.total), 0).label('revenue'),
            func.coalesce(func.avg(Order.total), 0).label('aov'),
        ).where(base_filter, Order.customer_id.isnot(None))
    )
    loyalty = loyalty_result.one()

    non_loyalty_result = await db.execute(
        select(
            func.coalesce(func.sum(Order.total), 0).label('revenue'),
            func.coalesce(func.avg(Order.total), 0).label('aov'),
        ).where(base_filter, Order.customer_id.is_(None))
    )
    non_loyalty = non_loyalty_result.one()

    # Points stats
    points_result = await db.execute(
        select(
            func.coalesce(func.sum(Order.points_earned), 0).label('issued'),
            func.coalesce(func.sum(Order.points_redeemed), 0).label('redeemed'),
            func.coalesce(func.sum(Order.loyalty_discount), 0).label('discount'),
        ).where(base_filter)
    )
    points = points_result.one()

    # New enrollments
    enroll_result = await db.execute(
        select(func.count(Customer.id)).where(
            Customer.tenant_id == tid,
            func.date(Customer.created_at) >= since,
        )
    )
    new_enrollments = enroll_result.scalar_one()

    total_orders = totals.total or 0
    loyalty_orders = loyalty.total or 0
    loyalty_aov = float(loyalty.aov or 0)
    non_loyalty_aov = float(non_loyalty.aov or 0)
    aov_lift = ((loyalty_aov - non_loyalty_aov) / non_loyalty_aov * 100) if non_loyalty_aov > 0 else 0
    points_issued = int(points.issued)
    points_redeemed = int(points.redeemed)
    redemption_rate = (points_redeemed / points_issued * 100) if points_issued > 0 else 0
    discount_given = float(points.discount)
    incremental = float(loyalty.revenue) - float(non_loyalty.revenue)

    return {
        'period': period,
        'total_loyalty_orders': loyalty_orders,
        'loyalty_order_percent': round(loyalty_orders / total_orders * 100, 1) if total_orders else 0,
        'revenue_from_loyalty_customers': round(float(loyalty.revenue), 2),
        'revenue_from_non_loyalty': round(float(non_loyalty.revenue), 2),
        'loyalty_aov': round(loyalty_aov, 2),
        'non_loyalty_aov': round(non_loyalty_aov, 2),
        'aov_lift_percent': round(aov_lift, 1),
        'points_issued': points_issued,
        'points_redeemed': points_redeemed,
        'redemption_rate': round(redemption_rate, 1),
        'discount_given': round(discount_given, 2),
        'incremental_revenue': round(incremental, 2),
        'loyalty_roi': round((incremental - discount_given) / discount_given * 100, 1) if discount_given > 0 else 0,
        'new_enrollments': new_enrollments,
    }
