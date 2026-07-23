from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class CampaignCreate(BaseModel):
    name: str
    type: str
    message_body: str
    segment_config: dict = {}
    scheduled_at: datetime | None = None


class CampaignRead(BaseModel):
    model_config = {'from_attributes': True}
    id: UUID
    tenant_id: UUID
    name: str
    type: str
    status: str
    segment_config: dict
    estimated_reach: int | None
    message_body: str
    scheduled_at: datetime | None
    sent_at: datetime | None
    total_sent: int
    total_delivered: int
    total_converted: int
    conversion_revenue: float
    created_at: datetime
