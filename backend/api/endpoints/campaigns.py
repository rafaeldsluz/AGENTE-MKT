from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from uuid import UUID

from config.database import get_db
from models.campaign import Campaign, CampaignStatus
from api.schemas import CampaignOut, CampaignCreate

router = APIRouter()


@router.get("/", response_model=list[CampaignOut])
async def list_campaigns(
    status: str | None = None,
    platform: str | None = None,
    limit: int = Query(default=50, le=200),
    db: AsyncSession = Depends(get_db),
):
    q = select(Campaign).order_by(desc(Campaign.created_at)).limit(limit)
    if status:
        q = q.where(Campaign.status == status)
    if platform:
        q = q.where(Campaign.platform == platform)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/winners", response_model=list[CampaignOut])
async def list_winners(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Campaign)
        .where(Campaign.is_winner == True)
        .order_by(desc(Campaign.roas))
    )
    return result.scalars().all()


@router.get("/{campaign_id}", response_model=CampaignOut)
async def get_campaign(campaign_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    c = result.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    return c


@router.patch("/{campaign_id}/pause")
async def pause_campaign(campaign_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    c = result.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    c.status = CampaignStatus.PAUSED
    await db.commit()
    return {"success": True}


@router.patch("/{campaign_id}/activate")
async def activate_campaign(campaign_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Campaign).where(Campaign.id == campaign_id))
    c = result.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    c.status = CampaignStatus.ACTIVE
    await db.commit()
    return {"success": True}
