"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.routes import catalog, chat, health, impact, lineage, organization, quality, upload
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, Base, engine
from app.models.db_models import DataAsset
from app.services.organization_service import organization_service
from app.services.lineage_service import lineage_service
from app.services.metadata_service import metadata_service
from app.services.pii_service import pii_service
from app.services.quality_service import quality_service


async def seed_demo_data() -> None:
    from app.models.schemas import ColumnSchema, DataAssetCreate

    demo_assets = [
        DataAssetCreate(
            asset_id="public_customers",
            name="customers",
            asset_type="table",
            schema_name="public",
            description="Stores customer profile information",
            owner_team="Customer Management Team",
            purpose="Master customer records for CRM and billing",
            consumers=["CRM", "Billing Service", "Marketing Analytics"],
            columns=[
                ColumnSchema(column_name="id", data_type="integer"),
                ColumnSchema(column_name="email", data_type="varchar", is_pii=True, pii_type="email"),
                ColumnSchema(column_name="phone", data_type="varchar", is_pii=True, pii_type="phone"),
                ColumnSchema(column_name="first_name", data_type="varchar", is_pii=True, pii_type="name"),
                ColumnSchema(column_name="created_at", data_type="timestamp"),
            ],
        ),
        DataAssetCreate(
            asset_id="public_orders",
            name="orders",
            asset_type="table",
            schema_name="public",
            description="Customer order transactions",
            owner_team="Sales Operations",
            purpose="Track revenue and order lifecycle",
            consumers=["Revenue KPI Dashboard", "Fulfillment API"],
            columns=[
                ColumnSchema(column_name="order_id", data_type="integer"),
                ColumnSchema(column_name="customer_id", data_type="integer"),
                ColumnSchema(column_name="amount", data_type="decimal"),
                ColumnSchema(column_name="order_date", data_type="timestamp"),
            ],
        ),
        DataAssetCreate(
            asset_id="marketing_contacts",
            name="marketing_contacts",
            asset_type="table",
            schema_name="marketing",
            description="Marketing campaign contacts",
            owner_team="Marketing Team",
            consumers=["Notification Service", "CRM Dashboard"],
            columns=[
                ColumnSchema(column_name="contact_id", data_type="integer"),
                ColumnSchema(column_name="email", data_type="varchar", is_pii=True, pii_type="email"),
                ColumnSchema(column_name="campaign_id", data_type="integer"),
            ],
        ),
        DataAssetCreate(
            asset_id="etl_customer_pipeline",
            name="customer_etl_pipeline",
            asset_type="pipeline",
            description="ETL pipeline from ERP to warehouse",
            owner_team="Data Engineering",
            consumers=["Data Warehouse"],
        ),
        DataAssetCreate(
            asset_id="dashboard_revenue_kpi",
            name="Revenue KPI Dashboard",
            asset_type="dashboard",
            description="Executive revenue dashboard in Power BI",
            owner_team="Finance Analytics",
            consumers=["Executive Team"],
        ),
    ]

    lineage_pairs = [
        ("erp_system", "public_customers", "ERP System", "customers", "source", "table"),
        ("public_customers", "etl_customer_pipeline", "customers", "customer_etl_pipeline", "table", "pipeline"),
        ("etl_customer_pipeline", "warehouse_customers", "customer_etl_pipeline", "Data Warehouse", "pipeline", "warehouse"),
        ("public_orders", "dashboard_revenue_kpi", "orders", "Revenue KPI Dashboard", "table", "dashboard"),
        ("public_customers", "dashboard_revenue_kpi", "customers", "Revenue KPI Dashboard", "table", "dashboard"),
    ]

    async with AsyncSessionLocal() as db:
        await organization_service.get_or_create(db)
        result = await db.execute(select(DataAsset).limit(1))
        if result.scalar_one_or_none():
            await db.commit()
            return

        for asset in demo_assets:
            created = await metadata_service.create_asset(db, asset)
            await pii_service.scan_asset_columns(db, (await db.execute(
                select(DataAsset).options(selectinload(DataAsset.columns)).where(DataAsset.asset_id == created.asset_id)
            )).scalar_one())
            await quality_service.run_checks_for_asset(db, (await db.execute(
                select(DataAsset).options(selectinload(DataAsset.columns)).where(DataAsset.asset_id == created.asset_id)
            )).scalar_one())

        for src, tgt, src_name, tgt_name, src_type, tgt_type in lineage_pairs:
            lineage_service.register_lineage(src, tgt, src_name, tgt_name, src_type, tgt_type)

        await db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed_demo_data()
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="AI-powered Data Governance Copilot API",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api_prefix = "/api/v1"
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(catalog.router, prefix=api_prefix)
    app.include_router(lineage.router, prefix=api_prefix)
    app.include_router(quality.router, prefix=api_prefix)
    app.include_router(impact.router, prefix=api_prefix)
    app.include_router(chat.router, prefix=api_prefix)
    app.include_router(upload.router, prefix=api_prefix)
    app.include_router(organization.router, prefix=api_prefix)

    if settings.prometheus_enabled:
        Instrumentator().instrument(app).expose(app, endpoint="/metrics")

    return app


app = create_app()
