"""Endpoint de overview geral do sistema."""
from datetime import date, timedelta
from decimal import Decimal
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from config.database import get_db
from config.settings import settings
from models.campaign import Campaign, CampaignStatus
from models.product import Product, ProductStatus
from models.metrics import DailyMetric
from api.schemas import SystemOverview

router = APIRouter()


@router.get("/", response_model=SystemOverview)
async def get_overview(db: AsyncSession = Depends(get_db)):
    today = date.today()

    products_total = await db.scalar(select(func.count(Product.id))) or 0
    products_approved = await db.scalar(
        select(func.count(Product.id)).where(Product.status == ProductStatus.APPROVED)
    ) or 0
    campaigns_active = await db.scalar(
        select(func.count(Campaign.id)).where(
            Campaign.status.in_([CampaignStatus.TESTING, CampaignStatus.ACTIVE, CampaignStatus.SCALING])
        )
    ) or 0
    campaigns_paused = await db.scalar(
        select(func.count(Campaign.id)).where(Campaign.status == CampaignStatus.PAUSED)
    ) or 0
    winner_campaigns = await db.scalar(
        select(func.count(Campaign.id)).where(Campaign.is_winner == True)
    ) or 0

    total_spend = float(await db.scalar(select(func.sum(Campaign.total_spend))) or 0)
    total_revenue = float(await db.scalar(select(func.sum(Campaign.revenue))) or 0)

    today_spend = float(await db.scalar(
        select(func.sum(DailyMetric.spend)).where(DailyMetric.metric_date == today)
    ) or 0)
    today_revenue = float(await db.scalar(
        select(func.sum(DailyMetric.revenue)).where(DailyMetric.metric_date == today)
    ) or 0)

    return SystemOverview(
        products_total=products_total,
        products_approved=products_approved,
        campaigns_active=campaigns_active,
        campaigns_paused=campaigns_paused,
        winner_campaigns=winner_campaigns,
        total_spend=total_spend,
        total_revenue=total_revenue,
        overall_roas=total_revenue / total_spend if total_spend > 0 else 0,
        capital_remaining=settings.initial_capital - total_spend,
        today_spend=today_spend,
        today_revenue=today_revenue,
    )
