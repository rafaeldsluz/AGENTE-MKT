from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from uuid import UUID

from config.database import get_db
from models.product import Product, ProductStatus
from api.schemas import ProductOut

router = APIRouter()


@router.get("/", response_model=list[ProductOut])
async def list_products(
    status: str | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    q = select(Product).order_by(desc(Product.overall_score)).limit(limit).offset(offset)
    if status:
        q = q.where(Product.status == status)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/{product_id}", response_model=ProductOut)
async def get_product(product_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    return product


@router.patch("/{product_id}/approve")
async def approve_product(product_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    product.status = ProductStatus.APPROVED
    await db.commit()
    return {"success": True, "message": "Produto aprovado"}


@router.patch("/{product_id}/reject")
async def reject_product(product_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    product.status = ProductStatus.REJECTED
    await db.commit()
    return {"success": True, "message": "Produto rejeitado"}
