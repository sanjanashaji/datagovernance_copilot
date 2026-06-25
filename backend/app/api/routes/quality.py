"""Data quality API routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.schemas import QualityCheckResponse
from app.services.quality_service import quality_service

router = APIRouter(prefix="/quality", tags=["quality"])


@router.get("/checks", response_model=list[QualityCheckResponse])
async def list_quality_checks(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> list[QualityCheckResponse]:
    return await quality_service.get_latest_checks(db, limit=limit)


@router.get("/checks/{asset_id}", response_model=list[QualityCheckResponse])
async def get_asset_quality_checks(
    asset_id: str,
    db: AsyncSession = Depends(get_db),
) -> list[QualityCheckResponse]:
    return await quality_service.get_asset_checks(db, asset_id)
