from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class LoyaltyProgramRead(BaseModel):
    model_config = {'from_attributes': True}
    id: UUID
    tenant_id: UUID
    is_active: bool
    program_name: str
    points_per_egp: float
    min_order_to_earn: float
    points_per_egp_redeem: float
    min_points_to_redeem: int
    max_redeem_percent: float
    points_expire_after_days: int
    silver_threshold: int
    gold_threshold: int
    platinum_threshold: int
    bronze_multiplier: float
    silver_multiplier: float
    gold_multiplier: float
    platinum_multiplier: float


class LoyaltyProgramUpdate(BaseModel):
    is_active: bool | None = None
    program_name: str | None = None
    points_per_egp: float | None = None
    min_order_to_earn: float | None = None
    points_per_egp_redeem: float | None = None
    min_points_to_redeem: int | None = None
    max_redeem_percent: float | None = None
    points_expire_after_days: int | None = None
    silver_threshold: int | None = None
    gold_threshold: int | None = None
    platinum_threshold: int | None = None
    bronze_multiplier: float | None = None
    silver_multiplier: float | None = None
    gold_multiplier: float | None = None
    platinum_multiplier: float | None = None


class LoyaltyTransactionRead(BaseModel):
    model_config = {'from_attributes': True}
    id: UUID
    tenant_id: UUID
    customer_id: UUID
    order_id: UUID | None
    type: str
    points: int
    balance_after: int
    description: str | None
    expires_at: datetime | None
    created_at: datetime


class LoyaltyOfferCreate(BaseModel):
    trigger: str
    name: str
    description: str | None = None
    is_active: bool = True
    discount_percent: float | None = None
    discount_amount: float | None = None
    bonus_points: int | None = None
    valid_days_after_issue: int = 30
    max_uses_per_customer: int = 1
    trigger_days_inactive: int | None = None


class LoyaltyOfferRead(BaseModel):
    model_config = {'from_attributes': True}
    id: UUID
    tenant_id: UUID
    trigger: str
    name: str
    description: str | None
    is_active: bool
    discount_percent: float | None
    discount_amount: float | None
    bonus_points: int | None
    valid_days_after_issue: int
    max_uses_per_customer: int
    trigger_days_inactive: int | None


class CustomerOfferRead(BaseModel):
    model_config = {'from_attributes': True}
    id: UUID
    customer_id: UUID
    offer_id: UUID
    code: str
    issued_at: datetime
    expires_at: datetime
    used_at: datetime | None
