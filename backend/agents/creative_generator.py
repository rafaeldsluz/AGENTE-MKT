"""Agente Criativo de Marketing — gera e adapta criativos para campanhas."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agents.base_agent import BaseAgent
from models.agent_log import AgentName
from models.product import Product, ProductStatus
from models.creative import Creative, CreativeType, CreativeStatus
from models.metrics import AdSpyData
from integrations.hotmart import hotmart_client
from integrations.claude_client import ask_claude_json

SYSTEM_PROMPT = """Você é um redator de anúncios digitais sênior especializado no mercado brasileiro.
Crie copys persuasivos e hooks poderosos que gerem cliques e conversões. Use linguagem direta, emocional
e orientada ao benefício. Adapte o tom ao nicho e ao público-alvo. Siga as melhores práticas de
copywriting para tráfego pago: headline chamativa, hook forte, prova social, CTA claro."""


class CreativeGeneratorAgent(BaseAgent):
    name = AgentName.CREATIVE_GENERATOR

    async def _execute(self) -> dict:
        self.log.info("creative_generator_start")

        # Produtos aprovados que ainda não têm criativos suficientes
        result = await self.db.execute(
            select(Product).where(Product.status == ProductStatus.APPROVED).limit(5)
        )
        products = result.scalars().all()

        # Buscar padrões de anúncios identificados pelo ad spy
        spy_result = await self.db.execute(select(AdSpyData).limit(20))
        spy_data = spy_result.scalars().all()

        total_created = 0
        for product in products:
            # 1. Verificar materiais do produtor primeiro
            materials = await self._get_producer_materials(product)

            # 2. Gerar variações de copy
            copies = await self._generate_copies(product, spy_data, materials)

            # 3. Salvar criativos
            created = await self._save_creatives(product, copies, materials)
            total_created += created

        result_data = {"creatives_generated": total_created}
        self.log.info("creative_generator_complete", **result_data)
        return result_data

    async def _get_producer_materials(self, product: Product) -> dict:
        """Busca materiais promocionais fornecidos pelo produtor."""
        materials = product.promotional_materials or {}
        if not materials and product.platform == "hotmart":
            materials = await hotmart_client.get_promotional_materials(product.external_id)
            product.promotional_materials = materials
            await self.db.flush()
        return materials

    async def _generate_copies(
        self, product: Product, spy_data: list, materials: dict
    ) -> list[dict]:
        """Claude gera múltiplas variações de copy para teste A/B."""
        producer_copies = materials.get("copies", [])
        page_analysis = product.page_analysis or {}
        patterns = [d.patterns_extracted for d in spy_data[:5] if d.patterns_extracted]

        user_msg = f"""
Produto: {product.name}
Promessa principal: {page_analysis.get("main_promise", "não identificada")}
Público-alvo: {page_analysis.get("target_audience", "adultos brasileiros")}
Dores que resolve: {page_analysis.get("pain_points_addressed", [])}
Gatilhos emocionais: {page_analysis.get("emotional_triggers", [])}
Copies do produtor disponíveis: {len(producer_copies)} peças
Padrões de anúncios vencedores: {patterns[:2]}

Crie 5 variações de anúncio para Facebook/Instagram para este produto afiliado.
Cada variação deve usar uma abordagem diferente (transformação, curiosidade, prova social, urgência, dor).
Link de afiliado: {product.affiliate_link or "[LINK_AFILIADO]"}

Retorne JSON:
{{
  "creatives": [
    {{
      "variation": "A",
      "approach": "transformação|curiosidade|prova_social|urgência|dor",
      "headline": "título chamativo (até 40 chars)",
      "hook": "primeira linha que para o scroll (até 125 chars)",
      "body": "corpo do anúncio persuasivo (até 500 chars)",
      "cta": "chamada para ação",
      "target_emotion": "emoção alvo",
      "notes": "observações para o designer"
    }}
  ],
  "recommended_images": ["descrição de imagem ideal 1", "descrição de imagem ideal 2"],
  "video_hooks": ["hook de vídeo 1 (primeiros 3 segundos)", "hook de vídeo 2"]
}}
"""
        data, tokens = await ask_claude_json(SYSTEM_PROMPT, user_msg, max_tokens=3000)
        await self._persist_log(
            action="creative_generation",
            message=f"Gerou criativos para {product.name[:40]}",
            tokens_used=tokens,
            product_id=product.id,
        )
        return data.get("creatives", [])

    async def _save_creatives(
        self, product: Product, copies: list[dict], materials: dict
    ) -> int:
        saved = 0

        # Salvar copies gerados por IA
        for copy in copies:
            creative = Creative(
                product_id=product.id,
                creative_type=CreativeType.TEXT,
                status=CreativeStatus.READY,
                headline=copy.get("headline"),
                hook=copy.get("hook"),
                body_copy=copy.get("body"),
                cta=copy.get("cta"),
                description=f"Abordagem: {copy.get('approach')} | Emoção: {copy.get('target_emotion')}",
                is_from_producer=False,
                is_ai_generated=True,
                variation_notes=copy.get("notes"),
                tags=[copy.get("approach"), "ai_generated"],
            )
            self.db.add(creative)
            saved += 1

        # Salvar materiais do produtor (se disponíveis)
        for img_url in materials.get("images", [])[:3]:
            creative = Creative(
                product_id=product.id,
                creative_type=CreativeType.IMAGE,
                status=CreativeStatus.READY,
                file_url=img_url,
                is_from_producer=True,
                is_ai_generated=False,
                tags=["producer_material", "image"],
            )
            self.db.add(creative)
            saved += 1

        await self.db.flush()
        return saved
