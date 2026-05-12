"""Integração com Google Ads API."""
import structlog
from typing import Any
from config.settings import settings

logger = structlog.get_logger(__name__)


class GoogleAdsClient:
    """
    Wrapper sobre o SDK oficial google-ads-python.
    Documentação: https://developers.google.com/google-ads/api/docs/client-libs/python
    """

    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client
        try:
            from google.ads.googleads.client import GoogleAdsClient as GAClient
            self._client = GAClient.load_from_dict({
                "developer_token": settings.google_ads_developer_token,
                "client_id": settings.google_ads_client_id,
                "client_secret": settings.google_ads_client_secret,
                "refresh_token": settings.google_ads_refresh_token,
                "login_customer_id": settings.google_ads_customer_id,
                "use_proto_plus": True,
            })
        except Exception as e:
            logger.error("google_ads_client_init_error", error=str(e))
        return self._client

    async def create_campaign(
        self,
        name: str,
        daily_budget_micros: int,
        bidding_strategy: str = "MAXIMIZE_CONVERSIONS",
    ) -> str | None:
        """Cria uma campanha no Google Ads. Retorna o resource name."""
        try:
            client = self._get_client()
            customer_id = settings.google_ads_customer_id

            campaign_budget_service = client.get_service("CampaignBudgetService")
            campaign_service = client.get_service("CampaignService")

            # Criar orçamento
            budget_op = client.get_type("CampaignBudgetOperation")
            budget = budget_op.create
            budget.name = f"Budget for {name}"
            budget.amount_micros = daily_budget_micros
            budget.delivery_method = client.enums.BudgetDeliveryMethodEnum.STANDARD

            budget_response = campaign_budget_service.mutate_campaign_budgets(
                customer_id=customer_id, operations=[budget_op]
            )
            budget_resource = budget_response.results[0].resource_name

            # Criar campanha
            campaign_op = client.get_type("CampaignOperation")
            campaign = campaign_op.create
            campaign.name = name
            campaign.advertising_channel_type = client.enums.AdvertisingChannelTypeEnum.SEARCH
            campaign.status = client.enums.CampaignStatusEnum.PAUSED
            campaign.campaign_budget = budget_resource
            campaign.manual_cpc.enhanced_cpc_enabled = True

            campaign_response = campaign_service.mutate_campaigns(
                customer_id=customer_id, operations=[campaign_op]
            )
            resource_name = campaign_response.results[0].resource_name
            logger.info("google_ads_campaign_created", resource_name=resource_name)
            return resource_name

        except Exception as e:
            logger.error("google_ads_create_campaign_error", error=str(e))
            return None

    async def create_ad_group(
        self, campaign_resource: str, name: str, cpc_bid_micros: int = 1_000_000
    ) -> str | None:
        try:
            client = self._get_client()
            customer_id = settings.google_ads_customer_id
            service = client.get_service("AdGroupService")

            op = client.get_type("AdGroupOperation")
            ad_group = op.create
            ad_group.name = name
            ad_group.campaign = campaign_resource
            ad_group.status = client.enums.AdGroupStatusEnum.ENABLED
            ad_group.type_ = client.enums.AdGroupTypeEnum.SEARCH_STANDARD
            ad_group.cpc_bid_micros = cpc_bid_micros

            response = service.mutate_ad_groups(customer_id=customer_id, operations=[op])
            return response.results[0].resource_name
        except Exception as e:
            logger.error("google_ads_create_adgroup_error", error=str(e))
            return None

    async def create_responsive_search_ad(
        self,
        ad_group_resource: str,
        headlines: list[str],
        descriptions: list[str],
        final_url: str,
    ) -> str | None:
        try:
            client = self._get_client()
            customer_id = settings.google_ads_customer_id
            service = client.get_service("AdGroupAdService")

            op = client.get_type("AdGroupAdOperation")
            ad_group_ad = op.create
            ad_group_ad.ad_group = ad_group_resource
            ad_group_ad.status = client.enums.AdGroupAdStatusEnum.ENABLED

            rsa = ad_group_ad.ad.responsive_search_ad
            for i, h in enumerate(headlines[:15]):
                asset = client.get_type("AdTextAsset")
                asset.text = h[:30]
                rsa.headlines.append(asset)
            for d in descriptions[:4]:
                asset = client.get_type("AdTextAsset")
                asset.text = d[:90]
                rsa.descriptions.append(asset)

            ad_group_ad.ad.final_urls.append(final_url)

            response = service.mutate_ad_group_ads(customer_id=customer_id, operations=[op])
            return response.results[0].resource_name
        except Exception as e:
            logger.error("google_ads_create_rsa_error", error=str(e))
            return None

    async def get_campaign_metrics(
        self, campaign_resource: str, date_range: str = "LAST_7_DAYS"
    ) -> dict:
        try:
            client = self._get_client()
            customer_id = settings.google_ads_customer_id
            ga_service = client.get_service("GoogleAdsService")

            query = f"""
                SELECT
                    campaign.id,
                    campaign.name,
                    metrics.impressions,
                    metrics.clicks,
                    metrics.conversions,
                    metrics.cost_micros,
                    metrics.average_cpc
                FROM campaign
                WHERE segments.date DURING {date_range}
                AND campaign.resource_name = '{campaign_resource}'
            """
            response = ga_service.search(customer_id=customer_id, query=query)
            for row in response:
                m = row.metrics
                return {
                    "impressions": m.impressions,
                    "clicks": m.clicks,
                    "conversions": m.conversions,
                    "spend": m.cost_micros / 1_000_000,
                    "cpc": m.average_cpc / 1_000_000,
                }
            return {}
        except Exception as e:
            logger.error("google_ads_metrics_error", error=str(e))
            return {}

    async def update_campaign_budget(self, campaign_resource: str, new_daily_budget_micros: int) -> bool:
        try:
            client = self._get_client()
            customer_id = settings.google_ads_customer_id
            service = client.get_service("CampaignBudgetService")

            op = client.get_type("CampaignBudgetOperation")
            budget = op.update
            budget.resource_name = campaign_resource
            budget.amount_micros = new_daily_budget_micros

            field_mask = client.get_type("FieldMask")
            field_mask.paths.append("amount_micros")
            op.update_mask.CopyFrom(field_mask)

            service.mutate_campaign_budgets(customer_id=customer_id, operations=[op])
            return True
        except Exception as e:
            logger.error("google_ads_update_budget_error", error=str(e))
            return False

    async def pause_campaign(self, campaign_resource: str) -> bool:
        try:
            client = self._get_client()
            customer_id = settings.google_ads_customer_id
            service = client.get_service("CampaignService")

            op = client.get_type("CampaignOperation")
            campaign = op.update
            campaign.resource_name = campaign_resource
            campaign.status = client.enums.CampaignStatusEnum.PAUSED

            field_mask = client.get_type("FieldMask")
            field_mask.paths.append("status")
            op.update_mask.CopyFrom(field_mask)

            service.mutate_campaigns(customer_id=customer_id, operations=[op])
            logger.info("google_ads_campaign_paused", resource_name=campaign_resource)
            return True
        except Exception as e:
            logger.error("google_ads_pause_error", error=str(e))
            return False


google_ads_client = GoogleAdsClient()
