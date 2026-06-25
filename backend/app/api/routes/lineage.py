"""Lineage API routes."""

from fastapi import APIRouter, Query

from app.models.schemas import LineageResponse
from app.services.lineage_service import lineage_service

router = APIRouter(prefix="/lineage", tags=["lineage"])


@router.get("/{asset_id}", response_model=LineageResponse)
async def get_lineage(
    asset_id: str,
    direction: str = Query(default="both", pattern="^(upstream|downstream|both)$"),
) -> LineageResponse:
    return lineage_service.get_lineage(asset_id, direction=direction)
