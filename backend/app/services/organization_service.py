"""Organization profile management."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import Organization
from app.models.schemas import OrganizationResponse, OrganizationUpdate


class OrganizationService:
    DEFAULT_ORG_ID = "default"

    async def get_or_create(self, db: AsyncSession) -> Organization:
        result = await db.execute(
            select(Organization).where(Organization.org_id == self.DEFAULT_ORG_ID)
        )
        org = result.scalar_one_or_none()
        if org:
            return org
        org = Organization(
            org_id=self.DEFAULT_ORG_ID,
            name="My Organization",
            industry="General",
            description="Configure your organization profile in Settings.",
        )
        db.add(org)
        await db.flush()
        return org

    async def get_profile(self, db: AsyncSession) -> OrganizationResponse:
        org = await self.get_or_create(db)
        return OrganizationResponse.model_validate(org)

    async def update_profile(self, db: AsyncSession, payload: OrganizationUpdate) -> OrganizationResponse:
        org = await self.get_or_create(db)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(org, field, value)
        await db.flush()
        await db.refresh(org)
        return OrganizationResponse.model_validate(org)


organization_service = OrganizationService()
