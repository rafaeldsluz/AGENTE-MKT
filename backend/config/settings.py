from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from decimal import Decimal


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Ambiente
    environment: str = "development"
    debug: bool = True
    secret_key: str = "dev-secret-key"

    # Banco de Dados
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "agentmkt"
    postgres_user: str = "agentmkt"
    postgres_password: str = "password"
    database_url: str = "postgresql+asyncpg://agentmkt:password@localhost:5432/agentmkt"
    database_url_sync: str = "postgresql://agentmkt:password@localhost:5432/agentmkt"

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # Claude AI
    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-4-6"

    # Hotmart
    hotmart_client_id: str = ""
    hotmart_client_secret: str = ""
    hotmart_token: str = ""
    hotmart_base_url: str = "https://developers.hotmart.com/payments/api/v1"

    # Eduzz
    eduzz_public_key: str = ""
    eduzz_api_key: str = ""
    eduzz_base_url: str = "https://api2.eduzz.com"

    # Google Ads
    google_ads_developer_token: str = ""
    google_ads_client_id: str = ""
    google_ads_client_secret: str = ""
    google_ads_refresh_token: str = ""
    google_ads_customer_id: str = ""

    # Meta Ads
    meta_app_id: str = ""
    meta_app_secret: str = ""
    meta_access_token: str = ""
    meta_ad_account_id: str = ""

    # TikTok Ads
    tiktok_app_id: str = ""
    tiktok_secret: str = ""
    tiktok_access_token: str = ""
    tiktok_advertiser_id: str = ""

    # Orçamento e Capital
    initial_capital: float = 500.0
    max_daily_spend: float = 100.0
    max_spend_per_campaign: float = 50.0
    min_roas_to_scale: float = 2.0
    max_loss_before_pause: float = 30.0

    # Intervalos dos Agentes (em minutos/horas)
    agent_cycle_interval_minutes: int = 60
    trend_check_interval_hours: int = 6
    product_hunt_interval_hours: int = 12
    quant_analysis_interval_minutes: int = 30
    scale_check_interval_hours: int = 4

    # Notificações
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    # API
    allowed_origins: str = "http://localhost:3000,http://localhost:80"
    api_prefix: str = "/api/v1"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
