"""Integração com a API da Eduzz."""
import httpx
import structlog
from config.settings import settings

logger = structlog.get_logger(__name__)


class EduzzClient:
    def __init__(self):
        self._http = httpx.AsyncClient(timeout=30.0)
        self._base = settings.eduzz_base_url

    def _headers(self) -> dict:
        return {
            "PublicKey": settings.eduzz_public_key,
            "Apikey": settings.eduzz_api_key,
            "Content-Type": "application/json",
        }

    async def _get(self, path: str, params: dict | None = None):
        response = await self._http.get(
            f"{self._base}{path}",
            params=params,
            headers=self._headers(),
        )
        response.raise_for_status()
        return response.json()

    async def list_products(self, page: int = 1) -> list[dict]:
        """Lista produtos disponíveis para afiliação."""
        try:
            data = await self._get("/affiliate/getProducts", {"page": page})
            return data.get("data", [])
        except Exception as e:
            logger.error("eduzz_list_products_error", error=str(e))
            return []

    async def get_product_details(self, product_id: str) -> dict | None:
        try:
            data = await self._get(f"/sale/getProductContent", {"cont_id": product_id})
            return data.get("data")
        except Exception as e:
            logger.error("eduzz_product_detail_error", product_id=product_id, error=str(e))
            return None

    async def get_affiliate_link(self, product_id: str) -> str | None:
        """Gera link de afiliado."""
        try:
            data = await self._get("/affiliate/getAffiliateLink", {"prod_id": product_id})
            return data.get("data", {}).get("link")
        except Exception as e:
            logger.error("eduzz_affiliate_link_error", product_id=product_id, error=str(e))
            return None

    async def get_sales_report(self, start_date: str, end_date: str) -> list[dict]:
        try:
            data = await self._get(
                "/sale/getAll",
                {"start_date": start_date, "end_date": end_date},
            )
            return data.get("data", [])
        except Exception as e:
            logger.error("eduzz_sales_report_error", error=str(e))
            return []

    async def close(self):
        await self._http.aclose()


eduzz_client = EduzzClient()
