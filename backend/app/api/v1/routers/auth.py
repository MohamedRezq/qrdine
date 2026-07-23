import random
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.redis import store_otp, verify_otp
from app.core.security import create_access_token, create_refresh_token, decode_token, verify_password
from app.models.customer import Customer
from app.models.staff import Staff
from app.models.tenant import Tenant
from app.schemas.auth import LoginRequest, LoginResponse, OtpRequest, OtpVerify, RefreshRequest, TokenPair
from app.services.loyalty import issue_welcome_offer

router = APIRouter(prefix='/auth', tags=['auth'])


@router.post('/login', response_model=LoginResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Staff).where(Staff.email == body.email))
    staff = result.scalar_one_or_none()

    if not staff or not verify_password(body.password, staff.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid credentials')

    if not staff.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Account disabled')

    extra = {'tenant_id': str(staff.tenant_id), 'role': staff.role}
    access_token = create_access_token(str(staff.id), extra)
    refresh_token = create_refresh_token(str(staff.id))

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        staff_id=str(staff.id),
        name=staff.name,
        role=staff.role,
        tenant_id=str(staff.tenant_id),
    )


@router.post('/refresh', response_model=TokenPair)
async def refresh_token(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    try:
        payload = decode_token(body.refresh_token)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid refresh token')

    if payload.get('type') != 'refresh':
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token type')

    result = await db.execute(select(Staff).where(Staff.id == payload['sub']))
    staff = result.scalar_one_or_none()
    if not staff or not staff.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='User not found')

    extra = {'tenant_id': str(staff.tenant_id), 'role': staff.role}
    return TokenPair(
        access_token=create_access_token(str(staff.id), extra),
        refresh_token=create_refresh_token(str(staff.id)),
    )


@router.post('/otp/request')
async def request_otp(body: OtpRequest):
    otp = str(random.randint(100000, 999999))
    await store_otp(body.phone, otp)
    # TODO: Send via Unifonic SMS in production
    # For dev, return OTP in response (remove in production)
    return {'message': 'OTP sent', 'dev_otp': otp}


@router.post('/otp/verify')
async def verify_otp_endpoint(body: OtpVerify, db: AsyncSession = Depends(get_db)):
    valid = await verify_otp(body.phone, body.otp)
    if not valid:
        raise HTTPException(status_code=400, detail='Invalid or expired OTP')

    # Resolve tenant
    result = await db.execute(select(Tenant).where(Tenant.slug == body.tenant_slug))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail='Restaurant not found')

    # Find or create customer
    result = await db.execute(
        select(Customer).where(
            Customer.tenant_id == tenant.id,
            Customer.phone == body.phone,
        )
    )
    customer = result.scalar_one_or_none()
    is_new = False

    if not customer:
        customer = Customer(
            tenant_id=tenant.id,
            phone=body.phone,
            phone_verified=True,
            referral_code=f'QR{secrets.token_hex(4).upper()}',
        )
        db.add(customer)
        await db.flush()
        is_new = True
        await issue_welcome_offer(db, tenant.id, customer)
    else:
        customer.phone_verified = True

    # Handle referral code
    if hasattr(body, 'referral_code') and body.referral_code and is_new:
        referrer_result = await db.execute(
            select(Customer).where(
                Customer.tenant_id == tenant.id,
                Customer.referral_code == body.referral_code,
            )
        )
        referrer = referrer_result.scalar_one_or_none()
        if referrer and referrer.id != customer.id:
            customer.referred_by = referrer.id

    # Generate customer access token
    token = create_access_token(
        str(customer.id),
        extra={'tenant_id': str(tenant.id), 'type': 'customer'},
    )

    await db.flush()

    return {
        'message': 'Verified',
        'phone': body.phone,
        'tenant_slug': body.tenant_slug,
        'customer_id': str(customer.id),
        'access_token': token,
        'is_new': is_new,
        'points_balance': customer.points_balance,
        'tier': customer.tier,
    }
