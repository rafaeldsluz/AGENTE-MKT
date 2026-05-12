from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from uuid import UUID

from config.database import get_db
from models.creative import Creative
from api.schemas import CreativeOut

router = APIRouter()


@router.get("/", response_model=list[CreativeOut])
async def list_creatives(
    product_id: UUID | None = None,
    creative_type: str | None = None,
    limit: int = Query(default=50, le=200),
    db: AsyncSession = Depends(get_db),
):
    q = select(Creative).order_by(desc(Creative.created_at)).limit(limit)
    if product_id:
        q = q.where(Creative.product_id == product_id)
    if creative_type:
        q = q.where(Creative.creative_type == creative_type)
    result = await db.execute(q)
    return result.scalars().all()
