"""Agente Gestor de Campanhas — cria e gerencia campanhas nas plataformas de anúncios."""
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agents.base_agent import BaseAgent
from models.agent_log import AgentName
from models.product import Product, ProductStatus
from models.campaign import Campaign, AdGroup, Ad, AdPlatform, CampaignStatus, CampaignObjective
from models.creative import Creative, CreativeStatus
from integrations.meta_ads import meta_ads_client
from integrations.google_ads import google_ads_client
from integrations.tiktok_ads import tiktok_ads_client
from integrations.claude_client import ask_claude_json
from config.settings import settings

SYSTEM_PROMPT = """Você é um especialista em gestão de campanhas de tráfego pago com foco em ROI.
Determine a melhor estratégia de lançamento de campanha: plataforma ideal, orçamento de teste,
estrutura de anúncios e métricas de sucesso para cada produto."""


class CampaignManagerAgent(BaseAgent):
    name = AgentName.CAMPAIGN_MANAGER

    async def _execute(self) -> dict:
        self.log.info("campaign_manager_start")

        # Produtos aprovados sem campanhas ativas
        result = await self.db.execute(
            select(Product).where(Product.status == ProductStatus.APPROVED).limit(3)
        )
        products = result.scalars().all()

        created = 0
        for product in products:
            # Verificar se já existe campanha ativa para esse produto
            existing = await self.db.execute(
                select(Campaign).where(
                    Campaign.product_id == product.id,
                    Campaign.status.in_([CampaignStatus.TESTING, CampaignStatus.ACTIVE]),
                )
            )
            if existing.scalar_one_or_none():
                continue

            strategy = await self._plan_campaign_strategy(product)
            campaign = await self._launch_campaign(product, strategy)
            if campaign:
                created += 1
                product.status = ProductStatus.ACTIVE

        await self.db.flush()
        result_data = {"campaigns_created": created}
        self.log.info("campaign_manager_complete", **result_data)
        return result_data

    async def _plan_campaign_strategy(self, product: Product) -> dict:
        """Claude define a melhor estratégia de campanha para o produto."""
        page_analysis = product.page_analysis or {}

        user_msg = f"""
Produto: {product.name}
Preço: R$ {product.price}
Comissão: {product.commission_percent}% (R$ {product.commission_value})
Score geral: {product.overall_score}
Tem VSL: {product.has_vsl}
Público: {page_analysis.get("target_audience")}
Orçamento disponível por campanha: R$ {settings.max_spend_per_campaign}
Capital total disponível: R$ {settings.initial_capital}

Defina a estratégia de campanha de teste:

Retorne JSON:
{{
  "recommended_platform": "meta_ads|google_ads|tiktok_ads",
  "platform_reasoning": "por que essa plataforma",
  "campaign_objective": "conversions|traffic",
  "daily_budget": valor em reais,
  "test_duration_days": número de dias,
  "success_metrics": {{
    "min_roas": número,
    "max_cpa": valor,
    "min_ctr": porcentagem
  }},
  "campaign_structure": {{
    "num_ad_groups": número,
    "ads_per_group": número
  }},
  "targeting_approach": "descrição",
  "pause_if": "condição para pausar"
}}
"""
        data, tokens = await ask_claude_json(SYSTEM_PROMPT, user_msg, max_tokens=1500)
        await self._persist_log(
            action="campaign_strategy",
            message=f"Estratégia definida para {product.name[:40]}",
            tokens_used=tokens,
            product_id=product.id,
            output_data=data,
        )
        return data

    async def _launch_campaign(self, product: Product, strategy: dict) -> Campaign | None:
        """Cria a campanha na plataforma escolhida."""
        platform_str = strategy.get("recommended_platform", "meta_ads")
        daily_budget = float(strategy.get("daily_budget", settings.max_daily_spend / 3))

        # Valida orçamento
        if daily_budget > settings.max_spend_per_campaign:
            daily_budget = settings.max_spend_per_campaign

        platform_map = {
            "meta_ads": AdPlatform.META_ADS,
            "google_ads": AdPlatform.GOOGLE_ADS,
            "tiktok_ads": AdPlatform.TIKTOK_ADS,
        }
        platform = platform_map.get(platform_str, AdPlatform.META_ADS)

        campaign_name = f"AGT | {product.name[:40]} | Test"

        # Criar campanha local primeiro
        campaign = Campaign(
            name=campaign_name,
            platform=platform,
            objective=CampaignObjective.CONVERSIONS,
            status=CampaignStatus.TESTING,
            product_id=product.id,
            daily_budget=Decimal(str(daily_budget)),
            campaign_config=strategy,
        )
        self.db.add(campaign)
        await self.db.flush()

        # Criar na plataforma real
        external_id = await self._create_on_platform(platform, campaign_name, daily_budget, product)
        if external_id:
            campaign.external_id = external_id
            await self.db.flush()

        await self._persist_log(
            action="campaign_launched",
            message=f"Campanha '{campaign_name}' criada em {platform}",
            campaign_id=campaign.id,
            product_id=product.id,
            output_data={"external_id": external_id, "daily_budget": daily_budget},
        )
        return campaign

    async def _create_on_platform(
        self, platform: AdPlatform, name: str, daily_budget: float, product: Product
    ) -> str | None:
        try:
            if platform == AdPlatform.META_ADS:
                return await meta_ads_client.create_campaign(
                    name=name,
                    objective="OUTCOME_SALES",
                    daily_budget=daily_budget,
                )
            elif platform == AdPlatform.GOOGLE_ADS:
                budget_micros = int(daily_budget * 1_000_000)
                return await google_ads_client.create_campaign(name, budget_micros)
            elif platform == AdPlatform.TIKTOK_ADS:
                return await tiktok_ads_client.create_campaign(
                    name=name,
                    objective="CONVERSIONS",
                    budget=daily_budget,
                )
        except Exception as e:
            self.log.error("platform_campaign_creation_error", platform=platform, error=str(e))
            return None
