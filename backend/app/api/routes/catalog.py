"""Catalog and search API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.schemas import DataAssetCreate, DataAssetResponse, SearchRequest, SearchResult
from app.services.metadata_service import metadata_service

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/assets", response_model=list[DataAssetResponse])
async def list_assets(
    asset_type: str | None = None,
    limit: int = Query(default=100, le=500),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
) -> list[DataAssetResponse]:
    return await metadata_service.list_assets(db, asset_type=asset_type, limit=limit, offset=offset)


@router.get("/assets/{asset_id}", response_model=DataAssetResponse)
async def get_asset(asset_id: str, db: AsyncSession = Depends(get_db)) -> DataAssetResponse:
    asset = await metadata_service.get_asset(db, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset


@router.post("/assets", response_model=DataAssetResponse, status_code=201)
async def create_asset(payload: DataAssetCreate, db: AsyncSession = Depends(get_db)) -> DataAssetResponse:
    return await metadata_service.create_asset(db, payload)


@router.post("/search", response_model=list[SearchResult])
async def search_catalog(payload: SearchRequest, db: AsyncSession = Depends(get_db)) -> list[SearchResult]:
    return await metadata_service.search(db, payload.query, limit=payload.limit)
