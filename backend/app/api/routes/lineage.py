"""Lineage API routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.schemas import LineageResponse
from app.services.lineage_service import lineage_service

router = APIRouter(prefix="/lineage", tags=["lineage"])


@router.get("/{asset_id}", response_model=LineageResponse)
async def get_lineage(
    asset_id: str,
    direction: str = Query(default="both", pattern="^(upstream|downstream|both)$"),
    db: AsyncSession = Depends(get_db),
) -> LineageResponse:
    await lineage_service.sync_dataset_graph(db, asset_id)
    return lineage_service.get_lineage(asset_id, direction=direction)
