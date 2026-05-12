"""Tarefas Celery para execução dos agentes."""
import asyncio
import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from tasks.celery_app import celery_app
from config.database import AsyncSessionLocal
from agents.orchestrator import OrchestratorAgent
from agents.trend_detector import TrendDetectorAgent
from agents.product_hunter import ProductHunterAgent
from agents.funnel_analyst import FunnelAnalystAgent
from agents.creative_generator import CreativeGeneratorAgent
from agents.campaign_manager import CampaignManagerAgent
from agents.quant_analyst import QuantAnalystAgent
from agents.scale_agent import ScaleAgent
from services.learning_engine import LearningEngine

logger = structlog.get_logger(__name__)


def _run_async(coro):
    """Executa coroutine assíncrona dentro de uma task Celery síncrona."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def _with_db(agent_cls, *extra_args):
    async with AsyncSessionLocal() as db:
        agent = agent_cls(db)
        result = await agent.run()
        await db.commit()
        return result


@celery_app.task(
    name="tasks.agent_tasks.run_orchestrator_cycle",
    bind=True,
    max_retries=2,
    default_retry_delay=300,
)
def run_orchestrator_cycle(self):
    try:
        return _run_async(_with_db(OrchestratorAgent))
    except Exception as exc:
        logger.error("orchestrator_task_error", error=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(name="tasks.agent_tasks.run_trend_detector", bind=True, max_retries=2)
def run_trend_detector(self):
    try:
        return _run_async(_with_db(TrendDetectorAgent))
    except Exception as exc:
        raise self.retry(exc=exc)


@celery_app.task(name="tasks.agent_tasks.run_product_hunter", bind=True, max_retries=2)
def run_product_hunter(self):
    try:
        return _run_async(_with_db(ProductHunterAgent))
    except Exception as exc:
        raise self.retry(exc=exc)


@celery_app.task(name="tasks.agent_tasks.run_funnel_analyst", bind=True, max_retries=2)
def run_funnel_analyst(self):
    try:
        return _run_async(_with_db(FunnelAnalystAgent))
    except Exception as exc:
        raise self.retry(exc=exc)


@celery_app.task(name="tasks.agent_tasks.run_creative_generator", bind=True, max_retries=2)
def run_creative_generator(self):
    try:
        return _run_async(_with_db(CreativeGeneratorAgent))
    except Exception as exc:
        raise self.retry(exc=exc)


@celery_app.task(name="tasks.agent_tasks.run_campaign_manager", bind=True, max_retries=2)
def run_campaign_manager(self):
    try:
        return _run_async(_with_db(CampaignManagerAgent))
    except Exception as exc:
        raise self.retry(exc=exc)


@celery_app.task(name="tasks.agent_tasks.run_quant_analyst", bind=True, max_retries=3)
def run_quant_analyst(self):
    try:
        return _run_async(_with_db(QuantAnalystAgent))
    except Exception as exc:
        raise self.retry(exc=exc)


@celery_app.task(name="tasks.agent_tasks.run_scale_agent", bind=True, max_retries=2)
def run_scale_agent(self):
    try:
        return _run_async(_with_db(ScaleAgent))
    except Exception as exc:
        raise self.retry(exc=exc)


@celery_app.task(name="tasks.agent_tasks.run_learning_engine", bind=True, max_retries=1)
def run_learning_engine(self):
    async def _run():
        async with AsyncSessionLocal() as db:
            engine = LearningEngine(db)
            result = await engine.run_analysis()
            await db.commit()
            return result

    try:
        return _run_async(_run())
    except Exception as exc:
        raise self.retry(exc=exc)


@celery_app.task(name="tasks.agent_tasks.trigger_agent")
def trigger_agent(agent_name: str):
    """Dispara um agente específico sob demanda (via API)."""
    agent_map = {
        "orchestrator": OrchestratorAgent,
        "trend_detector": TrendDetectorAgent,
        "product_hunter": ProductHunterAgent,
        "funnel_analyst": FunnelAnalystAgent,
        "creative_generator": CreativeGeneratorAgent,
        "campaign_manager": CampaignManagerAgent,
        "quant_analyst": QuantAnalystAgent,
        "scale_agent": ScaleAgent,
    }
    cls = agent_map.get(agent_name)
    if not cls:
        return {"error": f"Agent '{agent_name}' not found"}
    return _run_async(_with_db(cls))
