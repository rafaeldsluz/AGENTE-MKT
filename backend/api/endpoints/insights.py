from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from config.database import get_db
from models.agent_log import LearningInsight
from api.schemas import LearningInsightOut
from tasks.agent_tasks import run_learning_engine

router = APIRouter()


@router.get("/", response_model=list[LearningInsightOut])
async def list_insights(
    insight_type: str | None = None,
    limit: int = Query(default=20, le=100),
    db: AsyncSession = Depends(get_db),
):
    q = (
        select(LearningInsight)
        .where(LearningInsight.is_active == True)
        .order_by(desc(LearningInsight.impact_score))
        .limit(limit)
    )
    if insight_type:
        q = q.where(LearningInsight.insight_type == insight_type)
    result = await db.execute(q)
    return result.scalars().all()


@router.post("/trigger-analysis")
async def trigger_learning_analysis():
    """Dispara análise de aprendizado manualmente."""
    task = run_learning_engine.apply_async(queue="analysis")
    return {"task_id": task.id, "message": "Análise de aprendizado iniciada"}
