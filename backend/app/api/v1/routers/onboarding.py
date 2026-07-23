"""Tenant self-service signup (onboarding)."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import create_access_token, create_refresh_token, hash_password
from app.models.loyalty import LoyaltyProgram
from app.models.staff import Staff
from app.models.tenant import Branch, Tenant
from app.schemas.auth import LoginResponse

router = APIRouter(prefix='/onboarding', tags=['onboarding'])


class SignupRequest(BaseModel):
    restaurant_name: str
    slug: str
    email: EmailStr
    password: str
    phone: str | None = None
    owner_name: str
    branch_name: str = 'Main Branch'


@router.post('/signup', response_model=LoginResponse, status_code=201)
async def signup(body: SignupRequest, db: AsyncSession = Depends(get_db)):
    # Check slug uniqueness
    result = await db.execute(select(Tenant).where(Tenant.slug == body.slug))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail='This slug is already taken')

    # Check email uniqueness
    result = await db.execute(select(Tenant).where(Tenant.email == body.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail='Email already registered')

    # Create tenant
    tenant = Tenant(
        slug=body.slug,
        name=body.restaurant_name,
        email=body.email,
        phone=body.phone,
        status='trial',
        plan='starter',
    )
    db.add(tenant)
    await db.flush()

    # Create default branch
    branch = Branch(
        tenant_id=tenant.id,
        name=body.branch_name,
        slug='main',
    )
    db.add(branch)
    await db.flush()

    # Create owner staff account
    staff = Staff(
        tenant_id=tenant.id,
        branch_id=branch.id,
        name=body.owner_name,
        email=body.email,
        hashed_password=hash_password(body.password),
        role='owner',
    )
    db.add(staff)
    await db.flush()

    # Create default loyalty program
    program = LoyaltyProgram(tenant_id=tenant.id)
    db.add(program)
    await db.flush()

    # Generate tokens
    extra = {'tenant_id': str(tenant.id), 'role': 'owner'}
    access_token = create_access_token(str(staff.id), extra)
    refresh_token = create_refresh_token(str(staff.id))

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        staff_id=str(staff.id),
        name=staff.name,
        role='owner',
        tenant_id=str(tenant.id),
    )


@router.get('/check-slug/{slug}')
async def check_slug(slug: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Tenant).where(Tenant.slug == slug))
    taken = result.scalar_one_or_none() is not None
    return {'slug': slug, 'available': not taken}
