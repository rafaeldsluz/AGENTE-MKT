"""Motor de Aprendizado Contínuo — extrai insights de campanhas históricas."""
import structlog
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.campaign import Campaign, CampaignStatus
from models.metrics import DailyMetric
from models.creative import Creative
from models.agent_log import LearningInsight
from integrations.claude_client import ask_claude_json

logger = structlog.get_logger(__name__)

SYSTEM_PROMPT = """Você é um especialista em análise de dados de marketing digital.
Identifique padrões actionáveis que expliquem por que certas campanhas performam melhor que outras.
Foco em insights práticos que possam ser aplicados diretamente nas próximas campanhas."""


class LearningEngine:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def run_analysis(self) -> dict:
        """Executa ciclo completo de análise e geração de insights."""
        logger.info("learning_engine_start")

        # Coletar dados históricos
        campaign_data = await self._aggregate_campaign_performance()
        creative_data = await self._aggregate_creative_performance()

        if not campaign_data:
            return {"insights_generated": 0}

        # Gerar insights via IA
        insights = await self._generate_insights(campaign_data, creative_data)

        # Persistir insights
        saved = await self._save_insights(insights)

        result = {"insights_generated": len(saved)}
        logger.info("learning_engine_complete", **result)
        return result

    async def _aggregate_campaign_performance(self) -> list[dict]:
        """Agrega dados de desempenho de todas as campanhas para análise."""
        result = await self.db.execute(
            select(
                Campaign.platform,
                Campaign.status,
                Campaign.is_winner,
                Campaign.roas,
                Campaign.ctr,
                Campaign.cpa,
                Campaign.total_spend,
                Campaign.revenue,
                Campaign.conversions,
                Campaign.campaign_config,
            ).limit(100)
        )
        rows = result.all()
        return [
            {
                "platform": str(r.platform),
                "status": str(r.status),
                "is_winner": r.is_winner,
                "roas": float(r.roas or 0),
                "ctr": float(r.ctr or 0),
                "cpa": float(r.cpa or 0),
                "spend": float(r.total_spend or 0),
                "revenue": float(r.revenue or 0),
                "conversions": r.conversions or 0,
                "config": r.campaign_config,
            }
            for r in rows
        ]

    async def _aggregate_creative_performance(self) -> list[dict]:
        """Agrega dados de performance de criativos."""
        result = await self.db.execute(
            select(
                Creative.creative_type,
                Creative.is_from_producer,
                Creative.is_ai_generated,
                Creative.tags,
                Creative.performance_data,
            ).limit(100)
        )
        rows = result.all()
        return [
            {
                "type": str(r.creative_type),
                "from_producer": r.is_from_producer,
                "ai_generated": r.is_ai_generated,
                "tags": r.tags or [],
                "performance": r.performance_data or {},
            }
            for r in rows
        ]

    async def _generate_insights(
        self, campaign_data: list, creative_data: list
    ) -> list[dict]:
        user_msg = f"""
Analise os dados de desempenho de campanhas e criativos abaixo e identifique padrões vencedores:

DADOS DE CAMPANHAS ({len(campaign_data)} registros):
{campaign_data[:20]}

DADOS DE CRIATIVOS ({len(creative_data)} registros):
{creative_data[:20]}

Identifique os 5 insights mais importantes e actionáveis.

Retorne JSON:
{{
  "insights": [
    {{
      "type": "creative_pattern|audience_pattern|product_pattern|timing_pattern|platform_pattern",
      "title": "título do insight",
      "description": "descrição detalhada",
      "confidence": 0.0-1.0,
      "impact_score": 0.0-1.0,
      "recommendation": "ação específica a tomar",
      "applicable_niches": ["nicho1"],
      "applicable_platforms": ["meta_ads"],
      "supporting_evidence": "evidência nos dados"
    }}
  ]
}}
"""
        data, _ = await ask_claude_json(SYSTEM_PROMPT, user_msg, max_tokens=3000)
        return data.get("insights", [])

    async def _save_insights(self, insights: list[dict]) -> list[LearningInsight]:
        saved = []
        for i in insights:
            insight = LearningInsight(
                insight_type=i.get("type", "general"),
                title=i.get("title", ""),
                description=i.get("description", ""),
                confidence=float(i.get("confidence", 0.5)),
                impact_score=float(i.get("impact_score", 0.5)),
                supporting_data={"evidence": i.get("supporting_evidence"), "recommendation": i.get("recommendation")},
                applicable_niches=i.get("applicable_niches", []),
                applicable_platforms=i.get("applicable_platforms", []),
            )
            self.db.add(insight)
            saved.append(insight)
        await self.db.flush()
        return saved

    async def get_active_insights(self) -> list[LearningInsight]:
        """Retorna insights ativos para uso pelos agentes."""
        result = await self.db.execute(
            select(LearningInsight)
            .where(LearningInsight.is_active == True)
            .order_by(LearningInsight.impact_score.desc())
            .limit(20)
        )
        return list(result.scalars().all())
