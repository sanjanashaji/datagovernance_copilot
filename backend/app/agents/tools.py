"""LangGraph agent tools for governance copilot."""

from typing import Any

from langchain_core.tools import tool
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.impact_service import impact_service
from app.services.lineage_service import lineage_service
from app.services.metadata_service import metadata_service
from app.services.pii_service import pii_service
from app.services.quality_service import quality_service


def create_tools(db: AsyncSession):
    @tool
    async def search_catalog(query: str) -> str:
        """Search the metadata catalog for tables, columns, and assets."""
        results = await metadata_service.search(db, query, limit=5)
        if not results:
            return "No matching assets found."
        lines = [f"- {r.name} ({r.asset_type}) score={r.score:.2f}" for r in results]
        return "Search results:\n" + "\n".join(lines)

    @tool
    async def get_asset_details(asset_id: str) -> str:
        """Get detailed metadata for a specific asset by asset_id."""
        asset = await metadata_service.get_asset(db, asset_id)
        if not asset:
            return f"Asset {asset_id} not found."
        cols = ", ".join(c.column_name for c in asset.columns[:10])
        return (
            f"Asset: {asset.name}\n"
            f"Type: {asset.asset_type}\n"
            f"Owner: {asset.owner_team}\n"
            f"Purpose: {asset.purpose}\n"
            f"Consumers: {', '.join(asset.consumers)}\n"
            f"Columns: {cols}"
        )

    @tool
    async def get_lineage(asset_id: str) -> str:
        """Get data lineage for an asset."""
        lineage = lineage_service.get_lineage(asset_id)
        if not lineage.edges:
            return f"No lineage found for {asset_id}."
        edges = [f"{e.source_name} -> {e.target_name}" for e in lineage.edges[:10]]
        return "Lineage:\n" + "\n".join(edges)

    @tool
    async def list_pii_tables() -> str:
        """List all tables containing PII columns."""
        assets = await pii_service.list_pii_assets(db)
        if not assets:
            return "No PII columns detected."
        lines = []
        for a in assets:
            cols = ", ".join(f"{c.column_name}({c.pii_type})" for c in a.columns)
            lines.append(f"- {a.name}: {cols}")
        return "PII tables:\n" + "\n".join(lines)

    @tool
    async def get_quality_status(asset_id: str) -> str:
        """Get latest quality checks for an asset."""
        checks = await quality_service.get_asset_checks(db, asset_id)
        if not checks:
            return f"No quality checks for {asset_id}."
        lines = [
            f"- {c.metric_name}: {c.actual_value} (expected {c.expected_value}) [{c.status}]"
            for c in checks[:5]
        ]
        return "Quality checks:\n" + "\n".join(lines)

    @tool
    async def analyze_schema_impact(asset_id: str, column_name: str) -> str:
        """Analyze impact of dropping or modifying a column."""
        from app.models.schemas import ImpactRequest

        result = await impact_service.analyze_impact(
            db, ImpactRequest(asset_id=asset_id, column_name=column_name, change_type="drop")
        )
        impacted = "\n".join(f"- {a.name} ({a.asset_type}): {a.impact_reason}" for a in result.impacted_assets[:8])
        return (
            f"Risk: {result.risk_score}\n"
            f"Recommendation: {result.recommendation}\n"
            f"Impacted:\n{impacted or 'None'}"
        )

    return [
        search_catalog,
        get_asset_details,
        get_lineage,
        list_pii_tables,
        get_quality_status,
        analyze_schema_impact,
    ]
