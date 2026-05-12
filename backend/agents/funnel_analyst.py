"""Agente Analista de Funil de Vendas — avalia a qualidade das páginas de vendas."""
import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agents.base_agent import BaseAgent
from models.agent_log import AgentName
from models.product import Product, ProductStatus
from integrations.claude_client import ask_claude_json

SYSTEM_PROMPT = """Você é um especialista em funis de vendas e copywriting de alta conversão.
Analise páginas de vendas e avalie seu potencial de conversão com critérios objetivos e mensuráveis.
Seja rigoroso — apenas páginas com estrutura sólida merecem score alto."""


class FunnelAnalystAgent(BaseAgent):
    name = AgentName.FUNNEL_ANALYST

    async def _execute(self) -> dict:
        # Buscar produtos pendentes de análise
        result = await self.db.execute(
            select(Product).where(Product.status == ProductStatus.PENDING_ANALYSIS).limit(10)
        )
        products = result.scalars().all()

        analyzed = 0
        approved = 0

        for product in products:
            if not product.sales_page_url:
                continue

            page_content = await self._scrape_page(product.sales_page_url)
            if not page_content:
                continue

            score_data = await self._analyze_funnel(product.name, page_content)
            await self._update_product(product, score_data)
            analyzed += 1
            if score_data.get("overall_score", 0) >= 60:
                approved += 1

        result_data = {"analyzed": analyzed, "approved": approved}
        self.log.info("funnel_analyst_complete", **result_data)
        return result_data

    async def _scrape_page(self, url: str) -> str:
        """Extrai texto relevante da página de vendas."""
        try:
            async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
                headers = {"User-Agent": "Mozilla/5.0 (compatible; AgentMKT/1.0)"}
                r = await client.get(url, headers=headers)
                r.raise_for_status()
                soup = BeautifulSoup(r.text, "lxml")

                # Remove scripts, estilos e navegação
                for tag in soup(["script", "style", "nav", "footer", "header"]):
                    tag.decompose()

                # Extrai texto relevante (limitado a 3000 chars para economizar tokens)
                text = " ".join(soup.get_text(separator=" ").split())
                return text[:3000]
        except Exception as e:
            self.log.warning("scrape_error", url=url, error=str(e))
            return ""

    async def _analyze_funnel(self, product_name: str, page_content: str) -> dict:
        user_msg = f"""
Analise a página de vendas do produto "{product_name}" e avalie:

CONTEÚDO DA PÁGINA:
{page_content}

Retorne JSON:
{{
  "overall_score": 0-100,
  "has_vsl": true/false,
  "has_social_proof": true/false,
  "has_guarantee": true/false,
  "headline_strength": 0-10,
  "offer_clarity": 0-10,
  "urgency_elements": 0-10,
  "proof_elements": 0-10,
  "cta_strength": 0-10,
  "main_promise": "qual é a promessa central",
  "target_audience": "quem é o público-alvo",
  "pain_points_addressed": ["dor1", "dor2"],
  "emotional_triggers": ["gatilho1", "gatilho2"],
  "recommended_hooks": ["gancho para anúncio 1", "gancho para anúncio 2"],
  "weaknesses": ["fraqueza1"],
  "should_promote": true/false,
  "reasoning": "justificativa da avaliação"
}}
"""
        data, tokens = await ask_claude_json(SYSTEM_PROMPT, user_msg, max_tokens=2048)
        await self._persist_log(
            action="funnel_analysis",
            message=f"Análise de funil para {product_name[:50]}",
            tokens_used=tokens,
            output_data=data,
        )
        return data

    async def _update_product(self, product: Product, score_data: dict):
        product.funnel_score = score_data.get("overall_score", 0)
        product.has_vsl = score_data.get("has_vsl", False)
        product.has_social_proof = score_data.get("has_social_proof", False)
        product.has_guarantee = score_data.get("has_guarantee", False)
        product.page_analysis = score_data

        # Score geral combina análise de funil + potencial de mercado
        product.overall_score = (
            (product.funnel_score or 0) * 0.6
            + (product.market_potential_score or 50) * 0.4
        )

        if score_data.get("should_promote") and product.overall_score >= 55:
            product.status = ProductStatus.APPROVED
        else:
            product.status = ProductStatus.REJECTED

        await self.db.flush()
