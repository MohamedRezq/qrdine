from datetime import date, timedelta

from fastapi import APIRouter, Query
from sqlalchemy import and_, case, func, select

from app.core.deps import CurrentStaff, DB
from app.models.customer import Customer
from app.models.order import Order

router = APIRouter(prefix='/analytics', tags=['analytics'])


@router.get('/overview')
async def get_overview(
    staff: CurrentStaff,
    db: DB,
    period: str = Query('7d', pattern='^(1d|7d|30d|90d)$'),
):
    days = {'1d': 1, '7d': 7, '30d': 30, '90d': 90}[period]
    since = date.today() - timedelta(days=days)
    prev_since = since - timedelta(days=days)
    tid = staff.tenant_id

    base = and_(Order.tenant_id == tid, Order.status == 'completed')

    async def _stats(start_date):
        result = await db.execute(
            select(
                func.count(Order.id).label('total_orders'),
                func.coalesce(func.sum(Order.total), 0).label('gross_revenue'),
                func.coalesce(func.avg(Order.total), 0).label('avg_order_value'),
                func.coalesce(func.sum(Order.points_earned), 0).label('points_issued'),
                func.coalesce(func.sum(Order.points_redeemed), 0).label('points_redeemed'),
            ).where(base, func.date(Order.created_at) >= start_date)
        )
        return result.one()

    current = await _stats(since)
    prev = await _stats(prev_since)

    def _pct_change(cur, prv):
        if not prv or prv == 0:
            return 0
        return round((float(cur) - float(prv)) / float(prv) * 100, 1)

    # Channel breakdown
    channel_result = await db.execute(
        select(
            Order.channel,
            func.count(Order.id).label('count'),
        ).where(base, func.date(Order.created_at) >= since)
        .group_by(Order.channel)
    )
    channels = {row.channel: row.count for row in channel_result.all()}

    # New customers
    new_customers = (await db.execute(
        select(func.count(Customer.id)).where(
            Customer.tenant_id == tid,
            func.date(Customer.created_at) >= since,
        )
    )).scalar_one()

    return {
        'period': period,
        'total_orders': current.total_orders,
        'gross_revenue': round(float(current.gross_revenue), 2),
        'avg_order_value': round(float(current.avg_order_value), 2),
        'points_issued': int(current.points_issued),
        'points_redeemed': int(current.points_redeemed),
        'revenue_change': _pct_change(current.gross_revenue, prev.gross_revenue),
        'orders_change': _pct_change(current.total_orders, prev.total_orders),
        'aov_change': _pct_change(current.avg_order_value, prev.avg_order_value),
        'channels': channels,
        'new_customers': new_customers,
    }


@router.get('/daily')
async def get_daily_analytics(
    staff: CurrentStaff,
    db: DB,
    days: int = Query(30, ge=1, le=90),
):
    since = date.today() - timedelta(days=days)

    result = await db.execute(
        select(
            func.date(Order.created_at).label('date'),
            func.count(Order.id).label('total_orders'),
            func.coalesce(func.sum(Order.total), 0).label('gross_revenue'),
            func.coalesce(func.avg(Order.total), 0).label('avg_order_value'),
            func.coalesce(func.sum(Order.points_earned), 0).label('points_earned'),
            func.coalesce(func.sum(Order.points_redeemed), 0).label('points_redeemed'),
        ).where(
            and_(
                Order.tenant_id == staff.tenant_id,
                Order.status == 'completed',
                func.date(Order.created_at) >= since,
            )
        ).group_by(func.date(Order.created_at)).order_by(func.date(Order.created_at))
    )

    return [
        {
            'date': str(row.date),
            'total_orders': row.total_orders,
            'gross_revenue': round(float(row.gross_revenue), 2),
            'avg_order_value': round(float(row.avg_order_value), 2),
            'points_earned': int(row.points_earned),
            'points_redeemed': int(row.points_redeemed),
        }
        for row in result.all()
    ]


@router.get('/peak-hours')
async def get_peak_hours(
    staff: CurrentStaff,
    db: DB,
    days: int = Query(30, ge=1, le=90),
):
    since = date.today() - timedelta(days=days)

    result = await db.execute(
        select(
            func.extract('hour', Order.created_at).label('hour'),
            func.count(Order.id).label('order_count'),
            func.coalesce(func.avg(Order.total), 0).label('avg_value'),
        ).where(
            and_(
                Order.tenant_id == staff.tenant_id,
                Order.status == 'completed',
                func.date(Order.created_at) >= since,
            )
        ).group_by(func.extract('hour', Order.created_at))
        .order_by(func.extract('hour', Order.created_at))
    )

    return [
        {'hour': int(row.hour), 'order_count': row.order_count, 'avg_value': round(float(row.avg_value), 2)}
        for row in result.all()
    ]


@router.get('/popular-items')
async def get_popular_items(
    staff: CurrentStaff,
    db: DB,
    days: int = Query(30, ge=1, le=90),
    limit: int = Query(10, ge=1, le=50),
):
    from app.models.order import OrderItem
    since = date.today() - timedelta(days=days)

    result = await db.execute(
        select(
            OrderItem.item_name,
            func.sum(OrderItem.quantity).label('total_qty'),
            func.sum(OrderItem.total_price).label('total_revenue'),
            func.count(OrderItem.id).label('order_count'),
        )
        .join(Order, OrderItem.order_id == Order.id)
        .where(
            and_(
                Order.tenant_id == staff.tenant_id,
                Order.status == 'completed',
                func.date(Order.created_at) >= since,
            )
        )
        .group_by(OrderItem.item_name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(limit)
    )

    return [
        {
            'item_name': row.item_name,
            'total_qty': int(row.total_qty),
            'total_revenue': round(float(row.total_revenue), 2),
            'order_count': row.order_count,
        }
        for row in result.all()
    ]
