from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select, func, or_

from app.core.deps import CurrentStaff, DB
from app.models.customer import Customer
from app.models.loyalty import LoyaltyTransaction
from app.schemas.common import PaginatedResponse, Pagination
from app.schemas.customer import CustomerRead, CustomerUpdate
from app.schemas.loyalty import LoyaltyTransactionRead

router = APIRouter(prefix='/customers', tags=['customers'])


@router.get('', response_model=PaginatedResponse[CustomerRead])
async def list_customers(
    staff: CurrentStaff,
    db: DB,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: str | None = None,
    tier: str | None = None,
):
    q = select(Customer).where(Customer.tenant_id == staff.tenant_id)

    if search:
        q = q.where(
            or_(
                Customer.phone.ilike(f'%{search}%'),
                Customer.name.ilike(f'%{search}%'),
                Customer.email.ilike(f'%{search}%'),
            )
        )
    if tier:
        q = q.where(Customer.tier == tier)

    count_q = select(func.count()).select_from(q.subquery())
    total = (await db.execute(count_q)).scalar_one()

    q = q.order_by(Customer.created_at.desc()).offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(q)
    customers = result.scalars().all()

    return PaginatedResponse(
        data=customers,
        pagination=Pagination(
            page=page,
            per_page=per_page,
            total=total,
            total_pages=(total + per_page - 1) // per_page,
            has_next=page * per_page < total,
            has_prev=page > 1,
        ),
    )


@router.get('/{customer_id}', response_model=CustomerRead)
async def get_customer(customer_id: UUID, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Customer).where(Customer.id == customer_id, Customer.tenant_id == staff.tenant_id)
    )
    customer = result.scalar_one_or_none()
    if not customer:
        raise HTTPException(status_code=404, detail='Customer not found')
    return customer


@router.patch('/{customer_id}', response_model=CustomerRead)
async def update_customer(customer_id: UUID, body: CustomerUpdate, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Customer).where(Customer.id == customer_id, Customer.tenant_id == staff.tenant_id)
    )
    customer = result.scalar_one_or_none()
    if not customer:
        raise HTTPException(status_code=404, detail='Customer not found')
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(customer, field, value)
    await db.flush()
    return customer


@router.get('/{customer_id}/transactions', response_model=list[LoyaltyTransactionRead])
async def customer_transactions(customer_id: UUID, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(LoyaltyTransaction)
        .where(
            LoyaltyTransaction.customer_id == customer_id,
            LoyaltyTransaction.tenant_id == staff.tenant_id,
        )
        .order_by(LoyaltyTransaction.created_at.desc())
        .limit(50)
    )
    return result.scalars().all()
