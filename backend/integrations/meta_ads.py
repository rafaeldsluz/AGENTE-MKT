"""Integração com Meta (Facebook/Instagram) Ads API."""
import httpx
import structlog
from config.settings import settings

logger = structlog.get_logger(__name__)

META_API_VERSION = "v21.0"
META_BASE = f"https://graph.facebook.com/{META_API_VERSION}"


class MetaAdsClient:
    def __init__(self):
        self._http = httpx.AsyncClient(timeout=30.0)
        self._token = settings.meta_access_token
        self._account_id = settings.meta_ad_account_id

    def _params(self, extra: dict | None = None) -> dict:
        p = {"access_token": self._token}
        if extra:
            p.update(extra)
        return p

    async def _get(self, path: str, params: dict | None = None) -> dict:
        r = await self._http.get(f"{META_BASE}{path}", params=self._params(params))
        r.raise_for_status()
        return r.json()

    async def _post(self, path: str, data: dict) -> dict:
        r = await self._http.post(
            f"{META_BASE}{path}",
            data={**data, "access_token": self._token},
        )
        r.raise_for_status()
        return r.json()

    async def create_campaign(
        self,
        name: str,
        objective: str = "OUTCOME_SALES",
        daily_budget: float = 10.0,
        special_ad_categories: list | None = None,
    ) -> str | None:
        """Cria campanha. Retorna o campaign_id."""
        try:
            data = {
                "name": name,
                "objective": objective,
                "status": "PAUSED",
                "special_ad_categories": special_ad_categories or [],
            }
            result = await self._post(f"/{self._account_id}/campaigns", data)
            campaign_id = result.get("id")
            logger.info("meta_campaign_created", campaign_id=campaign_id)
            return campaign_id
        except Exception as e:
            logger.error("meta_create_campaign_error", error=str(e))
            return None

    async def create_ad_set(
        self,
        campaign_id: str,
        name: str,
        daily_budget_cents: int,
        targeting: dict,
        optimization_goal: str = "OFFSITE_CONVERSIONS",
        billing_event: str = "IMPRESSIONS",
    ) -> str | None:
        """Cria um conjunto de anúncios (ad set) com segmentação."""
        try:
            import json
            data = {
                "campaign_id": campaign_id,
                "name": name,
                "daily_budget": str(daily_budget_cents),
                "billing_event": billing_event,
                "optimization_goal": optimization_goal,
                "targeting": json.dumps(targeting),
                "status": "PAUSED",
            }
            result = await self._post(f"/{self._account_id}/adsets", data)
            ad_set_id = result.get("id")
            logger.info("meta_adset_created", ad_set_id=ad_set_id)
            return ad_set_id
        except Exception as e:
            logger.error("meta_create_adset_error", error=str(e))
            return None

    async def upload_image(self, image_path: str) -> str | None:
        """Faz upload de imagem e retorna o image_hash."""
        try:
            import aiofiles
            async with aiofiles.open(image_path, "rb") as f:
                content = await f.read()

            files = {"filename": (image_path, content, "image/jpeg")}
            r = await self._http.post(
                f"{META_BASE}/{self._account_id}/adimages",
                params={"access_token": self._token},
                files=files,
            )
            r.raise_for_status()
            images = r.json().get("images", {})
            for key, value in images.items():
                return value.get("hash")
            return None
        except Exception as e:
            logger.error("meta_upload_image_error", error=str(e))
            return None

    async def create_ad_creative(
        self,
        name: str,
        headline: str,
        body: str,
        link_url: str,
        image_hash: str | None = None,
        video_id: str | None = None,
        cta_type: str = "LEARN_MORE",
    ) -> str | None:
        """Cria um criativo para anúncio."""
        try:
            import json
            object_story_spec: dict = {
                "page_id": settings.meta_app_id,
                "link_data": {
                    "message": body,
                    "link": link_url,
                    "name": headline,
                    "call_to_action": {"type": cta_type},
                },
            }
            if image_hash:
                object_story_spec["link_data"]["image_hash"] = image_hash
            if video_id:
                object_story_spec["link_data"]["video_id"] = video_id

            data = {
                "name": name,
                "object_story_spec": json.dumps(object_story_spec),
            }
            result = await self._post(f"/{self._account_id}/adcreatives", data)
            creative_id = result.get("id")
            logger.info("meta_creative_created", creative_id=creative_id)
            return creative_id
        except Exception as e:
            logger.error("meta_create_creative_error", error=str(e))
            return None

    async def create_ad(
        self, ad_set_id: str, creative_id: str, name: str
    ) -> str | None:
        """Cria um anúncio dentro de um ad set."""
        try:
            import json
            data = {
                "name": name,
                "adset_id": ad_set_id,
                "creative": json.dumps({"creative_id": creative_id}),
                "status": "PAUSED",
            }
            result = await self._post(f"/{self._account_id}/ads", data)
            ad_id = result.get("id")
            logger.info("meta_ad_created", ad_id=ad_id)
            return ad_id
        except Exception as e:
            logger.error("meta_create_ad_error", error=str(e))
            return None

    async def get_campaign_insights(
        self,
        campaign_id: str,
        date_preset: str = "last_7d",
    ) -> dict:
        """Busca métricas de desempenho de uma campanha."""
        try:
            fields = "impressions,clicks,spend,actions,action_values,ctr,cpc"
            data = await self._get(
                f"/{campaign_id}/insights",
                {"fields": fields, "date_preset": date_preset},
            )
            records = data.get("data", [])
            if not records:
                return {}
            r = records[0]
            conversions = 0
            revenue = 0.0
            for action in r.get("actions", []):
                if action["action_type"] in ("purchase", "offsite_conversion.fb_pixel_purchase"):
                    conversions += int(action.get("value", 0))
            for av in r.get("action_values", []):
                if av["action_type"] in ("purchase", "offsite_conversion.fb_pixel_purchase"):
                    revenue += float(av.get("value", 0))
            spend = float(r.get("spend", 0))
            return {
                "impressions": int(r.get("impressions", 0)),
                "clicks": int(r.get("clicks", 0)),
                "conversions": conversions,
                "spend": spend,
                "revenue": revenue,
                "ctr": float(r.get("ctr", 0)),
                "cpc": float(r.get("cpc", 0)),
                "roas": revenue / spend if spend > 0 else 0,
            }
        except Exception as e:
            logger.error("meta_insights_error", campaign_id=campaign_id, error=str(e))
            return {}

    async def update_campaign_status(self, campaign_id: str, status: str) -> bool:
        """status: ACTIVE | PAUSED | DELETED"""
        try:
            r = await self._http.post(
                f"{META_BASE}/{campaign_id}",
                data={"status": status, "access_token": self._token},
            )
            r.raise_for_status()
            return True
        except Exception as e:
            logger.error("meta_update_status_error", error=str(e))
            return False

    async def update_ad_set_budget(self, ad_set_id: str, daily_budget_cents: int) -> bool:
        try:
            r = await self._http.post(
                f"{META_BASE}/{ad_set_id}",
                data={"daily_budget": str(daily_budget_cents), "access_token": self._token},
            )
            r.raise_for_status()
            return True
        except Exception as e:
            logger.error("meta_update_budget_error", error=str(e))
            return False

    async def close(self):
        await self._http.aclose()


meta_ads_client = MetaAdsClient()
