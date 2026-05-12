"""Agente Caçador de Produtos Campeões — seleciona os melhores produtos afiliados."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from agents.base_agent import BaseAgent
from models.agent_log import AgentName
from models.product import Product, ProductPlatform, ProductStatus
from models.metrics import TrendData
from integrations.hotmart import hotmart_client
from integrations.eduzz import eduzz_client
from integrations.claude_client import ask_claude_json

SYSTEM_PROMPT = """Você é um especialista em análise de produtos para marketing de afiliados no Brasil.
Avalie produtos com critérios objetivos: ticket médio, % de comissão, qualidade da oferta, demanda de mercado
e materiais disponíveis. Seja criterioso — apenas produtos com alto potencial devem passar."""


class ProductHunterAgent(BaseAgent):
    name = AgentName.PRODUCT_HUNTER

    async def _execute(self) -> dict:
        self.log.info("product_hunter_start")

        # 1. Buscar produtos nas plataformas afiliadas
        hotmart_prods = await self._fetch_hotmart_products()
        eduzz_prods = await self._fetch_eduzz_products()
        all_products = hotmart_prods + eduzz_prods

        if not all_products:
            return {"products_found": 0, "approved": 0}

        # 2. Avaliar com IA
        approved = await self._evaluate_products(all_products)

        # 3. Salvar produtos aprovados no banco
        saved = await self._save_products(approved)

        result = {
            "products_found": len(all_products),
            "approved": len(saved),
            "top_products": [p.name for p in saved[:3]],
        }
        self.log.info("product_hunter_complete", **result)
        return result

    async def _fetch_hotmart_products(self) -> list[dict]:
        products = []
        for category in ["HEALTH_AND_SPORTS", "BUSINESS", "FINANCES"]:
            items = await hotmart_client.list_marketplace_products(category=category, max_results=20)
            for p in items:
                products.append({
                    "platform": "hotmart",
                    "external_id": str(p.get("id", "")),
                    "name": p.get("name", ""),
                    "category": category,
                    "price": float(p.get("price", {}).get("value", 0)),
                    "commission_percent": float(p.get("commission", {}).get("value", 0)),
                    "sales_page_url": p.get("links", {}).get("producerSalesPage", ""),
                    "raw": p,
                })
        return products

    async def _fetch_eduzz_products(self) -> list[dict]:
        items = await eduzz_client.list_products()
        products = []
        for p in items:
            products.append({
                "platform": "eduzz",
                "external_id": str(p.get("cont_id", "")),
                "name": p.get("cont_title", ""),
                "category": p.get("cont_category", ""),
                "price": float(p.get("cont_price", 0)),
                "commission_percent": float(p.get("cont_affil_commission", 0)),
                "sales_page_url": p.get("cont_link", ""),
                "raw": p,
            })
        return products

    async def _evaluate_products(self, products: list[dict]) -> list[dict]:
        """Claude avalia os produtos e retorna apenas os mais promissores."""
        # Enviar em lotes de 10 para não exceder context window
        approved = []
        for i in range(0, len(products), 10):
            batch = products[i:i+10]
            simplified = [{
                "id": p["external_id"],
                "platform": p["platform"],
                "name": p["name"],
                "price": p["price"],
                "commission_percent": p["commission_percent"],
                "category": p["category"],
                "has_sales_page": bool(p["sales_page_url"]),
            } for p in batch]

            result, tokens = await ask_claude_json(
                SYSTEM_PROMPT,
                f"""Avalie esses produtos para marketing de afiliados no Brasil e selecione apenas os com score >= 65:

{simplified}

Retorne JSON:
{{
  "approved": [
    {{
      "id": "external_id",
      "platform": "hotmart|eduzz",
      "score": 0-100,
      "reasoning": "justificativa",
      "strengths": ["ponto forte 1"],
      "risks": ["risco 1"]
    }}
  ]
}}""",
            )

            approved_ids = {a["id"]: a for a in result.get("approved", [])}
            for p in batch:
                if p["external_id"] in approved_ids:
                    p["ai_evaluation"] = approved_ids[p["external_id"]]
                    approved.append(p)

            await self._persist_log(
                action="ai_product_evaluation",
                message=f"Lote {i//10+1}: {len(approved_ids)} de {len(batch)} aprovados",
                tokens_used=tokens,
            )

        return approved

    async def _save_products(self, products: list[dict]) -> list[Product]:
        saved = []
        for p in products:
            # Verifica se já existe
            result = await self.db.execute(
                select(Product).where(
                    Product.external_id == p["external_id"],
                    Product.platform == p["platform"],
                )
            )
            existing = result.scalar_one_or_none()
            if existing:
                continue

            score = p.get("ai_evaluation", {}).get("score", 0)
            product = Product(
                external_id=p["external_id"],
                platform=ProductPlatform(p["platform"]),
                name=p["name"],
                category=p.get("category"),
                price=p.get("price"),
                commission_percent=p.get("commission_percent"),
                commission_value=(p.get("price", 0) * p.get("commission_percent", 0) / 100) if p.get("price") else None,
                sales_page_url=p.get("sales_page_url"),
                overall_score=score,
                market_potential_score=score,
                status=ProductStatus.PENDING_ANALYSIS,
                page_analysis=p.get("ai_evaluation"),
            )
            self.db.add(product)
            saved.append(product)

        await self.db.flush()
        return saved
