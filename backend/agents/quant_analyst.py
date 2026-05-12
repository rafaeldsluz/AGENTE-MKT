"""Agente Analista Quantitativo — monitora métricas e identifica padrões de desempenho."""
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from agents.base_agent import BaseAgent
from models.agent_log import AgentName
from models.campaign import Campaign, CampaignStatus, AdPlatform
from models.metrics import DailyMetric
from integrations.meta_ads import meta_ads_client
from integrations.google_ads import google_ads_client
from integrations.tiktok_ads import tiktok_ads_client
from integrations.claude_client import ask_claude_json
from config.settings import settings

SYSTEM_PROMPT = """Você é um analista quantitativo especializado em métricas de marketing digital.
Analise dados de desempenho com rigor estatístico. Identifique quais campanhas têm potencial real
de lucro e quais estão drenando capital. Seja conservador: prefira pausar cedo a escalar tarde.
Use os critérios: ROAS >= 2.0 para escalar, gasto > 30% do orçamento sem conversão para pausar."""


class QuantAnalystAgent(BaseAgent):
    name = AgentName.QUANT_ANALYST

    async def _execute(self) -> dict:
        self.log.info("quant_analyst_start")

        # Campanhas em execução
        result = await self.db.execute(
            select(Campaign).where(
                Campaign.status.in_([CampaignStatus.TESTING, CampaignStatus.ACTIVE, CampaignStatus.SCALING])
            )
        )
        campaigns = result.scalars().all()

        decisions = {"pause": 0, "continue": 0, "scale_candidate": 0}

        for campaign in campaigns:
            # 1. Coletar métricas atualizadas da plataforma
            metrics = await self._fetch_platform_metrics(campaign)
            if not metrics:
                continue

            # 2. Persistir métricas diárias
            await self._save_daily_metric(campaign, metrics)

            # 3. Analisar e tomar decisão
            decision = await self._analyze_and_decide(campaign, metrics)

            # 4. Aplicar decisão
            if decision["action"] == "pause":
                campaign.status = CampaignStatus.PAUSED
                decisions["pause"] += 1
            elif decision["action"] == "scale":
                campaign.is_winner = True
                decisions["scale_candidate"] += 1
            else:
                decisions["continue"] += 1

            # Atualizar métricas na campanha
            self._update_campaign_metrics(campaign, metrics)

        await self.db.flush()
        self.log.info("quant_analyst_complete", **decisions)
        return decisions

    async def _fetch_platform_metrics(self, campaign: Campaign) -> dict | None:
        if not campaign.external_id:
            return None

        try:
            today = date.today()
            start = (today - timedelta(days=7)).strftime("%Y-%m-%d")
            end = today.strftime("%Y-%m-%d")

            if campaign.platform == AdPlatform.META_ADS:
                return await meta_ads_client.get_campaign_insights(campaign.external_id, "last_7d")
            elif campaign.platform == AdPlatform.GOOGLE_ADS:
                return await google_ads_client.get_campaign_metrics(campaign.external_id)
            elif campaign.platform == AdPlatform.TIKTOK_ADS:
                return await tiktok_ads_client.get_campaign_report(campaign.external_id, start, end)
        except Exception as e:
            self.log.error("metrics_fetch_error", campaign_id=str(campaign.id), error=str(e))
            return None

    async def _save_daily_metric(self, campaign: Campaign, metrics: dict):
        spend = float(metrics.get("spend", 0))
        revenue = float(metrics.get("revenue", 0))
        clicks = int(metrics.get("clicks", 0))
        impressions = int(metrics.get("impressions", 0))
        conversions = int(metrics.get("conversions", 0))

        metric = DailyMetric(
            campaign_id=campaign.id,
            metric_date=date.today(),
            platform=str(campaign.platform),
            impressions=impressions,
            clicks=clicks,
            conversions=conversions,
            spend=Decimal(str(spend)),
            revenue=Decimal(str(revenue)),
            ctr=metrics.get("ctr") or (clicks / impressions * 100 if impressions > 0 else 0),
            cpc=Decimal(str(metrics.get("cpc", 0))),
            cpa=Decimal(str(spend / conversions)) if conversions > 0 else None,
            roas=revenue / spend if spend > 0 else 0,
            cvr=conversions / clicks * 100 if clicks > 0 else 0,
            roi=(revenue - spend) / spend * 100 if spend > 0 else 0,
            raw_data=metrics,
        )
        self.db.add(metric)
        await self.db.flush()

    async def _analyze_and_decide(self, campaign: Campaign, metrics: dict) -> dict:
        spend = float(metrics.get("spend", 0))
        revenue = float(metrics.get("revenue", 0))
        conversions = int(metrics.get("conversions", 0))
        roas = revenue / spend if spend > 0 else 0

        # Regras quantitativas (sem IA para velocidade)
        commission_value = float(campaign.product.commission_value or 50) if hasattr(campaign, 'product') and campaign.product else 50

        # Pausa automática: gasto > 50% do orçamento sem nenhuma conversão
        if spend > settings.max_spend_per_campaign * 0.5 and conversions == 0:
            await self._persist_log(
                action="auto_pause_no_conversions",
                message=f"Gasto R${spend:.2f} sem conversões — pausando",
                campaign_id=campaign.id,
                input_data=metrics,
                confidence_score=0.95,
            )
            return {"action": "pause", "reason": "no_conversions_high_spend"}

        # Pausa: ROAS < 0.5 com gasto significativo
        if spend > 20 and roas < 0.5:
            await self._persist_log(
                action="auto_pause_low_roas",
                message=f"ROAS={roas:.2f} abaixo do mínimo aceitável — pausando",
                campaign_id=campaign.id,
                input_data=metrics,
                confidence_score=0.90,
            )
            return {"action": "pause", "reason": "low_roas"}

        # Candidato a escala: ROAS >= min configurado com gasto > R$30
        if spend > 30 and roas >= settings.min_roas_to_scale:
            await self._persist_log(
                action="scale_candidate",
                message=f"ROAS={roas:.2f} — candidato a escala",
                campaign_id=campaign.id,
                input_data=metrics,
                confidence_score=0.85,
            )
            return {"action": "scale", "reason": "profitable_roas"}

        return {"action": "continue", "reason": "monitoring"}

    def _update_campaign_metrics(self, campaign: Campaign, metrics: dict):
        spend = float(metrics.get("spend", 0))
        revenue = float(metrics.get("revenue", 0))
        campaign.total_spend = Decimal(str(spend))
        campaign.revenue = Decimal(str(revenue))
        campaign.impressions = int(metrics.get("impressions", 0))
        campaign.clicks = int(metrics.get("clicks", 0))
        campaign.conversions = int(metrics.get("conversions", 0))
        campaign.roas = revenue / spend if spend > 0 else 0
        campaign.ctr = metrics.get("ctr")
        campaign.cpc = Decimal(str(metrics.get("cpc", 0)))
