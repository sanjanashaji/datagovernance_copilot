"""Organization profile API routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.schemas import OrganizationResponse, OrganizationUpdate
from app.services.organization_service import organization_service

router = APIRouter(prefix="/organization", tags=["organization"])


@router.get("", response_model=OrganizationResponse)
@router.get("/", response_model=OrganizationResponse)
async def get_organization(db: AsyncSession = Depends(get_db)) -> OrganizationResponse:
    return await organization_service.get_profile(db)


@router.put("", response_model=OrganizationResponse)
@router.put("/", response_model=OrganizationResponse)
async def update_organization(
    payload: OrganizationUpdate,
    db: AsyncSession = Depends(get_db),
) -> OrganizationResponse:
    return await organization_service.update_profile(db, payload)
