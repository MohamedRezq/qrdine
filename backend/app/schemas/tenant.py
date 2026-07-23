from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr


class TenantCreate(BaseModel):
    slug: str
    name: str
    name_ar: str | None = None
    email: EmailStr
    phone: str | None = None
    primary_color: str = '#0D6B56'
    currency: str = 'EGP'
    country_code: str = 'EG'
    timezone: str = 'Africa/Cairo'


class TenantRead(BaseModel):
    model_config = {'from_attributes': True}

    id: UUID
    slug: str
    name: str
    name_ar: str | None
    email: str
    phone: str | None
    logo_url: str | None
    cover_url: str | None
    primary_color: str
    currency: str
    country_code: str
    timezone: str
    plan: str
    status: str
    pos_provider: str
    created_at: datetime
    updated_at: datetime


class BranchCreate(BaseModel):
    name: str
    name_ar: str | None = None
    slug: str
    address: str | None = None
    phone: str | None = None
    table_count: int = 0
    estimated_prep_time: int = 20
    ordering_enabled: bool = True
    pickup_enabled: bool = True


class BranchRead(BaseModel):
    model_config = {'from_attributes': True}

    id: UUID
    tenant_id: UUID
    name: str
    name_ar: str | None
    slug: str
    address: str | None
    phone: str | None
    status: str
    table_count: int
    ordering_enabled: bool
    pickup_enabled: bool
    kiosk_enabled: bool
    whatsapp_enabled: bool
    estimated_prep_time: int
    created_at: datetime
