import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class LoyaltyProgram(Base):
    __tablename__ = 'loyalty_programs'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), unique=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    program_name: Mapped[str] = mapped_column(String(100), default='Loyalty Program')
    points_per_egp: Mapped[float] = mapped_column(Float, default=1.0)
    min_order_to_earn: Mapped[float] = mapped_column(Float, default=0.0)
    points_per_egp_redeem: Mapped[float] = mapped_column(Float, default=10.0)
    min_points_to_redeem: Mapped[int] = mapped_column(Integer, default=100)
    max_redeem_percent: Mapped[float] = mapped_column(Float, default=30.0)
    points_expire_after_days: Mapped[int] = mapped_column(Integer, default=365)
    silver_threshold: Mapped[int] = mapped_column(Integer, default=500)
    gold_threshold: Mapped[int] = mapped_column(Integer, default=2000)
    platinum_threshold: Mapped[int] = mapped_column(Integer, default=5000)
    bronze_multiplier: Mapped[float] = mapped_column(Float, default=1.0)
    silver_multiplier: Mapped[float] = mapped_column(Float, default=1.25)
    gold_multiplier: Mapped[float] = mapped_column(Float, default=1.5)
    platinum_multiplier: Mapped[float] = mapped_column(Float, default=2.0)


class LoyaltyTransaction(Base):
    __tablename__ = 'loyalty_transactions'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), nullable=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('customers.id'), nullable=False)
    order_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('orders.id'))
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LoyaltyOffer(Base):
    __tablename__ = 'loyalty_offers'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), nullable=False)
    trigger: Mapped[str] = mapped_column(String(30), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    discount_percent: Mapped[float | None] = mapped_column(Float)
    discount_amount: Mapped[float | None] = mapped_column(Float)
    bonus_points: Mapped[int | None] = mapped_column(Integer)
    valid_days_after_issue: Mapped[int] = mapped_column(Integer, default=30)
    max_uses_per_customer: Mapped[int] = mapped_column(Integer, default=1)
    trigger_days_inactive: Mapped[int | None] = mapped_column(Integer)


class CustomerOffer(Base):
    __tablename__ = 'customer_offers'

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('tenants.id'), nullable=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('customers.id'), nullable=False)
    offer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('loyalty_offers.id'), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
