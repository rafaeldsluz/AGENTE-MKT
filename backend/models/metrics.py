import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import String, Numeric, Float, Integer, Date, DateTime, JSON, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from models.base import Base, TimestampMixin, UUIDMixin


class DailyMetric(Base, UUIDMixin, TimestampMixin):
    """Métricas diárias por campanha."""
    __tablename__ = "daily_metrics"

    campaign_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("campaigns.id"))
    campaign: Mapped["Campaign"] = relationship(back_populates="daily_metrics")

    metric_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(50))

    # Métricas de Performance
    impressions: Mapped[int] = mapped_column(Integer, default=0)
    clicks: Mapped[int] = mapped_column(Integer, default=0)
    conversions: Mapped[int] = mapped_column(Integer, default=0)
    spend: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    revenue: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)

    # KPIs Calculados
    ctr: Mapped[Optional[float]] = mapped_column(Float)
    cpc: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4))
    cpa: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2))
    roas: Mapped[Optional[float]] = mapped_column(Float)
    cvr: Mapped[Optional[float]] = mapped_column(Float)
    roi: Mapped[Optional[float]] = mapped_column(Float)

    # Dados brutos da plataforma (backup)
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON)


class TrendData(Base, UUIDMixin, TimestampMixin):
    """Dados de tendências de mercado identificadas pelo agente."""
    __tablename__ = "trend_data"

    keyword: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    niche: Mapped[Optional[str]] = mapped_column(String(255), index=True)
    source: Mapped[str] = mapped_column(String(100))  # google_trends, tiktok, instagram
    trend_score: Mapped[float] = mapped_column(Float)
    growth_rate: Mapped[Optional[float]] = mapped_column(Float)
    related_keywords: Mapped[Optional[list]] = mapped_column(JSON)
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class AdSpyData(Base, UUIDMixin, TimestampMixin):
    """Anúncios coletados pelo agente espião para análise de padrões."""
    __tablename__ = "ad_spy_data"

    platform: Mapped[str] = mapped_column(String(50), nullable=False)
    niche: Mapped[Optional[str]] = mapped_column(String(255))
    ad_url: Mapped[Optional[str]] = mapped_column(String(1000))
    advertiser: Mapped[Optional[str]] = mapped_column(String(500))

    # Conteúdo do Anúncio
    headline: Mapped[Optional[str]] = mapped_column(String(500))
    description: Mapped[Optional[str]] = mapped_column(String(2000))
    creative_type: Mapped[Optional[str]] = mapped_column(String(50))
    cta: Mapped[Optional[str]] = mapped_column(String(100))

    # Análise do Anúncio
    promise_type: Mapped[Optional[str]] = mapped_column(String(255))
    emotional_trigger: Mapped[Optional[str]] = mapped_column(String(255))
    copy_structure: Mapped[Optional[str]] = mapped_column(String(255))
    performance_signals: Mapped[Optional[dict]] = mapped_column(JSON)
    patterns_extracted: Mapped[Optional[dict]] = mapped_column(JSON)


class BudgetTransaction(Base, UUIDMixin, TimestampMixin):
    """Controle de orçamento e capital."""
    __tablename__ = "budget_transactions"

    transaction_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # tipos: deposit, spend, revenue, reinvestment, reserve

    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    balance_after: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    campaign_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    description: Mapped[Optional[str]] = mapped_column(String(500))
    metadata: Mapped[Optional[dict]] = mapped_column(JSON)
