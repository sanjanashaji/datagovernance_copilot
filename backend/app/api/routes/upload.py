"""Dataset upload, storage, and automatic catalog registration."""

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.database import get_db
from app.models.db_models import DataAsset, UploadedDataset
from app.models.schemas import (
    ColumnSchema,
    DataAssetCreate,
    SupportedFormatsResponse,
    UploadDatasetResponse,
    UploadListItem,
)
from app.services.dataset_parser import SUPPORTED_EXTENSIONS, compute_column_stats, map_pandas_dtype, parse_dataset
from app.services.lineage_service import lineage_service
from app.services.metadata_service import metadata_service
from app.services.organization_service import organization_service
from app.services.pii_service import pii_service
from app.services.quality_service import quality_service

router = APIRouter(prefix="/upload", tags=["upload"])

FORMAT_LABELS = sorted(ext.lstrip(".") for ext in SUPPORTED_EXTENSIONS)


@router.get("/formats", response_model=SupportedFormatsResponse)
async def get_supported_formats() -> SupportedFormatsResponse:
    settings = get_settings()
    return SupportedFormatsResponse(
        formats=FORMAT_LABELS,
        max_file_size_mb=settings.max_upload_size_mb,
        description="Upload datasets in any common format. Schema, PII, and quality checks run automatically.",
    )


@router.get("/datasets", response_model=list[UploadListItem])
async def list_uploads(db: AsyncSession = Depends(get_db)) -> list[UploadListItem]:
    org = await organization_service.get_or_create(db)
    result = await db.execute(
        select(UploadedDataset)
        .options(selectinload(UploadedDataset.asset))
        .where(UploadedDataset.organization_id == org.id)
        .order_by(UploadedDataset.uploaded_at.desc())
    )
    uploads = result.scalars().all()
    return [
        UploadListItem(
            upload_id=u.upload_id,
            original_filename=u.original_filename,
            file_format=u.file_format,
            row_count=u.row_count,
            column_count=u.column_count,
            status=u.status,
            asset_id=u.asset.asset_id if u.asset else None,
            asset_name=u.asset.name if u.asset else None,
            uploaded_at=u.uploaded_at,
        )
        for u in uploads
    ]


@router.post("/dataset", response_model=UploadDatasetResponse, status_code=201)
async def upload_dataset(
    file: UploadFile = File(...),
    owner_team: str | None = Form(default=None),
    purpose: str | None = Form(default=None),
    description: str | None = Form(default=None),
    db: AsyncSession = Depends(get_db),
) -> UploadDatasetResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file selected. Please choose a dataset to upload.")

    settings = get_settings()
    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum size of {settings.max_upload_size_mb} MB.",
        )
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        parsed = parse_dataset(file.filename, content)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"{exc} Supported formats: {', '.join(FORMAT_LABELS)}",
        ) from exc

    org = await organization_service.get_or_create(db)
    upload_id = uuid.uuid4().hex[:12]
    safe_name = Path(file.filename).name
    upload_dir = Path(settings.upload_dir) / org.org_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_path = upload_dir / f"{upload_id}_{safe_name}"
    stored_path.write_bytes(content)

    df = parsed.dataframe
    col_stats = compute_column_stats(df)
    columns: list[ColumnSchema] = []
    for col_name, dtype in df.dtypes.items():
        is_pii, pii_type = pii_service.classify_column(str(col_name))
        stats = col_stats.get(str(col_name), {})
        columns.append(
            ColumnSchema(
                column_name=str(col_name),
                data_type=map_pandas_dtype(str(dtype)),
                description=f"Column from uploaded dataset ({parsed.format})",
                is_pii=is_pii,
                pii_type=pii_type,
                is_nullable=stats.get("null_percentage", 0) > 0,
            )
        )

    asset_slug = Path(safe_name).stem.lower().replace(" ", "_").replace("-", "_")
    asset_id = f"dataset_{asset_slug}_{upload_id[:6]}"
    asset_name = Path(safe_name).stem

    payload = DataAssetCreate(
        asset_id=asset_id,
        name=asset_name,
        asset_type="dataset",
        schema_name="uploads",
        description=description or f"Uploaded dataset: {safe_name} ({parsed.row_count:,} rows, {parsed.column_count} columns)",
        owner_team=owner_team or org.name,
        purpose=purpose or "Organizational data asset",
        consumers=[],
        tags=["uploaded", parsed.format, org.org_id],
        columns=columns,
        metadata_json={
            "upload_id": upload_id,
            "row_count": parsed.row_count,
            "column_count": parsed.column_count,
            "original_filename": safe_name,
            "file_format": parsed.format,
            "column_stats": col_stats,
            "stored_path": str(stored_path),
        },
    )

    # Create metadata asset
asset_response = await metadata_service.create_asset(
    db,
    payload,
    organization_id=org.id,
)

# Reload asset with all columns
result = await db.execute(
    select(DataAsset)
    .options(selectinload(DataAsset.columns))
    .where(DataAsset.asset_id == asset_id)
)
db_asset = result.scalar_one()

# -------------------------------------------------
# Enterprise Neo4j Knowledge Graph
# -------------------------------------------------

try:
    lineage_service.create_organization(
        org.org_id,
        org.name,
    )

    lineage_service.create_dataset(
        db_asset,
    )

    for column in db_asset.columns:
        lineage_service.create_column(
            asset_id,
            column,
        )

    lineage_service.connect_org_dataset(
        org.org_id,
        asset_id,
    )

except Exception as exc:
    print("Neo4j Graph Error:", exc)
    await pii_service.scan_asset_columns(db, db_asset)
    checks = await quality_service.run_checks_for_asset(db, db_asset)

    pii_count = sum(1 for c in db_asset.columns if c.is_pii)
    quality_status = "pass"
    if any(c.status == "critical" for c in checks):
        quality_status = "critical"
    elif any(c.status == "warning" for c in checks):
        quality_status = "warning"

    upload_record = UploadedDataset(
        upload_id=upload_id,
        organization_id=org.id,
        asset_id=db_asset.id,
        original_filename=safe_name,
        stored_path=str(stored_path),
        file_format=parsed.format,
        file_size_bytes=len(content),
        row_count=parsed.row_count,
        column_count=parsed.column_count,
        status="processed",
        metadata_json={"quality_status": quality_status, "pii_columns": pii_count},
    )
    db.add(upload_record)

    lineage_service.register_lineage(
        f"upload_{upload_id}",
        asset_id,
        safe_name,
        asset_name,
        "upload",
        "dataset",
    )

    # Commit all changes
    await db.commit()

    # Reload asset with columns eagerly loaded
    result = await db.execute(
        select(DataAsset)
        .options(selectinload(DataAsset.columns))
        .where(DataAsset.id == db_asset.id)
    )
    db_asset = result.scalar_one()

    # Convert to response
    asset_response = metadata_service._to_response(db_asset)

    return UploadDatasetResponse(
        upload_id=upload_id,
        asset=asset_response,
        original_filename=safe_name,
        file_format=parsed.format,
        row_count=parsed.row_count,
        column_count=parsed.column_count,
        pii_columns_found=pii_count,
        quality_status=quality_status,
        message=(
            f"Dataset '{asset_name}' registered successfully with "
            f"{parsed.column_count} columns and {parsed.row_count:,} rows."
        ),
    )
