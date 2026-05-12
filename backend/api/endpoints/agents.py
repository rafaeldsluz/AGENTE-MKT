"""Endpoints para gerenciar e disparar agentes."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from config.database import get_db
from models.agent_log import AgentLog
from api.schemas import AgentLogOut, TriggerAgentRequest, TriggerAgentResponse
from tasks.agent_tasks import trigger_agent

router = APIRouter()

VALID_AGENTS = [
    "orchestrator", "trend_detector", "product_hunter", "funnel_analyst",
    "ad_spy", "creative_generator", "campaign_manager", "audience_discoverer",
    "quant_analyst", "scale_agent",
]


@router.post("/trigger", response_model=TriggerAgentResponse)
async def trigger_agent_endpoint(body: TriggerAgentRequest):
    """Dispara um agente específico de forma assíncrona via Celery."""
    if body.agent_name not in VALID_AGENTS:
        raise HTTPException(status_code=400, detail=f"Agente inválido. Válidos: {VALID_AGENTS}")

    task = trigger_agent.apply_async(args=[body.agent_name], queue="agents")
    return TriggerAgentResponse(
        task_id=task.id,
        agent_name=body.agent_name,
        message=f"Agente '{body.agent_name}' disparado. Task ID: {task.id}",
    )


@router.get("/logs", response_model=list[AgentLogOut])
async def get_agent_logs(
    agent_name: str | None = None,
    limit: int = Query(default=100, le=500),
    db: AsyncSession = Depends(get_db),
):
    q = select(AgentLog).order_by(desc(AgentLog.created_at)).limit(limit)
    if agent_name:
        q = q.where(AgentLog.agent_name == agent_name)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/status")
async def get_agents_status():
    """Retorna lista de agentes e seus agendamentos."""
    return {
        "agents": [
            {"name": "orchestrator", "schedule": "A cada hora", "description": "Orquestrador geral"},
            {"name": "quant_analyst", "schedule": "A cada 30 min", "description": "Análise de métricas"},
            {"name": "trend_detector", "schedule": "A cada 6 horas", "description": "Detector de tendências"},
            {"name": "product_hunter", "schedule": "A cada 12 horas", "description": "Caçador de produtos"},
            {"name": "funnel_analyst", "schedule": "No ciclo do orchestrator", "description": "Analista de funil"},
            {"name": "ad_spy", "schedule": "No ciclo do orchestrator", "description": "Espião de anúncios"},
            {"name": "creative_generator", "schedule": "No ciclo do orchestrator", "description": "Gerador de criativos"},
            {"name": "campaign_manager", "schedule": "No ciclo do orchestrator", "description": "Gestor de campanhas"},
            {"name": "audience_discoverer", "schedule": "No ciclo do orchestrator", "description": "Descobridor de públicos"},
            {"name": "scale_agent", "schedule": "A cada 4 horas", "description": "Agente de escala"},
        ]
    }
