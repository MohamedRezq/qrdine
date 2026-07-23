"""Public endpoints - no auth required (used by customer PWA)."""
import secrets
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.customer import Customer
from app.models.loyalty import CustomerOffer, LoyaltyOffer
from app.models.menu import Category, Item, ModifierGroup
from app.models.order import Order, OrderItem
from app.models.tenant import Branch, Tenant
from app.schemas.menu import CategoryRead
from app.schemas.order import OrderCreate, OrderRead
from app.schemas.tenant import BranchRead, TenantRead
from app.services.loyalty import (
    apply_offer,
    calculate_vat,
    earn_points,
    get_or_create_program,
    issue_welcome_offer,
    redeem_points,
    validate_offer_code,
    validate_redemption,
)

router = APIRouter(prefix='/public', tags=['public'])


@router.get('/tenant/{slug}', response_model=TenantRead)
async def get_tenant_by_slug(slug: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Tenant).where(Tenant.slug == slug, Tenant.status.in_(['active', 'trial'])))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail='Restaurant not found')
    return tenant


@router.get('/tenant/{slug}/branches', response_model=list[BranchRead])
async def get_tenant_branches(slug: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Tenant).where(Tenant.slug == slug))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail='Restaurant not found')
    result = await db.execute(
        select(Branch).where(Branch.tenant_id == tenant.id, Branch.status == 'active')
    )
    return result.scalars().all()


@router.get('/tenant/{slug}/menu', response_model=list[CategoryRead])
async def get_tenant_menu(slug: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Tenant).where(Tenant.slug == slug))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail='Restaurant not found')

    result = await db.execute(
        select(Category)
        .where(Category.tenant_id == tenant.id, Category.is_visible == True)
        .options(selectinload(Category.items).selectinload(Item.modifier_groups).selectinload(ModifierGroup.options))
        .order_by(Category.sort_order)
    )
    return result.scalars().all()


@router.post('/tenant/{slug}/orders', response_model=OrderRead, status_code=201)
async def place_order(slug: str, body: OrderCreate, db: AsyncSession = Depends(get_db)):
    # 1. Resolve tenant
    result = await db.execute(select(Tenant).where(Tenant.slug == slug))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail='Restaurant not found')

    # 2. Calculate subtotal
    subtotal = sum(
        (i.unit_price + sum(m.price_delta for m in i.modifiers)) * i.quantity
        for i in body.items
    )

    # 3. Resolve or create customer
    customer = None
    if body.customer_phone:
        result = await db.execute(
            select(Customer).where(
                Customer.tenant_id == tenant.id,
                Customer.phone == body.customer_phone,
            )
        )
        customer = result.scalar_one_or_none()
        if not customer:
            customer = Customer(
                tenant_id=tenant.id,
                phone=body.customer_phone,
                name=body.customer_name,
                referral_code=f'QR{secrets.token_hex(4).upper()}',
            )
            db.add(customer)
            await db.flush()
            # Issue welcome offer
            await issue_welcome_offer(db, tenant.id, customer)

    # 4. Validate and calculate offer discount
    discount_amount = 0.0
    customer_offer = None
    offer = None
    if body.offer_code:
        customer_offer, err = await validate_offer_code(db, tenant.id, body.offer_code)
        if not customer_offer:
            raise HTTPException(status_code=400, detail=err)
        offer_result = await db.execute(
            select(LoyaltyOffer).where(LoyaltyOffer.id == customer_offer.offer_id)
        )
        offer = offer_result.scalar_one()

    # 5. Validate and calculate points redemption
    loyalty_discount = 0.0
    points_to_redeem = body.loyalty_points_to_redeem
    if points_to_redeem > 0 and customer:
        valid, loyalty_discount, err = await validate_redemption(
            db, tenant.id, customer, points_to_redeem, subtotal
        )
        if not valid:
            raise HTTPException(status_code=400, detail=err)

    # 6. Get next order number
    result = await db.execute(
        select(func.coalesce(func.max(Order.order_number), 0)).where(Order.tenant_id == tenant.id)
    )
    next_num = result.scalar_one() + 1

    # 7. Create order
    order = Order(
        tenant_id=tenant.id,
        branch_id=body.branch_id,
        customer_id=customer.id if customer else None,
        order_number=next_num,
        channel=body.channel,
        table_number=body.table_number,
        status='pending',
        subtotal=subtotal,
        discount_amount=0.0,
        tax_amount=0.0,
        total=subtotal,
        payment_method=body.payment_method,
        payment_status='pending',
        points_earned=0,
        points_redeemed=0,
        loyalty_discount=0.0,
        customer_name=body.customer_name,
        customer_phone=body.customer_phone,
        customer_notes=body.customer_notes,
        items=[],
    )
    db.add(order)
    await db.flush()

    # 8. Create order items
    for item_data in body.items:
        total_price = (item_data.unit_price + sum(m.price_delta for m in item_data.modifiers)) * item_data.quantity
        order_item = OrderItem(
            order_id=order.id,
            item_id=UUID(item_data.item_id) if item_data.item_id else None,
            item_name=item_data.item_name,
            unit_price=item_data.unit_price,
            quantity=item_data.quantity,
            total_price=total_price,
            modifiers=[m.model_dump() for m in item_data.modifiers],
            notes=item_data.notes,
        )
        db.add(order_item)

    # 9. Apply offer discount
    if customer_offer and offer:
        await apply_offer(db, order, customer_offer, offer, subtotal)

    # 10. Apply points redemption
    if points_to_redeem > 0 and customer and loyalty_discount > 0:
        await redeem_points(db, order, customer, points_to_redeem, loyalty_discount)

    # 11. Calculate VAT and total
    order.tax_amount = calculate_vat(subtotal, order.discount_amount)
    order.total = round(subtotal - order.discount_amount + order.tax_amount, 2)

    # 12. Set estimated prep time from branch
    branch_result = await db.execute(select(Branch).where(Branch.id == body.branch_id))
    branch = branch_result.scalar_one_or_none()
    if branch:
        order.estimated_prep_minutes = branch.estimated_prep_time

    # 13. Update customer stats
    if customer:
        customer.total_orders += 1
        customer.total_spend += order.total
        if not customer.first_order_at:
            customer.first_order_at = order.created_at
        customer.last_order_at = order.created_at

    await db.flush()
    await db.refresh(order, ['items'])
    return order


@router.get('/orders/{order_id}', response_model=OrderRead)
async def track_order(order_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Order).where(Order.id == UUID(order_id)).options(selectinload(Order.items))
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail='Order not found')
    return order


@router.post('/validate-offer')
async def validate_offer(
    tenant_slug: str,
    code: str,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Tenant).where(Tenant.slug == tenant_slug))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail='Restaurant not found')

    customer_offer, err = await validate_offer_code(db, tenant.id, code)
    if not customer_offer:
        raise HTTPException(status_code=400, detail=err)

    offer_result = await db.execute(
        select(LoyaltyOffer).where(LoyaltyOffer.id == customer_offer.offer_id)
    )
    offer = offer_result.scalar_one()

    return {
        'valid': True,
        'offer_name': offer.name,
        'discount_percent': offer.discount_percent,
        'discount_amount': offer.discount_amount,
        'bonus_points': offer.bonus_points,
        'expires_at': str(customer_offer.expires_at),
    }
