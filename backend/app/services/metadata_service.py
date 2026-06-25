"""Metadata catalog service."""

import logging
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.qdrant_client import get_qdrant
from app.models.db_models import ColumnMetadata, DataAsset
from app.models.schemas import ColumnSchema, DataAssetCreate, DataAssetResponse, SearchResult
from app.services.embeddings import build_search_document, embed_text

logger = logging.getLogger(__name__)


class MetadataService:
    async def list_assets(
        self, db: AsyncSession, asset_type: str | None = None, limit: int = 100, offset: int = 0
    ) -> list[DataAssetResponse]:
        query = select(DataAsset).options(selectinload(DataAsset.columns)).offset(offset).limit(limit)
        if asset_type:
            query = query.where(DataAsset.asset_type == asset_type)
        result = await db.execute(query.order_by(DataAsset.name))
        assets = result.scalars().all()
        return [self._to_response(a) for a in assets]

    async def get_asset(self, db: AsyncSession, asset_id: str) -> DataAssetResponse | None:
        result = await db.execute(
            select(DataAsset).options(selectinload(DataAsset.columns)).where(DataAsset.asset_id == asset_id)
        )
        asset = result.scalar_one_or_none()
        return self._to_response(asset) if asset else None

    async def create_asset(
        self, db: AsyncSession, payload: DataAssetCreate, organization_id: int | None = None
    ) -> DataAssetResponse:
        asset = DataAsset(
            organization_id=organization_id,
            asset_id=payload.asset_id,
            name=payload.name,
            asset_type=payload.asset_type,
            schema_name=payload.schema_name,
            description=payload.description,
            owner_team=payload.owner_team,
            purpose=payload.purpose,
            consumers=payload.consumers,
            tags=payload.tags,
            metadata_json=payload.metadata_json,
        )
        for col in payload.columns:
            asset.columns.append(
                ColumnMetadata(
                    column_name=col.column_name,
                    data_type=col.data_type,
                    description=col.description,
                    is_pii=col.is_pii,
                    pii_type=col.pii_type,
                    is_nullable=col.is_nullable,
                )
            )
        db.add(asset)
        await db.flush()
        await self._index_asset(asset, column_names=[col.column_name for col in payload.columns])
        result = await db.execute(
            select(DataAsset).options(selectinload(DataAsset.columns)).where(DataAsset.id == asset.id)
        )
        persisted = result.scalar_one()
        return self._to_response(persisted)

    async def search(self, db: AsyncSession, query: str, limit: int = 10) -> list[SearchResult]:
        vector_hits: list[dict] = []
        try:
            vector = embed_text(query)
            qdrant = get_qdrant()
            vector_hits = qdrant.search(vector, limit=limit)
        except Exception as exc:
            logger.warning("Semantic search unavailable, falling back to keyword search: %s", exc)

        if vector_hits:
            return [
                SearchResult(
                    asset_id=hit["asset_id"],
                    name=hit["name"],
                    asset_type=hit["asset_type"],
                    score=hit["score"],
                    matched_field="semantic",
                    snippet=hit.get("description"),
                )
                for hit in vector_hits
            ]

        pattern = f"%{query.lower()}%"
        result = await db.execute(
            select(DataAsset)
            .options(selectinload(DataAsset.columns))
            .where(
                or_(
                    DataAsset.name.ilike(pattern),
                    DataAsset.description.ilike(pattern),
                    DataAsset.owner_team.ilike(pattern),
                )
            )
            .limit(limit)
        )
        return [
            SearchResult(
                asset_id=a.asset_id,
                name=a.name,
                asset_type=a.asset_type,
                score=1.0,
                matched_field="keyword",
                snippet=a.description,
            )
            for a in result.scalars().all()
        ]

    async def _index_asset(self, asset: DataAsset, column_names: list[str] | None = None) -> None:
        columns = column_names if column_names is not None else [c.column_name for c in asset.columns]
        document = build_search_document(asset.name, asset.asset_type, asset.description, columns)
        try:
            vector = embed_text(document)
            get_qdrant().upsert(
                asset.asset_id,
                vector,
                {
                    "asset_id": asset.asset_id,
                    "name": asset.name,
                    "asset_type": asset.asset_type,
                    "description": asset.description or "",
                    "owner_team": asset.owner_team or "",
                },
            )
        except Exception as exc:
            logger.warning("Skipping vector indexing for %s: %s", asset.asset_id, exc)

    def _to_response(self, asset: DataAsset) -> DataAssetResponse:
        return DataAssetResponse(
            id=asset.id,
            asset_id=asset.asset_id,
            name=asset.name,
            asset_type=asset.asset_type,
            schema_name=asset.schema_name,
            description=asset.description,
            owner_team=asset.owner_team,
            purpose=asset.purpose,
            consumers=asset.consumers or [],
            tags=asset.tags or [],
            columns=[
                ColumnSchema(
                    column_name=c.column_name,
                    data_type=c.data_type,
                    description=c.description,
                    is_pii=c.is_pii,
                    pii_type=c.pii_type,
                    is_nullable=c.is_nullable,
                )
                for c in asset.columns
            ],
            metadata_json=asset.metadata_json or {},
            created_at=asset.created_at,
            updated_at=asset.updated_at,
        )


metadata_service = MetadataService()
