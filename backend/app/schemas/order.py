from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class OrderItemModifierCreate(BaseModel):
    option_id: str
    group_name: str
    option_name: str
    price_delta: float


class OrderItemCreate(BaseModel):
    item_id: str | None = None
    item_name: str
    unit_price: float
    quantity: int = 1
    modifiers: list[OrderItemModifierCreate] = []
    notes: str | None = None


class OrderCreate(BaseModel):
    branch_id: UUID
    channel: str
    table_number: str | None = None
    items: list[OrderItemCreate]
    loyalty_points_to_redeem: int = 0
    offer_code: str | None = None
    customer_name: str | None = None
    customer_phone: str | None = None
    customer_notes: str | None = None
    payment_method: str | None = None


class OrderItemRead(BaseModel):
    model_config = {'from_attributes': True}
    id: UUID
    order_id: UUID
    item_id: UUID | None
    item_name: str
    unit_price: float
    quantity: int
    total_price: float
    modifiers: list[dict]
    notes: str | None


class OrderRead(BaseModel):
    model_config = {'from_attributes': True}
    id: UUID
    tenant_id: UUID
    branch_id: UUID
    customer_id: UUID | None
    order_number: int
    channel: str
    table_number: str | None
    status: str
    subtotal: float
    discount_amount: float
    tax_amount: float
    total: float
    payment_method: str | None
    payment_status: str
    points_earned: int
    points_redeemed: int
    loyalty_discount: float
    customer_name: str | None
    customer_phone: str | None
    customer_notes: str | None
    estimated_prep_minutes: int | None
    rating: int | None
    items: list[OrderItemRead]
    confirmed_at: datetime | None
    ready_at: datetime | None
    served_at: datetime | None
    created_at: datetime
    updated_at: datetime


class OrderStatusUpdate(BaseModel):
    status: str


class OrderRating(BaseModel):
    rating: int
