"""Background Celery jobs."""

import asyncio

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import AsyncSessionLocal, engine
from app.models.db_models import Base, DataAsset
from app.services.metadata_service import metadata_service
from app.services.openmetadata_client import get_openmetadata_client
from app.services.pii_service import pii_service
from app.services.quality_service import quality_service
from app.tasks.celery_app import celery_app


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def _ensure_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@celery_app.task(name="app.tasks.jobs.run_quality_checks")
def run_quality_checks() -> dict:
    async def _run():
        await _ensure_tables()
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(DataAsset).options(selectinload(DataAsset.columns)))
            assets = result.scalars().all()
            total = 0
            for asset in assets:
                checks = await quality_service.run_checks_for_asset(db, asset)
                total += len(checks)
            await db.commit()
            return {"assets_checked": len(assets), "checks_created": total}

    return _run_async(_run())


@celery_app.task(name="app.tasks.jobs.sync_openmetadata")
def sync_openmetadata() -> dict:
    async def _run():
        client = get_openmetadata_client()
        if not await client.health():
            return {"status": "skipped", "reason": "OpenMetadata unavailable"}

        tables = await client.search_tables("*", limit=50)
        synced = 0
        async with AsyncSessionLocal() as db:
            for table in tables:
                name = table.get("name")
                fqn = table.get("fullyQualifiedName", name)
                if not name:
                    continue
                from app.models.schemas import ColumnSchema, DataAssetCreate

                columns = [
                    ColumnSchema(column_name=c.get("name", ""), data_type=c.get("dataType"))
                    for c in table.get("columns", [])
                    if c.get("name")
                ]
                payload = DataAssetCreate(
                    asset_id=fqn.replace(".", "_"),
                    name=name,
                    asset_type="table",
                    schema_name=table.get("databaseSchema", {}).get("name"),
                    description=table.get("description"),
                    columns=columns,
                )
                existing = await metadata_service.get_asset(db, payload.asset_id)
                if not existing:
                    await metadata_service.create_asset(db, payload)
                    synced += 1
            await db.commit()
        return {"status": "completed", "synced": synced}

    return _run_async(_run())


@celery_app.task(name="app.tasks.jobs.reindex_embeddings")
def reindex_embeddings() -> dict:
    async def _run():
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(DataAsset).options(selectinload(DataAsset.columns)))
            assets = result.scalars().all()
            for asset in assets:
                await metadata_service._index_asset(asset)
            return {"reindexed": len(assets)}

    return _run_async(_run())


@celery_app.task(name="app.tasks.jobs.scan_pii")
def scan_pii() -> dict:
    async def _run():
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(DataAsset).options(selectinload(DataAsset.columns)))
            assets = result.scalars().all()
            total = 0
            for asset in assets:
                updated = await pii_service.scan_asset_columns(db, asset)
                total += len(updated)
            await db.commit()
            return {"assets_scanned": len(assets), "pii_columns_found": total}

    return _run_async(_run())
