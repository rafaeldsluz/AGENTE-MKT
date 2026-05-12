"""Agente Espião de Anúncios — coleta e analisa padrões de anúncios vencedores."""
import httpx
from bs4 import BeautifulSoup
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from agents.base_agent import BaseAgent
from models.agent_log import AgentName
from models.metrics import AdSpyData
from models.product import Product, ProductStatus
from integrations.claude_client import ask_claude_json

SYSTEM_PROMPT = """Você é um especialista em análise de anúncios digitais e copywriting persuasivo.
Analise anúncios coletados e identifique padrões de sucesso: estrutura de copy, tipo de promessa,
gatilhos emocionais, formato do criativo e elementos que indicam alto desempenho."""


class AdSpyAgent(BaseAgent):
    name = AgentName.AD_SPY

    async def _execute(self) -> dict:
        self.log.info("ad_spy_start")

        # Buscar produtos aprovados para coletar inteligência de anúncios
        result = await self.db.execute(
            select(Product).where(Product.status == ProductStatus.APPROVED).limit(5)
        )
        products = result.scalars().all()

        collected = 0
        patterns = []

        for product in products:
            ads = await self._collect_facebook_library_ads(product.name, product.niche)
            if ads:
                analysis = await self._analyze_ad_patterns(ads, product.name)
                await self._save_ad_data(ads, analysis, product.niche)
                patterns.append(analysis.get("top_patterns", []))
                collected += len(ads)

        # Síntese de padrões universais
        if patterns:
            await self._synthesize_patterns(patterns)

        result_data = {"ads_collected": collected}
        self.log.info("ad_spy_complete", **result_data)
        return result_data

    async def _collect_facebook_library_ads(self, product_name: str, niche: str | None) -> list[dict]:
        """Coleta anúncios da Meta Ad Library (pública, sem autenticação)."""
        ads = []
        try:
            keywords = [product_name, niche or ""] if niche else [product_name]
            async with httpx.AsyncClient(timeout=20.0) as client:
                for kw in keywords[:2]:
                    r = await client.get(
                        "https://www.facebook.com/ads/library/",
                        params={
                            "active_status": "active",
                            "ad_type": "all",
                            "country": "BR",
                            "q": kw,
                            "search_type": "keyword_unordered",
                        },
                        headers={"User-Agent": "Mozilla/5.0 (compatible; AgentMKT/1.0)"},
                    )
                    if r.status_code == 200:
                        soup = BeautifulSoup(r.text, "lxml")
                        # Extrai dados de anúncios (estrutura pública)
                        ad_cards = soup.select('[data-testid="ad-card"]') or soup.select(".card")
                        for card in ad_cards[:10]:
                            text = card.get_text(separator=" ", strip=True)
                            if len(text) > 20:
                                ads.append({
                                    "platform": "meta",
                                    "keyword": kw,
                                    "ad_text": text[:500],
                                    "source": "facebook_ad_library",
                                })
        except Exception as e:
            self.log.warning("ad_spy_collection_error", error=str(e))

        # Fallback: dados de padrões de anúncios conhecidos para o nicho
        if not ads:
            ads = self._get_seed_patterns(niche or product_name)

        return ads

    def _get_seed_patterns(self, niche: str) -> list[dict]:
        """Retorna padrões sementes baseados em conhecimento do domínio."""
        return [
            {
                "platform": "meta",
                "keyword": niche,
                "ad_text": f"Você também sofre com {niche}? Descubra o método que já ajudou mais de 10.000 pessoas...",
                "source": "seed_pattern",
            },
            {
                "platform": "meta",
                "keyword": niche,
                "ad_text": f"[REVELADO] O segredo que os especialistas em {niche} não querem que você saiba...",
                "source": "seed_pattern",
            },
        ]

    async def _analyze_ad_patterns(self, ads: list[dict], product_name: str) -> dict:
        user_msg = f"""
Analise esses anúncios relacionados ao produto/nicho "{product_name}" e identifique padrões de sucesso:

ANÚNCIOS:
{ads}

Retorne JSON:
{{
  "top_patterns": [
    {{
      "pattern_name": "nome do padrão",
      "structure": "estrutura do copy",
      "promise_type": "tipo de promessa (transformação/problema-solução/curiosidade/prova social)",
      "emotional_trigger": "gatilho emocional principal",
      "hook_formula": "fórmula do hook",
      "example_hooks": ["exemplo 1", "exemplo 2"],
      "effectiveness_score": 0-10,
      "why_it_works": "explicação"
    }}
  ],
  "recommended_cta": "melhor CTA para esse nicho",
  "tone_of_voice": "tom de voz recomendado",
  "avoid_these": ["elemento a evitar 1"]
}}
"""
        data, tokens = await ask_claude_json(SYSTEM_PROMPT, user_msg, max_tokens=2048)
        await self._persist_log(
            action="ad_pattern_analysis",
            message=f"Analisou {len(ads)} anúncios para {product_name[:40]}",
            tokens_used=tokens,
            output_data=data,
        )
        return data

    async def _save_ad_data(self, ads: list[dict], analysis: dict, niche: str | None):
        for ad in ads:
            record = AdSpyData(
                platform=ad.get("platform", "meta"),
                niche=niche,
                description=ad.get("ad_text"),
                patterns_extracted=analysis.get("top_patterns", []),
                performance_signals={"source": ad.get("source")},
            )
            self.db.add(record)
        await self.db.flush()

    async def _synthesize_patterns(self, all_patterns: list):
        """Consolida os melhores padrões de todos os produtos analisados."""
        flat = [p for sublist in all_patterns for p in sublist]
        if flat:
            self.log.info("ad_spy_patterns_synthesized", count=len(flat))
