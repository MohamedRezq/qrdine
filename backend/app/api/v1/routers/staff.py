"""Staff management endpoints (owner-only)."""
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy import select

from app.core.deps import CurrentStaff, DB
from app.core.security import hash_password
from app.models.staff import Staff

router = APIRouter(prefix='/staff', tags=['staff'])


class StaffRead(BaseModel):
    model_config = {'from_attributes': True}
    id: UUID
    tenant_id: UUID
    branch_id: UUID | None
    name: str
    email: str
    role: str
    is_active: bool


class StaffCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str = 'cashier'
    branch_id: UUID | None = None


class StaffUpdate(BaseModel):
    name: str | None = None
    role: str | None = None
    branch_id: UUID | None = None
    is_active: bool | None = None


@router.get('', response_model=list[StaffRead])
async def list_staff(staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Staff).where(Staff.tenant_id == staff.tenant_id).order_by(Staff.created_at)
    )
    return result.scalars().all()


@router.post('', response_model=StaffRead, status_code=201)
async def create_staff(body: StaffCreate, staff: CurrentStaff, db: DB):
    if staff.role not in ('owner', 'manager'):
        raise HTTPException(status_code=403, detail='Only owners and managers can add staff')

    # Check email uniqueness within tenant
    existing = await db.execute(
        select(Staff).where(Staff.tenant_id == staff.tenant_id, Staff.email == body.email)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail='Email already in use')

    new_staff = Staff(
        tenant_id=staff.tenant_id,
        name=body.name,
        email=body.email,
        hashed_password=hash_password(body.password),
        role=body.role,
        branch_id=body.branch_id,
    )
    db.add(new_staff)
    await db.flush()
    return new_staff


@router.patch('/{staff_id}', response_model=StaffRead)
async def update_staff(staff_id: UUID, body: StaffUpdate, staff: CurrentStaff, db: DB):
    if staff.role not in ('owner', 'manager'):
        raise HTTPException(status_code=403, detail='Only owners and managers can edit staff')

    result = await db.execute(
        select(Staff).where(Staff.id == staff_id, Staff.tenant_id == staff.tenant_id)
    )
    target = result.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail='Staff not found')

    for field, value in body.model_dump(exclude_none=True).items():
        setattr(target, field, value)
    await db.flush()
    return target


@router.delete('/{staff_id}', status_code=204)
async def deactivate_staff(staff_id: UUID, staff: CurrentStaff, db: DB):
    if staff.role != 'owner':
        raise HTTPException(status_code=403, detail='Only owners can deactivate staff')
    if str(staff_id) == str(staff.id):
        raise HTTPException(status_code=400, detail='Cannot deactivate yourself')

    result = await db.execute(
        select(Staff).where(Staff.id == staff_id, Staff.tenant_id == staff.tenant_id)
    )
    target = result.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail='Staff not found')
    target.is_active = False
    await db.flush()
