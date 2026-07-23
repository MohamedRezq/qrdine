from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.core.deps import CurrentStaff, DB
from app.models.campaign import Campaign
from app.schemas.campaign import CampaignCreate, CampaignRead

router = APIRouter(prefix='/campaigns', tags=['campaigns'])


@router.get('', response_model=list[CampaignRead])
async def list_campaigns(staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Campaign).where(Campaign.tenant_id == staff.tenant_id).order_by(Campaign.created_at.desc())
    )
    return result.scalars().all()


@router.post('', response_model=CampaignRead, status_code=201)
async def create_campaign(body: CampaignCreate, staff: CurrentStaff, db: DB):
    campaign = Campaign(tenant_id=staff.tenant_id, **body.model_dump())
    db.add(campaign)
    await db.flush()
    return campaign


@router.get('/{campaign_id}', response_model=CampaignRead)
async def get_campaign(campaign_id: UUID, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Campaign).where(Campaign.id == campaign_id, Campaign.tenant_id == staff.tenant_id)
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail='Campaign not found')
    return campaign


@router.post('/{campaign_id}/send', response_model=CampaignRead)
async def send_campaign(campaign_id: UUID, staff: CurrentStaff, db: DB):
    result = await db.execute(
        select(Campaign).where(Campaign.id == campaign_id, Campaign.tenant_id == staff.tenant_id)
    )
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail='Campaign not found')
    if campaign.status not in ('draft', 'scheduled'):
        raise HTTPException(status_code=400, detail='Campaign already sent')

    campaign.status = 'sending'
    await db.flush()

    # Kick off Celery task
    from app.workers.tasks.messaging import send_campaign_task
    send_campaign_task.delay(str(campaign_id))

    return campaign
