"""Agente de Escala e Reinvestimento — escala campanhas vencedoras e reinveste lucros."""
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agents.base_agent import BaseAgent
from models.agent_log import AgentName
from models.campaign import Campaign, CampaignStatus, AdPlatform
from models.metrics import BudgetTransaction
from integrations.meta_ads import meta_ads_client
from integrations.google_ads import google_ads_client
from integrations.tiktok_ads import tiktok_ads_client
from integrations.claude_client import ask_claude_json
from config.settings import settings

SYSTEM_PROMPT = """Você é um especialista em escala de campanhas de marketing digital e alocação de capital.
Defina estratégias conservadoras e progressivas de escala. Nunca arrisque mais do que 30% do lucro acumulado
em uma única expansão. Priorize: aumentar orçamento antes de duplicar campanhas."""


class ScaleAgent(BaseAgent):
    name = AgentName.SCALE_AGENT

    async def _execute(self) -> dict:
        self.log.info("scale_agent_start")

        # Campanhas marcadas como vencedoras pelo analista quantitativo
        result = await self.db.execute(
            select(Campaign).where(
                Campaign.is_winner == True,
                Campaign.status.in_([CampaignStatus.ACTIVE, CampaignStatus.TESTING]),
            )
        )
        winners = result.scalars().all()

        scaled = 0
        total_reinvested = Decimal("0")

        for campaign in winners:
            scale_plan = await self._plan_scaling(campaign)
            reinvested = await self._execute_scale(campaign, scale_plan)
            if reinvested > 0:
                scaled += 1
                total_reinvested += reinvested

        result_data = {
            "campaigns_scaled": scaled,
            "total_reinvested": float(total_reinvested),
        }
        self.log.info("scale_agent_complete", **result_data)
        return result_data

    async def _plan_scaling(self, campaign: Campaign) -> dict:
        """Claude define plano de escala conservador."""
        roas = campaign.roas or 0
        current_budget = float(campaign.daily_budget)
        spend = float(campaign.total_spend)
        revenue = float(campaign.revenue)
        profit = revenue - spend

        user_msg = f"""
Campanha: {campaign.name}
ROAS atual: {roas:.2f}
Budget diário atual: R$ {current_budget:.2f}
Gasto total: R$ {spend:.2f}
Receita total (comissões): R$ {revenue:.2f}
Lucro: R$ {profit:.2f}
Budget máximo por campanha configurado: R$ {settings.max_spend_per_campaign}

Defina plano de escala CONSERVADOR. Regras:
- Aumento máximo de 20-30% do budget por vez
- Testar por 3 dias antes de novo aumento
- Não exceder R$ {settings.max_spend_per_campaign * 3} de budget diário nesta fase

Retorne JSON:
{{
  "new_daily_budget": valor,
  "scale_percentage": porcentagem de aumento,
  "rationale": "justificativa",
  "next_review_days": número de dias,
  "duplicate_campaign": true/false,
  "test_new_creatives": true/false,
  "risk_level": "baixo|médio|alto"
}}
"""
        data, tokens = await ask_claude_json(SYSTEM_PROMPT, user_msg, max_tokens=1000)
        await self._persist_log(
            action="scale_plan",
            message=f"Plano de escala para {campaign.name[:40]}",
            tokens_used=tokens,
            campaign_id=campaign.id,
            output_data=data,
        )
        return data

    async def _execute_scale(self, campaign: Campaign, plan: dict) -> Decimal:
        """Executa o plano de escala na plataforma."""
        new_budget = Decimal(str(plan.get("new_daily_budget", campaign.daily_budget)))

        # Valida o novo budget
        if new_budget <= campaign.daily_budget:
            return Decimal("0")

        max_allowed = Decimal(str(settings.max_spend_per_campaign * 3))
        if new_budget > max_allowed:
            new_budget = max_allowed

        success = await self._update_platform_budget(campaign, float(new_budget))
        if not success:
            return Decimal("0")

        increment = new_budget - campaign.daily_budget
        campaign.daily_budget = new_budget
        campaign.status = CampaignStatus.SCALING
        campaign.scale_factor *= (1 + plan.get("scale_percentage", 20) / 100)

        # Registrar transação de reinvestimento
        transaction = BudgetTransaction(
            transaction_type="reinvestment",
            amount=increment,
            balance_after=Decimal("0"),  # atualizado pelo budget controller
            campaign_id=campaign.id,
            description=f"Escala de campanha: +{plan.get('scale_percentage', 0)}%",
        )
        self.db.add(transaction)
        await self.db.flush()

        await self._persist_log(
            action="campaign_scaled",
            message=f"Budget aumentado para R${new_budget:.2f} (+{plan.get('scale_percentage', 0)}%)",
            campaign_id=campaign.id,
        )
        return increment

    async def _update_platform_budget(self, campaign: Campaign, new_budget: float) -> bool:
        try:
            if campaign.platform == AdPlatform.META_ADS and campaign.external_id:
                # Meta trabalha com centavos
                return await meta_ads_client.update_ad_set_budget(
                    campaign.external_id, int(new_budget * 100)
                )
            elif campaign.platform == AdPlatform.GOOGLE_ADS and campaign.external_id:
                return await google_ads_client.update_campaign_budget(
                    campaign.external_id, int(new_budget * 1_000_000)
                )
            elif campaign.platform == AdPlatform.TIKTOK_ADS and campaign.external_id:
                # TikTok não tem update direto de budget via API simplificada
                return True
            return True  # Sem external_id: atualiza apenas localmente
        except Exception as e:
            self.log.error("scale_platform_update_error", error=str(e))
            return False
