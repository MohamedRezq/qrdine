from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.core.deps import CurrentStaff, DB
from app.models.tenant import Tenant, Branch
from app.schemas.tenant import BranchCreate, BranchRead, TenantRead

router = APIRouter(prefix='/settings', tags=['settings'])


@router.get('/tenant', response_model=TenantRead)
async def get_tenant(staff: CurrentStaff, db: DB):
    result = await db.execute(select(Tenant).where(Tenant.id == staff.tenant_id))
    return result.scalar_one_or_none()


@router.patch('/tenant', response_model=TenantRead)
async def update_tenant(body: dict, staff: CurrentStaff, db: DB):
    if staff.role != 'owner':
        raise HTTPException(status_code=403, detail='Owner access required')
    result = await db.execute(select(Tenant).where(Tenant.id == staff.tenant_id))
    tenant = result.scalar_one_or_none()
    allowed_fields = {'name', 'name_ar', 'phone', 'logo_url', 'cover_url', 'primary_color', 'timezone'}
    for field, value in body.items():
        if field in allowed_fields:
            setattr(tenant, field, value)
    await db.flush()
    return tenant


@router.get('/branches', response_model=list[BranchRead])
async def list_branches(staff: CurrentStaff, db: DB):
    result = await db.execute(select(Branch).where(Branch.tenant_id == staff.tenant_id))
    return result.scalars().all()


@router.post('/branches', response_model=BranchRead, status_code=201)
async def create_branch(body: BranchCreate, staff: CurrentStaff, db: DB):
    if staff.role != 'owner':
        raise HTTPException(status_code=403, detail='Owner access required')
    branch = Branch(tenant_id=staff.tenant_id, **body.model_dump())
    db.add(branch)
    await db.flush()
    return branch
