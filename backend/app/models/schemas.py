"""Pydantic schemas for API requests and responses."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ColumnSchema(BaseModel):
    column_name: str
    data_type: str | None = None
    description: str | None = None
    is_pii: bool = False
    pii_type: str | None = None
    is_nullable: bool = True


class DataAssetCreate(BaseModel):
    asset_id: str
    name: str
    asset_type: str
    schema_name: str | None = None
    description: str | None = None
    owner_team: str | None = None
    purpose: str | None = None
    consumers: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    columns: list[ColumnSchema] = Field(default_factory=list)
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class DataAssetResponse(BaseModel):
    id: int
    asset_id: str
    name: str
    asset_type: str
    schema_name: str | None
    description: str | None
    owner_team: str | None
    purpose: str | None
    consumers: list[str]
    tags: list[str]
    columns: list[ColumnSchema] = Field(default_factory=list)
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SearchRequest(BaseModel):
    query: str
    limit: int = 10


class SearchResult(BaseModel):
    asset_id: str
    name: str
    asset_type: str
    score: float
    matched_field: str | None = None
    snippet: str | None = None


class LineageNode(BaseModel):
    id: str
    name: str
    type: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class LineageEdge(BaseModel):
    source: str
    target: str
    relationship: str = "FLOWS_TO"
    source_name: str | None = None
    target_name: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class LineageResponse(BaseModel):
    root_id: str
    nodes: list[LineageNode]
    edges: list[LineageEdge]


class ImpactRequest(BaseModel):
    asset_id: str
    column_name: str
    change_type: str = "drop"


class ImpactedAsset(BaseModel):
    asset_id: str
    name: str
    asset_type: str
    impact_reason: str


class ImpactResponse(BaseModel):
    risk_score: str
    recommendation: str
    impacted_assets: list[ImpactedAsset]


class QualityCheckResponse(BaseModel):
    id: int
    asset_id: str
    asset_name: str
    check_type: str
    metric_name: str
    expected_value: float | None
    actual_value: float | None
    status: str
    details: dict[str, Any] = Field(default_factory=dict)
    checked_at: datetime


class PIIAssetResponse(BaseModel):
    asset_id: str
    name: str
    columns: list[ColumnSchema]


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    provider: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    response: str
    sources: list[dict[str, Any]] = Field(default_factory=list)
    agent_used: str | None = None


class HealthResponse(BaseModel):
    status: str
    version: str
    services: dict[str, str]


class OrganizationUpdate(BaseModel):
    name: str | None = None
    industry: str | None = None
    description: str | None = None
    contact_email: str | None = None


class OrganizationResponse(BaseModel):
    org_id: str
    name: str
    industry: str | None
    description: str | None
    contact_email: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UploadDatasetResponse(BaseModel):
    upload_id: str
    asset: DataAssetResponse
    original_filename: str
    file_format: str
    row_count: int
    column_count: int
    pii_columns_found: int
    quality_status: str
    message: str


class UploadListItem(BaseModel):
    upload_id: str
    original_filename: str
    file_format: str
    row_count: int
    column_count: int
    status: str
    asset_id: str | None
    asset_name: str | None
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class SupportedFormatsResponse(BaseModel):
    formats: list[str]
    max_file_size_mb: int
    description: str
