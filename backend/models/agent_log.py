import uuid
from typing import Optional
from sqlalchemy import String, Text, JSON, Float, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from models.base import Base, TimestampMixin, UUIDMixin


class AgentName(str, enum.Enum):
    ORCHESTRATOR = "orchestrator"
    PRODUCT_HUNTER = "product_hunter"
    TREND_DETECTOR = "trend_detector"
    AD_SPY = "ad_spy"
    FUNNEL_ANALYST = "funnel_analyst"
    CREATIVE_GENERATOR = "creative_generator"
    CAMPAIGN_MANAGER = "campaign_manager"
    AUDIENCE_DISCOVERER = "audience_discoverer"
    QUANT_ANALYST = "quant_analyst"
    SCALE_AGENT = "scale_agent"


class LogLevel(str, enum.Enum):
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AgentLog(Base, UUIDMixin, TimestampMixin):
    """Registra todas as ações e decisões tomadas pelos agentes."""
    __tablename__ = "agent_logs"

    agent_name: Mapped[AgentName] = mapped_column(SAEnum(AgentName), nullable=False, index=True)
    level: Mapped[LogLevel] = mapped_column(SAEnum(LogLevel), default=LogLevel.INFO)

    # Contexto da Ação
    action: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    reasoning: Mapped[Optional[str]] = mapped_column(Text)  # raciocínio do agente AI

    # Entidades relacionadas
    campaign_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("campaigns.id"), nullable=True
    )
    campaign: Mapped[Optional["Campaign"]] = relationship(back_populates="agent_logs")
    product_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)

    # Dados da decisão
    input_data: Mapped[Optional[dict]] = mapped_column(JSON)
    output_data: Mapped[Optional[dict]] = mapped_column(JSON)
    confidence_score: Mapped[Optional[float]] = mapped_column(Float)

    # Performance
    execution_time_ms: Mapped[Optional[float]] = mapped_column(Float)
    tokens_used: Mapped[Optional[int]] = mapped_column(nullable=True)

    def __repr__(self) -> str:
        return f"<AgentLog [{self.agent_name}] {self.action}>"


class LearningInsight(Base, UUIDMixin, TimestampMixin):
    """Insights gerados pelo motor de aprendizado."""
    __tablename__ = "learning_insights"

    insight_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    # tipos: creative_pattern, audience_pattern, product_pattern, timing_pattern

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    impact_score: Mapped[Optional[float]] = mapped_column(Float)

    # Dados que sustentam o insight
    supporting_data: Mapped[Optional[dict]] = mapped_column(JSON)
    applicable_niches: Mapped[Optional[list]] = mapped_column(JSON)
    applicable_platforms: Mapped[Optional[list]] = mapped_column(JSON)

    is_active: Mapped[bool] = mapped_column(default=True)
    times_applied: Mapped[int] = mapped_column(default=0)
    success_rate: Mapped[Optional[float]] = mapped_column(Float)
