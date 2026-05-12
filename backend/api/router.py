"""Router principal da API — agrega todos os endpoints."""
from fastapi import APIRouter
from api.endpoints import overview, products, campaigns, creatives, metrics, agents, insights

api_router = APIRouter()

api_router.include_router(overview.router, prefix="/overview", tags=["Overview"])
api_router.include_router(products.router, prefix="/products", tags=["Produtos"])
api_router.include_router(campaigns.router, prefix="/campaigns", tags=["Campanhas"])
api_router.include_router(creatives.router, prefix="/creatives", tags=["Criativos"])
api_router.include_router(metrics.router, prefix="/metrics", tags=["Métricas"])
api_router.include_router(agents.router, prefix="/agents", tags=["Agentes"])
api_router.include_router(insights.router, prefix="/insights", tags=["Insights"])
