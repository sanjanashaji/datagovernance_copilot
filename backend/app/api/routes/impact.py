"""Schema impact and PII API routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.schemas import ImpactRequest, ImpactResponse, PIIAssetResponse
from app.services.impact_service import impact_service
from app.services.pii_service import pii_service

router = APIRouter(prefix="/governance", tags=["governance"])


@router.post("/impact", response_model=ImpactResponse)
async def analyze_impact(payload: ImpactRequest, db: AsyncSession = Depends(get_db)) -> ImpactResponse:
    return await impact_service.analyze_impact(db, payload)


@router.get("/pii", response_model=list[PIIAssetResponse])
async def list_pii_assets(db: AsyncSession = Depends(get_db)) -> list[PIIAssetResponse]:
    return await pii_service.list_pii_assets(db)
