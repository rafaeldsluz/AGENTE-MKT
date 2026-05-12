"""Schemas Pydantic para a API REST."""
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Any
from uuid import UUID
from pydantic import BaseModel, Field


# ─── Respostas genéricas ────────────────────────────────────────────────────

class SuccessResponse(BaseModel):
    success: bool = True
    message: str = "OK"


class PaginatedResponse(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int


# ─── Dashboard / Overview ───────────────────────────────────────────────────

class SystemOverview(BaseModel):
    products_total: int
    products_approved: int
    campaigns_active: int
    campaigns_paused: int
    winner_campaigns: int
    total_spend: float
    total_revenue: float
    overall_roas: float
    capital_remaining: float
    today_spend: float
    today_revenue: float


# ─── Produto ────────────────────────────────────────────────────────────────

class ProductOut(BaseModel):
    id: UUID
    external_id: str
    platform: str
    name: str
    description: Optional[str]
    niche: Optional[str]
    category: Optional[str]
    price: Optional[Decimal]
    commission_percent: Optional[float]
    commission_value: Optional[Decimal]
    affiliate_link: Optional[str]
    sales_page_url: Optional[str]
    status: str
    funnel_score: Optional[float]
    overall_score: Optional[float]
    has_vsl: bool
    has_social_proof: bool
    has_guarantee: bool
    total_spend: Decimal
    total_revenue: Decimal
    total_conversions: int
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Campanha ───────────────────────────────────────────────────────────────

class CampaignOut(BaseModel):
    id: UUID
    name: str
    external_id: Optional[str]
    platform: str
    objective: str
    status: str
    product_id: UUID
    daily_budget: Decimal
    total_spend: Decimal
    revenue: Decimal
    impressions: int
    clicks: int
    conversions: int
    roas: Optional[float]
    ctr: Optional[float]
    cpc: Optional[Decimal]
    cpa: Optional[Decimal]
    is_winner: bool
    scale_factor: float
    agent_notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class CampaignCreate(BaseModel):
    product_id: UUID
    platform: str
    daily_budget: float = Field(gt=0, le=1000)
    name: Optional[str] = None


# ─── Criativo ───────────────────────────────────────────────────────────────

class CreativeOut(BaseModel):
    id: UUID
    product_id: Optional[UUID]
    creative_type: str
    status: str
    headline: Optional[str]
    hook: Optional[str]
    body_copy: Optional[str]
    cta: Optional[str]
    is_from_producer: bool
    is_ai_generated: bool
    tags: Optional[list]
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Métricas ───────────────────────────────────────────────────────────────

class DailyMetricOut(BaseModel):
    id: UUID
    campaign_id: UUID
    metric_date: date
    platform: str
    impressions: int
    clicks: int
    conversions: int
    spend: Decimal
    revenue: Decimal
    ctr: Optional[float]
    roas: Optional[float]
    cpa: Optional[Decimal]
    roi: Optional[float]

    class Config:
        from_attributes = True


class MetricsSummary(BaseModel):
    period: str
    total_spend: float
    total_revenue: float
    total_impressions: int
    total_clicks: int
    total_conversions: int
    avg_roas: float
    avg_ctr: float
    avg_cpa: float


# ─── Agentes ────────────────────────────────────────────────────────────────

class AgentLogOut(BaseModel):
    id: UUID
    agent_name: str
    level: str
    action: str
    message: str
    reasoning: Optional[str]
    campaign_id: Optional[UUID]
    confidence_score: Optional[float]
    execution_time_ms: Optional[float]
    tokens_used: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


class TriggerAgentRequest(BaseModel):
    agent_name: str


class TriggerAgentResponse(BaseModel):
    task_id: str
    agent_name: str
    message: str


# ─── Insights ───────────────────────────────────────────────────────────────

class LearningInsightOut(BaseModel):
    id: UUID
    insight_type: str
    title: str
    description: str
    confidence: float
    impact_score: Optional[float]
    applicable_niches: Optional[list]
    applicable_platforms: Optional[list]
    times_applied: int
    success_rate: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True
