"""Agente Detector de Tendências — identifica oportunidades de mercado emergentes."""
import httpx
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from agents.base_agent import BaseAgent
from models.agent_log import AgentName
from models.metrics import TrendData
from integrations.claude_client import ask_claude_json

logger = structlog.get_logger(__name__)

SYSTEM_PROMPT = """Você é um especialista em análise de tendências de mercado digital brasileiro.
Sua função é identificar nichos e produtos em ascensão que têm potencial de alta conversão em
campanhas de marketing de afiliados. Analise os dados fornecidos e identifique as melhores
oportunidades, considerando volume de busca, crescimento recente, competição e potencial de monetização."""


class TrendDetectorAgent(BaseAgent):
    name = AgentName.TREND_DETECTOR

    async def _execute(self) -> dict:
        self.log.info("trend_detector_start")

        # 1. Coletar dados de tendências de múltiplas fontes
        google_trends = await self._fetch_google_trends()
        social_trends = await self._fetch_social_trends()

        # 2. Usar Claude para analisar e priorizar tendências
        analysis = await self._analyze_with_ai(google_trends, social_trends)

        # 3. Persistir tendências identificadas
        saved = await self._save_trends(analysis.get("trends", []))

        result = {"trends_identified": len(saved), "top_niches": analysis.get("top_niches", [])}
        self.log.info("trend_detector_complete", **result)
        return result

    async def _fetch_google_trends(self) -> list[dict]:
        """Busca dados de interesse via Google Trends (pytrends ou API)."""
        seed_keywords = [
            "emagrecimento rápido",
            "ganhar dinheiro online",
            "curso de inglês",
            "investimento renda extra",
            "ansiedade tratamento natural",
            "cabelo crescer rápido",
            "relacionamento amoroso",
            "fitness em casa",
        ]
        trends = []
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                for kw in seed_keywords:
                    # Google Trends unofficial endpoint
                    r = await client.get(
                        "https://trends.google.com/trends/api/explore",
                        params={
                            "hl": "pt-BR",
                            "tz": -180,
                            "req": f'{{"comparisonItem":[{{"keyword":"{kw}","geo":"BR","time":"today 3-m"}}],"category":0,"property":""}}',
                        },
                    )
                    # Nota: resposta requer parsing específico do Google Trends
                    trends.append({"keyword": kw, "source": "google_trends"})
        except Exception as e:
            logger.warning("google_trends_fetch_error", error=str(e))

        return trends or [{"keyword": kw, "source": "seed"} for kw in seed_keywords]

    async def _fetch_social_trends(self) -> list[dict]:
        """Identifica tendências via análise de redes sociais."""
        # Simulação de análise de hashtags/conteúdos em alta
        # Em produção: integrar com APIs do TikTok Creative Center, Meta Trends
        return [
            {"platform": "tiktok", "trend": "transformação corporal 30 dias", "growth": 145},
            {"platform": "instagram", "trend": "renda extra home office", "growth": 89},
            {"platform": "youtube", "trend": "curso gratuito certificado", "growth": 67},
        ]

    async def _analyze_with_ai(self, google_trends: list, social_trends: list) -> dict:
        user_msg = f"""
Analise as seguintes tendências e identifique os 5 melhores nichos para marketing de afiliados no Brasil:

TENDÊNCIAS GOOGLE:
{google_trends}

TENDÊNCIAS SOCIAIS:
{social_trends}

Retorne um JSON com:
{{
  "trends": [
    {{
      "keyword": "palavra-chave principal",
      "niche": "nome do nicho",
      "trend_score": 0-100,
      "growth_rate": porcentagem,
      "monetization_potential": "alto/médio/baixo",
      "competition_level": "alto/médio/baixo",
      "recommended_products": ["tipo de produto ideal"],
      "reasoning": "justificativa"
    }}
  ],
  "top_niches": ["nicho1", "nicho2", "nicho3"]
}}
"""
        data, tokens = await ask_claude_json(SYSTEM_PROMPT, user_msg)
        await self._persist_log(
            action="ai_trend_analysis",
            message=f"Claude analisou {len(google_trends)} tendências",
            tokens_used=tokens,
            output_data=data,
        )
        return data

    async def _save_trends(self, trends: list[dict]) -> list[TrendData]:
        saved = []
        for t in trends:
            trend = TrendData(
                keyword=t.get("keyword", ""),
                niche=t.get("niche"),
                source="multi_source",
                trend_score=float(t.get("trend_score", 50)),
                growth_rate=float(t.get("growth_rate", 0)),
                related_keywords=t.get("recommended_products", []),
                raw_data=t,
            )
            self.db.add(trend)
            saved.append(trend)
        await self.db.flush()
        return saved
