"""Integração com a API da Hotmart."""
import httpx
import structlog
from typing import Any
from config.settings import settings

logger = structlog.get_logger(__name__)

HOTMART_API = "https://developers.hotmart.com"
HOTMART_AUTH = "https://api-sec-vlc.hotmart.com"


class HotmartClient:
    def __init__(self):
        self._token: str | None = None
        self._http = httpx.AsyncClient(timeout=30.0)

    async def _get_token(self) -> str:
        """Obtém token OAuth da Hotmart."""
        if self._token:
            return self._token

        response = await self._http.post(
            f"{HOTMART_AUTH}/security/oauth/token",
            params={
                "grant_type": "client_credentials",
                "client_id": settings.hotmart_client_id,
                "client_secret": settings.hotmart_client_secret,
            },
        )
        response.raise_for_status()
        self._token = response.json()["access_token"]
        return self._token

    async def _get(self, path: str, params: dict | None = None) -> Any:
        token = await self._get_token()
        response = await self._http.get(
            f"{HOTMART_API}{path}",
            params=params,
            headers={"Authorization": f"Bearer {token}"},
        )
        if response.status_code == 401:
            self._token = None
            token = await self._get_token()
            response = await self._http.get(
                f"{HOTMART_API}{path}",
                params=params,
                headers={"Authorization": f"Bearer {token}"},
            )
        response.raise_for_status()
        return response.json()

    async def list_marketplace_products(
        self, category: str | None = None, max_results: int = 50
    ) -> list[dict]:
        """Lista produtos disponíveis no marketplace para afiliação."""
        try:
            params: dict = {"rows": min(max_results, 50)}
            if category:
                params["category"] = category

            data = await self._get("/marketplace/api/v1/products", params)
            products = data.get("items", [])
            logger.info("hotmart_products_fetched", count=len(products))
            return products
        except Exception as e:
            logger.error("hotmart_list_error", error=str(e))
            return []

    async def get_product_details(self, product_id: str) -> dict | None:
        """Obtém detalhes completos de um produto."""
        try:
            data = await self._get(f"/marketplace/api/v1/products/{product_id}")
            return data
        except Exception as e:
            logger.error("hotmart_product_detail_error", product_id=product_id, error=str(e))
            return None

    async def get_affiliate_link(self, product_id: str) -> str | None:
        """Gera link de afiliado para um produto."""
        try:
            data = await self._get(f"/payments/api/v1/affiliates/link/{product_id}")
            return data.get("affiliate_link")
        except Exception as e:
            logger.error("hotmart_affiliate_link_error", product_id=product_id, error=str(e))
            return None

    async def get_promotional_materials(self, product_id: str) -> dict:
        """Obtém materiais promocionais fornecidos pelo produtor."""
        try:
            data = await self._get(f"/marketplace/api/v1/products/{product_id}/materials")
            return {
                "images": data.get("images", []),
                "videos": data.get("videos", []),
                "copies": data.get("copies", []),
                "banners": data.get("banners", []),
            }
        except Exception as e:
            logger.error("hotmart_materials_error", product_id=product_id, error=str(e))
            return {"images": [], "videos": [], "copies": [], "banners": []}

    async def get_sales_report(self, start_date: str, end_date: str) -> list[dict]:
        """Obtém relatório de vendas/comissões."""
        try:
            data = await self._get(
                "/payments/api/v1/sales/summary",
                params={"start_date": start_date, "end_date": end_date},
            )
            return data.get("items", [])
        except Exception as e:
            logger.error("hotmart_sales_report_error", error=str(e))
            return []

    async def close(self):
        await self._http.aclose()


hotmart_client = HotmartClient()
