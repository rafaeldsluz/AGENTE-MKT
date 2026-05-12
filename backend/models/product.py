import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import String, Numeric, Float, Integer, Boolean, Text, JSON, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from models.base import Base, TimestampMixin, UUIDMixin


class ProductPlatform(str, enum.Enum):
    HOTMART = "hotmart"
    EDUZZ = "eduzz"
    OTHER = "other"


class ProductStatus(str, enum.Enum):
    PENDING_ANALYSIS = "pending_analysis"
    APPROVED = "approved"
    REJECTED = "rejected"
    ACTIVE = "active"
    PAUSED = "paused"


class Product(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "products"

    # Identificação
    external_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    platform: Mapped[ProductPlatform] = mapped_column(SAEnum(ProductPlatform), nullable=False)
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    niche: Mapped[Optional[str]] = mapped_column(String(255), index=True)
    category: Mapped[Optional[str]] = mapped_column(String(255))

    # Dados Comerciais
    price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2))
    commission_percent: Mapped[Optional[float]] = mapped_column(Float)
    commission_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2))
    affiliate_link: Mapped[Optional[str]] = mapped_column(String(1000))
    sales_page_url: Mapped[Optional[str]] = mapped_column(String(1000))

    # Scores e Avaliações
    status: Mapped[ProductStatus] = mapped_column(
        SAEnum(ProductStatus), default=ProductStatus.PENDING_ANALYSIS
    )
    funnel_score: Mapped[Optional[float]] = mapped_column(Float)  # 0-100 pontos
    market_potential_score: Mapped[Optional[float]] = mapped_column(Float)
    overall_score: Mapped[Optional[float]] = mapped_column(Float, index=True)

    # Análise da Página de Vendas
    has_vsl: Mapped[bool] = mapped_column(Boolean, default=False)
    has_social_proof: Mapped[bool] = mapped_column(Boolean, default=False)
    has_guarantee: Mapped[bool] = mapped_column(Boolean, default=False)
    page_analysis: Mapped[Optional[dict]] = mapped_column(JSON)

    # Materiais Promocionais
    promotional_materials: Mapped[Optional[dict]] = mapped_column(JSON)
    # Estrutura: {"images": [...], "videos": [...], "copies": [...], "banners": [...]}

    # Dados de Performance (acumulado)
    total_spend: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    total_revenue: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    total_conversions: Mapped[int] = mapped_column(Integer, default=0)

    # Relacionamentos
    campaigns: Mapped[list["Campaign"]] = relationship(back_populates="product")

    def __repr__(self) -> str:
        return f"<Product {self.name} [{self.platform}]>"
