"""Agente Descobridor de Públicos — testa segmentações e identifica audiências rentáveis."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agents.base_agent import BaseAgent
from models.agent_log import AgentName
from models.product import Product, ProductStatus
from models.campaign import Campaign, AdGroup, CampaignStatus
from integrations.claude_client import ask_claude_json

SYSTEM_PROMPT = """Você é um especialista em segmentação de audiências para tráfego pago no mercado brasileiro.
Defina públicos estratégicos e distintos para testes A/B, cobrindo diferentes perfis de compradores.
Foque em segmentações que equilibrem volume e precisão para minimizar custo de aquisição."""


class AudienceDiscovererAgent(BaseAgent):
    name = AgentName.AUDIENCE_DISCOVERER

    async def _execute(self) -> dict:
        self.log.info("audience_discoverer_start")

        # Buscar campanhas ativas em fase de teste
        result = await self.db.execute(
            select(Campaign).where(Campaign.status == CampaignStatus.TESTING).limit(5)
        )
        campaigns = result.scalars().all()

        total_audiences = 0
        for campaign in campaigns:
            # Buscar produto vinculado
            product_result = await self.db.execute(
                select(Product).where(Product.id == campaign.product_id)
            )
            product = product_result.scalar_one_or_none()
            if not product:
                continue

            audiences = await self._define_test_audiences(product, campaign)
            await self._create_ad_groups(campaign, audiences)
            total_audiences += len(audiences)

        result_data = {"audiences_created": total_audiences}
        self.log.info("audience_discoverer_complete", **result_data)
        return result_data

    async def _define_test_audiences(
        self, product: Product, campaign: Campaign
    ) -> list[dict]:
        """Claude define audiências de teste baseadas no produto e padrões históricos."""
        page_analysis = product.page_analysis or {}

        user_msg = f"""
Produto: {product.name}
Nicho: {product.niche or product.category}
Público-alvo identificado: {page_analysis.get("target_audience", "adultos brasileiros")}
Dores que resolve: {page_analysis.get("pain_points_addressed", [])}
Plataforma de anúncio: {campaign.platform}

Defina 4 públicos DISTINTOS para testes A/B simultâneos nesta campanha.
Inclua: interesses, dados demográficos e justificativa.
Minimize sobreposição entre públicos.

Retorne JSON:
{{
  "audiences": [
    {{
      "name": "nome descritivo do público",
      "type": "interest|lookalike|broad|retargeting",
      "demographics": {{
        "age_min": 18,
        "age_max": 65,
        "gender": "all|male|female"
      }},
      "interests": ["interesse 1", "interesse 2"],
      "behaviors": ["comportamento 1"],
      "keywords": ["palavra-chave 1"],
      "estimated_size": "pequeno|médio|grande",
      "expected_cpa_range": "baixo|médio|alto",
      "targeting_config": {{}},
      "reasoning": "por que este público pode converter"
    }}
  ]
}}
"""
        data, tokens = await ask_claude_json(SYSTEM_PROMPT, user_msg, max_tokens=2048)
        await self._persist_log(
            action="audience_definition",
            message=f"Definiu públicos para campanha {campaign.name[:40]}",
            tokens_used=tokens,
            campaign_id=campaign.id,
            output_data=data,
        )
        return data.get("audiences", [])

    async def _create_ad_groups(self, campaign: Campaign, audiences: list[dict]):
        """Cria grupos de anúncios no banco para cada audiência de teste."""
        for audience in audiences:
            ad_group = AdGroup(
                campaign_id=campaign.id,
                name=f"{campaign.name} | {audience.get('name', 'Público')}",
                status="active",
                audience_type=audience.get("type"),
                targeting_config=audience.get("targeting_config", {}),
            )
            self.db.add(ad_group)
        await self.db.flush()
