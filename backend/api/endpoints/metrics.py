from datetime import date, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from uuid import UUID

from config.database import get_db
from models.metrics import DailyMetric
from api.schemas import DailyMetricOut, MetricsSummary

router = APIRouter()


@router.get("/daily", response_model=list[DailyMetricOut])
async def get_daily_metrics(
    campaign_id: UUID | None = None,
    days: int = Query(default=7, le=90),
    db: AsyncSession = Depends(get_db),
):
    since = date.today() - timedelta(days=days)
    q = (
        select(DailyMetric)
        .where(DailyMetric.metric_date >= since)
        .order_by(desc(DailyMetric.metric_date))
        .limit(500)
    )
    if campaign_id:
        q = q.where(DailyMetric.campaign_id == campaign_id)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/summary", response_model=MetricsSummary)
async def get_metrics_summary(
    days: int = Query(default=7, le=90),
    db: AsyncSession = Depends(get_db),
):
    since = date.today() - timedelta(days=days)
    result = await db.execute(
        select(
            func.sum(DailyMetric.spend).label("spend"),
            func.sum(DailyMetric.revenue).label("revenue"),
            func.sum(DailyMetric.impressions).label("impressions"),
            func.sum(DailyMetric.clicks).label("clicks"),
            func.sum(DailyMetric.conversions).label("conversions"),
            func.avg(DailyMetric.ctr).label("avg_ctr"),
            func.avg(DailyMetric.roas).label("avg_roas"),
            func.avg(DailyMetric.cpa).label("avg_cpa"),
        ).where(DailyMetric.metric_date >= since)
    )
    row = result.one()
    return MetricsSummary(
        period=f"Últimos {days} dias",
        total_spend=float(row.spend or 0),
        total_revenue=float(row.revenue or 0),
        total_impressions=int(row.impressions or 0),
        total_clicks=int(row.clicks or 0),
        total_conversions=int(row.conversions or 0),
        avg_roas=float(row.avg_roas or 0),
        avg_ctr=float(row.avg_ctr or 0),
        avg_cpa=float(row.avg_cpa or 0),
    )
