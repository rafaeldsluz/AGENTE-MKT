"""Agente Orquestrador — coordena todos os agentes e toma decisões estratégicas."""
import structlog
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from agents.base_agent import BaseAgent
from agents.trend_detector import TrendDetectorAgent
from agents.product_hunter import ProductHunterAgent
from agents.funnel_analyst import FunnelAnalystAgent
from agents.ad_spy import AdSpyAgent
from agents.creative_generator import CreativeGeneratorAgent
from agents.campaign_manager import CampaignManagerAgent
from agents.audience_discoverer import AudienceDiscovererAgent
from agents.quant_analyst import QuantAnalystAgent
from agents.scale_agent import ScaleAgent

from models.agent_log import AgentName
from models.campaign import Campaign, CampaignStatus
from models.product import Product, ProductStatus
from models.metrics import BudgetTransaction
from integrations.claude_client import ask_claude_json
from config.settings import settings
from services.notifier import notify

logger = structlog.get_logger(__name__)

SYSTEM_PROMPT = """Você é o orquestrador de um sistema de marketing digital autônomo.
Analise o estado atual do sistema e determine a melhor sequência de ações para maximizar ROI
com preservação de capital. Priorize: segurança do capital > aprendizado > lucro."""


class OrchestratorAgent(BaseAgent):
    name = AgentName.ORCHESTRATOR

    async def _execute(self) -> dict:
        self.log.info("orchestrator_cycle_start")

        # Coletar estado atual do sistema
        system_state = await self._get_system_state()
        self.log.info("system_state", **{k: v for k, v in system_state.items() if isinstance(v, (int, float, str))})

        # Decisão estratégica via IA
        strategy = await self._decide_strategy(system_state)

        # Executar agentes conforme prioridade decidida
        results = await self._run_agents_by_priority(strategy)

        # Relatório de status e notificação
        await self._send_status_report(system_state, results)

        return {"system_state": system_state, "strategy": strategy, "results": results}

    async def _get_system_state(self) -> dict:
        """Coleta métricas agregadas do sistema."""
        products_total = await self.db.scalar(select(func.count(Product.id)))
        products_approved = await self.db.scalar(
            select(func.count(Product.id)).where(Product.status == ProductStatus.APPROVED)
        )
        campaigns_active = await self.db.scalar(
            select(func.count(Campaign.id)).where(
                Campaign.status.in_([CampaignStatus.TESTING, CampaignStatus.ACTIVE, CampaignStatus.SCALING])
            )
        )
        campaigns_paused = await self.db.scalar(
            select(func.count(Campaign.id)).where(Campaign.status == CampaignStatus.PAUSED)
        )
        winners = await self.db.scalar(
            select(func.count(Campaign.id)).where(Campaign.is_winner == True)
        )

        # Total gasto e receita
        total_spend = await self.db.scalar(
            select(func.sum(Campaign.total_spend))
        ) or 0
        total_revenue = await self.db.scalar(
            select(func.sum(Campaign.revenue))
        ) or 0

        return {
            "products_total": products_total or 0,
            "products_approved": products_approved or 0,
            "campaigns_active": campaigns_active or 0,
            "campaigns_paused": campaigns_paused or 0,
            "winner_campaigns": winners or 0,
            "total_spend": float(total_spend),
            "total_revenue": float(total_revenue),
            "overall_roas": float(total_revenue) / float(total_spend) if total_spend > 0 else 0,
            "capital_remaining": settings.initial_capital - float(total_spend),
        }

    async def _decide_strategy(self, state: dict) -> dict:
        """Claude decide quais agentes executar e em que ordem."""
        user_msg = f"""
Estado atual do sistema:
{state}

Configurações:
- Capital inicial: R$ {settings.initial_capital}
- Capital restante: R$ {state['capital_remaining']:.2f}
- Max gasto/campanha: R$ {settings.max_spend_per_campaign}
- ROAS mínimo para escala: {settings.min_roas_to_scale}

Baseado no estado atual, determine a prioridade de execução dos agentes para este ciclo.
Considere: fase do sistema (descoberta/teste/escala), saúde do capital e campanhas ativas.

Retorne JSON:
{{
  "phase": "discovery|testing|scaling|optimization",
  "priority_agents": ["agent1", "agent2"],
  "agents_to_skip": ["agent_to_skip"],
  "reasoning": "justificativa estratégica",
  "capital_allocation": {{
    "new_campaigns_percent": 0-100,
    "scaling_percent": 0-100,
    "reserve_percent": 0-100
  }},
  "alerts": ["alerta se houver algo crítico"]
}}

Agentes disponíveis: trend_detector, product_hunter, funnel_analyst, ad_spy,
creative_generator, campaign_manager, audience_discoverer, quant_analyst, scale_agent
"""
        data, tokens = await ask_claude_json(SYSTEM_PROMPT, user_msg, max_tokens=1500)
        await self._persist_log(
            action="strategic_decision",
            message=f"Fase: {data.get('phase', 'unknown')}",
            tokens_used=tokens,
            output_data=data,
            reasoning=data.get("reasoning"),
        )
        return data

    async def _run_agents_by_priority(self, strategy: dict) -> dict:
        """Executa agentes na ordem definida pela estratégia."""
        agent_map = {
            "trend_detector": TrendDetectorAgent,
            "product_hunter": ProductHunterAgent,
            "funnel_analyst": FunnelAnalystAgent,
            "ad_spy": AdSpyAgent,
            "creative_generator": CreativeGeneratorAgent,
            "campaign_manager": CampaignManagerAgent,
            "audience_discoverer": AudienceDiscovererAgent,
            "quant_analyst": QuantAnalystAgent,
            "scale_agent": ScaleAgent,
        }

        priority = strategy.get("priority_agents", list(agent_map.keys()))
        skip = set(strategy.get("agents_to_skip", []))
        results = {}

        for agent_name in priority:
            if agent_name in skip or agent_name not in agent_map:
                continue
            try:
                agent_cls = agent_map[agent_name]
                agent = agent_cls(self.db)
                result = await agent.run()
                results[agent_name] = {"status": "ok", "result": result}
                self.log.info("agent_completed", agent=agent_name)
            except Exception as e:
                results[agent_name] = {"status": "error", "error": str(e)}
                self.log.error("agent_failed", agent=agent_name, error=str(e))

        return results

    async def _send_status_report(self, state: dict, results: dict):
        """Envia relatório de status via Telegram."""
        try:
            msg = (
                f"🤖 *Agent MKT — Relatório do Ciclo*\n\n"
                f"📦 Produtos aprovados: {state['products_approved']}\n"
                f"🚀 Campanhas ativas: {state['campaigns_active']}\n"
                f"🏆 Campanhas vencedoras: {state['winner_campaigns']}\n"
                f"💰 ROAS geral: {state['overall_roas']:.2f}\n"
                f"💳 Capital restante: R$ {state['capital_remaining']:.2f}\n\n"
                f"Agentes executados: {len([r for r in results.values() if r['status'] == 'ok'])}/{len(results)}"
            )
            await notify(msg)
        except Exception as e:
            self.log.warning("notification_error", error=str(e))
