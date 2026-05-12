import uuid
from typing import Optional
from sqlalchemy import String, Text, JSON, Boolean, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID
import enum

from models.base import Base, TimestampMixin, UUIDMixin


class CreativeType(str, enum.Enum):
    IMAGE = "image"
    VIDEO = "video"
    CAROUSEL = "carousel"
    TEXT = "text"


class CreativeStatus(str, enum.Enum):
    DRAFT = "draft"
    READY = "ready"
    ACTIVE = "active"
    PAUSED = "paused"
    REJECTED = "rejected"


class Creative(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "creatives"

    product_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)

    # Tipo e Status
    creative_type: Mapped[CreativeType] = mapped_column(SAEnum(CreativeType), nullable=False)
    status: Mapped[CreativeStatus] = mapped_column(SAEnum(CreativeStatus), default=CreativeStatus.DRAFT)

    # Conteúdo
    headline: Mapped[Optional[str]] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text)
    hook: Mapped[Optional[str]] = mapped_column(Text)
    cta: Mapped[Optional[str]] = mapped_column(String(100))
    body_copy: Mapped[Optional[str]] = mapped_column(Text)

    # Arquivos
    file_path: Mapped[Optional[str]] = mapped_column(String(1000))
    file_url: Mapped[Optional[str]] = mapped_column(String(1000))
    thumbnail_url: Mapped[Optional[str]] = mapped_column(String(1000))

    # Origem
    is_from_producer: Mapped[bool] = mapped_column(Boolean, default=False)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=False)
    parent_creative_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    variation_notes: Mapped[Optional[str]] = mapped_column(Text)

    # Metadados para aprendizado
    performance_data: Mapped[Optional[dict]] = mapped_column(JSON)
    tags: Mapped[Optional[list]] = mapped_column(JSON, default=list)

    def __repr__(self) -> str:
        return f"<Creative {self.creative_type} [{self.status}]>"
