import uuid
from decimal import Decimal
from typing import Optional
from sqlalchemy import String, Numeric, Float, Integer, Boolean, Text, JSON, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from models.base import Base, TimestampMixin, UUIDMixin


class AdPlatform(str, enum.Enum):
    GOOGLE_ADS = "google_ads"
    META_ADS = "meta_ads"
    TIKTOK_ADS = "tiktok_ads"


class CampaignStatus(str, enum.Enum):
    DRAFT = "draft"
    TESTING = "testing"
    ACTIVE = "active"
    PAUSED = "paused"
    SCALING = "scaling"
    STOPPED = "stopped"


class CampaignObjective(str, enum.Enum):
    CONVERSIONS = "conversions"
    TRAFFIC = "traffic"
    AWARENESS = "awareness"


class Campaign(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "campaigns"

    # Identificação
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    external_id: Mapped[Optional[str]] = mapped_column(String(255), index=True)
    platform: Mapped[AdPlatform] = mapped_column(SAEnum(AdPlatform), nullable=False)
    objective: Mapped[CampaignObjective] = mapped_column(
        SAEnum(CampaignObjective), default=CampaignObjective.CONVERSIONS
    )
    status: Mapped[CampaignStatus] = mapped_column(
        SAEnum(CampaignStatus), default=CampaignStatus.DRAFT
    )

    # Produto vinculado
    product_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("products.id"))
    product: Mapped["Product"] = relationship(back_populates="campaigns")

    # Orçamento
    daily_budget: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=10.0)
    total_budget: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2))
    total_spend: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)

    # Configurações
    target_countries: Mapped[Optional[list]] = mapped_column(JSON, default=["BR"])
    target_languages: Mapped[Optional[list]] = mapped_column(JSON, default=["pt"])
    campaign_config: Mapped[Optional[dict]] = mapped_column(JSON)

    # Métricas Acumuladas
    impressions: Mapped[int] = mapped_column(Integer, default=0)
    clicks: Mapped[int] = mapped_column(Integer, default=0)
    conversions: Mapped[int] = mapped_column(Integer, default=0)
    revenue: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    roas: Mapped[Optional[float]] = mapped_column(Float)
    ctr: Mapped[Optional[float]] = mapped_column(Float)
    cpc: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4))
    cpa: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2))
    cvr: Mapped[Optional[float]] = mapped_column(Float)

    # Decisões do Sistema
    agent_notes: Mapped[Optional[str]] = mapped_column(Text)
    is_winner: Mapped[bool] = mapped_column(Boolean, default=False)
    scale_factor: Mapped[float] = mapped_column(Float, default=1.0)

    # Relacionamentos
    ad_groups: Mapped[list["AdGroup"]] = relationship(back_populates="campaign", cascade="all, delete-orphan")
    daily_metrics: Mapped[list["DailyMetric"]] = relationship(back_populates="campaign")
    agent_logs: Mapped[list["AgentLog"]] = relationship(back_populates="campaign")

    def __repr__(self) -> str:
        return f"<Campaign {self.name} [{self.platform}] {self.status}>"


class AdGroup(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "ad_groups"

    campaign_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("campaigns.id"))
    campaign: Mapped["Campaign"] = relationship(back_populates="ad_groups")

    name: Mapped[str] = mapped_column(String(500), nullable=False)
    external_id: Mapped[Optional[str]] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(50), default="active")

    # Segmentação
    audience_type: Mapped[Optional[str]] = mapped_column(String(100))
    targeting_config: Mapped[Optional[dict]] = mapped_column(JSON)

    # Métricas
    impressions: Mapped[int] = mapped_column(Integer, default=0)
    clicks: Mapped[int] = mapped_column(Integer, default=0)
    conversions: Mapped[int] = mapped_column(Integer, default=0)
    spend: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    roas: Mapped[Optional[float]] = mapped_column(Float)

    # Anúncios
    ads: Mapped[list["Ad"]] = relationship(back_populates="ad_group", cascade="all, delete-orphan")


class Ad(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "ads"

    ad_group_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("ad_groups.id"))
    ad_group: Mapped["AdGroup"] = relationship(back_populates="ads")
    creative_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("creatives.id"))
    creative: Mapped[Optional["Creative"]] = relationship()

    name: Mapped[str] = mapped_column(String(500), nullable=False)
    external_id: Mapped[Optional[str]] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(50), default="active")

    # Métricas
    impressions: Mapped[int] = mapped_column(Integer, default=0)
    clicks: Mapped[int] = mapped_column(Integer, default=0)
    conversions: Mapped[int] = mapped_column(Integer, default=0)
    spend: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    ctr: Mapped[Optional[float]] = mapped_column(Float)
    is_winner: Mapped[bool] = mapped_column(Boolean, default=False)
