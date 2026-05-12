"""Integração com TikTok Ads API."""
import httpx
import hashlib
import json
import structlog
from config.settings import settings

logger = structlog.get_logger(__name__)

TIKTOK_API = "https://business-api.tiktok.com/open_api/v1.3"


class TikTokAdsClient:
    def __init__(self):
        self._http = httpx.AsyncClient(timeout=30.0)
        self._token = settings.tiktok_access_token
        self._advertiser_id = settings.tiktok_advertiser_id

    def _headers(self) -> dict:
        return {
            "Access-Token": self._token,
            "Content-Type": "application/json",
        }

    async def _get(self, path: str, params: dict | None = None) -> dict:
        p = {"advertiser_id": self._advertiser_id}
        if params:
            p.update(params)
        r = await self._http.get(f"{TIKTOK_API}{path}", params=p, headers=self._headers())
        r.raise_for_status()
        data = r.json()
        if data.get("code") != 0:
            raise ValueError(f"TikTok API error: {data.get('message')}")
        return data.get("data", {})

    async def _post(self, path: str, body: dict) -> dict:
        r = await self._http.post(
            f"{TIKTOK_API}{path}",
            json={**body, "advertiser_id": self._advertiser_id},
            headers=self._headers(),
        )
        r.raise_for_status()
        data = r.json()
        if data.get("code") != 0:
            raise ValueError(f"TikTok API error: {data.get('message')}")
        return data.get("data", {})

    async def create_campaign(
        self,
        name: str,
        objective: str = "CONVERSIONS",
        budget_type: str = "DAILY",
        budget: float = 20.0,
    ) -> str | None:
        """Cria uma campanha. Retorna campaign_id."""
        try:
            data = await self._post("/campaign/create/", {
                "campaign_name": name,
                "objective_type": objective,
                "budget_mode": budget_type,
                "budget": budget,
                "operation_status": "DISABLE",
            })
            campaign_id = data.get("campaign_id")
            logger.info("tiktok_campaign_created", campaign_id=campaign_id)
            return campaign_id
        except Exception as e:
            logger.error("tiktok_create_campaign_error", error=str(e))
            return None

    async def create_ad_group(
        self,
        campaign_id: str,
        name: str,
        budget: float,
        targeting: dict,
        placements: list | None = None,
    ) -> str | None:
        """Cria ad group (conjunto de anúncios)."""
        try:
            body = {
                "campaign_id": campaign_id,
                "adgroup_name": name,
                "budget": budget,
                "budget_mode": "DAILY",
                "placement_type": "PLACEMENT_TYPE_NORMAL",
                "placements": placements or ["PLACEMENT_TIKTOK"],
                "operation_status": "DISABLE",
                "location_ids": targeting.get("location_ids", ["BR"]),
                "age_groups": targeting.get("age_groups", ["AGE_18_24", "AGE_25_34"]),
                "gender": targeting.get("gender", "GENDER_UNLIMITED"),
                "interest_keyword_ids": targeting.get("interest_keyword_ids", []),
                "optimization_goal": "CONVERT",
                "billing_event": "OCPM",
            }
            data = await self._post("/adgroup/create/", body)
            adgroup_id = data.get("adgroup_id")
            logger.info("tiktok_adgroup_created", adgroup_id=adgroup_id)
            return adgroup_id
        except Exception as e:
            logger.error("tiktok_create_adgroup_error", error=str(e))
            return None

    async def upload_video(self, video_path: str) -> str | None:
        """Faz upload de vídeo para a biblioteca de mídia."""
        try:
            with open(video_path, "rb") as f:
                files = {"video_file": f}
                r = await self._http.post(
                    f"{TIKTOK_API}/file/video/ad/upload/",
                    headers={"Access-Token": self._token},
                    data={"advertiser_id": self._advertiser_id},
                    files=files,
                )
            r.raise_for_status()
            data = r.json().get("data", {})
            video_id = data.get("video_id")
            logger.info("tiktok_video_uploaded", video_id=video_id)
            return video_id
        except Exception as e:
            logger.error("tiktok_upload_video_error", error=str(e))
            return None

    async def create_ad(
        self,
        adgroup_id: str,
        name: str,
        video_id: str,
        ad_text: str,
        landing_page_url: str,
        cta_type: str = "LEARN_MORE",
    ) -> str | None:
        """Cria um anúncio (criativo + cópia)."""
        try:
            data = await self._post("/ad/create/", {
                "adgroup_id": adgroup_id,
                "creatives": [{
                    "ad_name": name,
                    "ad_format": "SINGLE_VIDEO",
                    "video_id": video_id,
                    "ad_text": ad_text[:100],
                    "call_to_action": cta_type,
                    "landing_page_url": landing_page_url,
                    "operation_status": "DISABLE",
                }],
            })
            ad_ids = data.get("ad_ids", [])
            ad_id = ad_ids[0] if ad_ids else None
            logger.info("tiktok_ad_created", ad_id=ad_id)
            return ad_id
        except Exception as e:
            logger.error("tiktok_create_ad_error", error=str(e))
            return None

    async def get_campaign_report(
        self, campaign_id: str, start_date: str, end_date: str
    ) -> dict:
        """Busca relatório de métricas de uma campanha."""
        try:
            data = await self._get("/report/integrated/get/", {
                "report_type": "BASIC",
                "dimensions": json.dumps(["campaign_id"]),
                "metrics": json.dumps(["impressions", "clicks", "spend", "conversions", "ctr", "cpc", "conversion_rate"]),
                "filters": json.dumps([{"field_name": "campaign_id", "filter_type": "IN", "filter_value": json.dumps([campaign_id])}]),
                "start_date": start_date,
                "end_date": end_date,
            })
            rows = data.get("list", [])
            if not rows:
                return {}
            row = rows[0]
            metrics = row.get("metrics", {})
            return {
                "impressions": int(metrics.get("impressions", 0)),
                "clicks": int(metrics.get("clicks", 0)),
                "conversions": int(metrics.get("conversions", 0)),
                "spend": float(metrics.get("spend", 0)),
                "ctr": float(metrics.get("ctr", 0)),
                "cpc": float(metrics.get("cpc", 0)),
                "cvr": float(metrics.get("conversion_rate", 0)),
            }
        except Exception as e:
            logger.error("tiktok_report_error", campaign_id=campaign_id, error=str(e))
            return {}

    async def update_campaign_status(self, campaign_id: str, status: str) -> bool:
        """status: ENABLE | DISABLE"""
        try:
            await self._post("/campaign/status/update/", {
                "campaign_ids": [campaign_id],
                "operation_status": status,
            })
            return True
        except Exception as e:
            logger.error("tiktok_update_status_error", error=str(e))
            return False

    async def close(self):
        await self._http.aclose()


tiktok_ads_client = TikTokAdsClient()
