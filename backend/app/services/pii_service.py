"""PII detection and compliance classification."""

import re
from typing import Pattern

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.db_models import ColumnMetadata, DataAsset
from app.models.schemas import ColumnSchema, PIIAssetResponse


class PIIService:
    PII_PATTERNS: dict[str, Pattern[str]] = {
        "email": re.compile(r"^.*email.*$", re.I),
        "phone": re.compile(r"^.*(phone|mobile|tel).*$", re.I),
        "aadhaar": re.compile(r"^.*aadhaar.*$", re.I),
        "pan": re.compile(r"^.*(pan|tax_id).*$", re.I),
        "credit_card": re.compile(r"^.*(card|credit).*$", re.I),
        "ssn": re.compile(r"^.*(ssn|social).*$", re.I),
        "name": re.compile(r"^.*(first_name|last_name|full_name).*$", re.I),
    }

    COMPLIANCE_MAP = {
        "email": ["GDPR", "HIPAA"],
        "phone": ["GDPR", "HIPAA", "PCI DSS"],
        "aadhaar": ["GDPR"],
        "pan": ["GDPR"],
        "credit_card": ["PCI DSS", "GDPR"],
        "ssn": ["HIPAA", "GDPR"],
        "name": ["GDPR", "HIPAA"],
    }

    def classify_column(self, column_name: str) -> tuple[bool, str | None]:
        for pii_type, pattern in self.PII_PATTERNS.items():
            if pattern.match(column_name):
                return True, pii_type
        return False, None

    async def scan_asset_columns(self, db: AsyncSession, asset: DataAsset) -> list[ColumnMetadata]:
        updated: list[ColumnMetadata] = []
        for col in asset.columns:
            is_pii, pii_type = self.classify_column(col.column_name)
            if is_pii:
                col.is_pii = True
                col.pii_type = pii_type
                compliance = self.COMPLIANCE_MAP.get(pii_type, [])
                meta = col.metadata_json or {}
                meta["compliance_standards"] = compliance
                col.metadata_json = meta
                updated.append(col)
        await db.flush()
        return updated

    async def list_pii_assets(self, db: AsyncSession) -> list[PIIAssetResponse]:
        result = await db.execute(
            select(DataAsset)
            .options(selectinload(DataAsset.columns))
            .join(ColumnMetadata)
            .where(ColumnMetadata.is_pii.is_(True))
            .distinct()
        )
        responses: list[PIIAssetResponse] = []
        for asset in result.scalars().all():
            pii_columns = [
                ColumnSchema(
                    column_name=c.column_name,
                    data_type=c.data_type,
                    description=c.description,
                    is_pii=c.is_pii,
                    pii_type=c.pii_type,
                    is_nullable=c.is_nullable,
                )
                for c in asset.columns
                if c.is_pii
            ]
            if pii_columns:
                responses.append(
                    PIIAssetResponse(asset_id=asset.asset_id, name=asset.name, columns=pii_columns)
                )
        return responses

    async def find_columns_by_query(self, db: AsyncSession, query: str) -> list[dict]:
        pattern = f"%{query.lower()}%"
        result = await db.execute(
            select(DataAsset, ColumnMetadata)
            .join(ColumnMetadata)
            .where(
                ColumnMetadata.is_pii.is_(True),
                ColumnMetadata.column_name.ilike(pattern) | DataAsset.name.ilike(pattern),
            )
        )
        findings = []
        for asset, col in result.all():
            findings.append(
                {
                    "table": asset.name,
                    "column": col.column_name,
                    "pii_type": col.pii_type,
                    "compliance": (col.metadata_json or {}).get("compliance_standards", []),
                }
            )
        return findings


pii_service = PIIService()
