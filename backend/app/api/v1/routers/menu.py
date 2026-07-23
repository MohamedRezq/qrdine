from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentStaff, DB
from app.models.menu import Category, Item, ModifierGroup, ModifierOption
from app.schemas.menu import CategoryCreate, CategoryRead, ItemCreate, ItemRead, ItemUpdate

router = APIRouter(prefix='/menu', tags=['menu'])


@router.get('/categories', response_model=list[CategoryRead])
async def list_categories(staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Category)
        .where(Category.tenant_id == staff.tenant_id)
        .options(selectinload(Category.items).selectinload(Item.modifier_groups).selectinload(ModifierGroup.options))
        .order_by(Category.sort_order)
    )
    return result.scalars().all()


@router.post('/categories', response_model=CategoryRead, status_code=201)
async def create_category(body: CategoryCreate, staff: CurrentStaff, db: DB):
    category = Category(tenant_id=staff.tenant_id, **body.model_dump())
    db.add(category)
    await db.flush()
    return category


@router.patch('/categories/{category_id}', response_model=CategoryRead)
async def update_category(category_id: UUID, body: dict, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Category).where(Category.id == category_id, Category.tenant_id == staff.tenant_id)
    )
    cat = result.scalar_one_or_none()
    if not cat:
        raise HTTPException(status_code=404, detail='Category not found')
    for field, value in body.items():
        if hasattr(cat, field):
            setattr(cat, field, value)
    await db.flush()
    return cat


@router.delete('/categories/{category_id}', status_code=204)
async def delete_category(category_id: UUID, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Category).where(Category.id == category_id, Category.tenant_id == staff.tenant_id)
    )
    cat = result.scalar_one_or_none()
    if not cat:
        raise HTTPException(status_code=404, detail='Category not found')
    await db.delete(cat)


@router.get('/items', response_model=list[ItemRead])
async def list_items(staff: CurrentStaff, db: DB, category_id: UUID | None = None):
    q = (
        select(Item)
        .where(Item.tenant_id == staff.tenant_id)
        .options(selectinload(Item.modifier_groups).selectinload(ModifierGroup.options))
    )
    if category_id:
        q = q.where(Item.category_id == category_id)
    result = await db.execute(q.order_by(Item.sort_order))
    return result.scalars().all()


@router.post('/items', response_model=ItemRead, status_code=201)
async def create_item(body: ItemCreate, staff: CurrentStaff, db: DB):
    item = Item(tenant_id=staff.tenant_id, **body.model_dump())
    db.add(item)
    await db.flush()
    return item


@router.patch('/items/{item_id}', response_model=ItemRead)
async def update_item(item_id: UUID, body: ItemUpdate, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Item)
        .where(Item.id == item_id, Item.tenant_id == staff.tenant_id)
        .options(selectinload(Item.modifier_groups).selectinload(ModifierGroup.options))
    )
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail='Item not found')
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(item, field, value)
    await db.flush()
    return item


@router.delete('/items/{item_id}', status_code=204)
async def delete_item(item_id: UUID, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Item).where(Item.id == item_id, Item.tenant_id == staff.tenant_id)
    )
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail='Item not found')
    await db.delete(item)
