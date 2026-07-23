from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class CustomerCreate(BaseModel):
    phone: str
    name: str | None = None
    email: str | None = None
    language_pref: str = 'ar'
    referral_code: str | None = None


class CustomerUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    birth_date: str | None = None
    language_pref: str | None = None
    whatsapp_opted_in: bool | None = None


class CustomerRead(BaseModel):
    model_config = {'from_attributes': True}

    id: UUID
    tenant_id: UUID
    phone: str
    phone_verified: bool
    name: str | None
    email: str | None
    birth_date: str | None
    language_pref: str
    tier: str
    points_balance: int
    total_points_earned: int
    total_orders: int
    total_spend: float
    first_order_at: datetime | None
    last_order_at: datetime | None
    referral_code: str | None
    whatsapp_opted_in: bool
    created_at: datetime
