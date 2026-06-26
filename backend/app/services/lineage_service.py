"""Data lineage service using Neo4j."""

import json
import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.neo4j_client import get_neo4j
from app.models.db_models import DataAsset
from app.models.schemas import LineageEdge, LineageNode, LineageResponse

logger = logging.getLogger(__name__)


class LineageService:
    def get_lineage(self, asset_id: str, direction: str = "both") -> LineageResponse:
        try:
            neo4j = get_neo4j()
            data = neo4j.get_lineage(asset_id, direction=direction)
            nodes = [self._to_node(n) for n in data["nodes"]]
            edges = [
                LineageEdge(
                    source=e["source"],
                    target=e["target"],
                    relationship=e.get("relationship", "FLOWS_TO"),
                    source_name=e.get("source_name"),
                    target_name=e.get("target_name"),
                    metadata=e.get("metadata", {}),
                )
                for e in data["edges"]
                if e.get("source") and e.get("target")
            ]
            return LineageResponse(root_id=asset_id, nodes=nodes, edges=edges)
        except Exception as exc:
            logger.warning("Lineage lookup unavailable for %s: %s", asset_id, exc)
            return LineageResponse(root_id=asset_id, nodes=[], edges=[])

    def register_lineage(self, source_id: str, target_id: str, source_name: str, target_name: str,
                         source_type: str, target_type: str) -> None:
        try:
            neo4j = get_neo4j()
            neo4j.upsert_lineage_node(source_id, source_name, source_type, labels=[source_type])
            neo4j.upsert_lineage_node(target_id, target_name, target_type, labels=[target_type])
            neo4j.upsert_lineage_edge(source_id, target_id)
        except Exception as exc:
            logger.warning("Skipping lineage registration %s -> %s: %s", source_id, target_id, exc)

    def create_organization(self, org_id: str, name: str) -> None:
        try:
            get_neo4j().create_organization(org_id, name)
        except Exception as exc:
            logger.warning("Skipping organization lineage node %s: %s", org_id, exc)

    def create_dataset(self, asset) -> None:
        try:
            get_neo4j().create_dataset(asset)
        except Exception as exc:
            logger.warning("Skipping dataset lineage node %s: %s", asset.asset_id, exc)

    def create_column(self, dataset_id: str, column) -> None:
        try:
            get_neo4j().create_column(dataset_id, column)
        except Exception as exc:
            logger.warning("Skipping column lineage node %s.%s: %s", dataset_id, column.column_name, exc)

    def create_pii(self, dataset_id: str, column) -> None:
        try:
            get_neo4j().create_pii(dataset_id, column)
        except Exception as exc:
            logger.warning("Skipping PII lineage node %s.%s: %s", dataset_id, column.column_name, exc)

    def connect_org_dataset(self, org_id: str, dataset_id: str) -> None:
        try:
            get_neo4j().connect_org_dataset(org_id, dataset_id)
        except Exception as exc:
            logger.warning("Skipping organization lineage edge %s -> %s: %s", org_id, dataset_id, exc)

    def create_quality(self, dataset_id: str, check) -> None:
        try:
            get_neo4j().create_quality(dataset_id, check)
        except Exception as exc:
            logger.warning("Skipping quality lineage node %s.%s: %s", dataset_id, check.metric_name, exc)

    async def sync_dataset_graph(self, db: AsyncSession, asset_id: str) -> None:
        """Rebuild the selected dataset's descriptive graph from catalog tables."""
        try:
            result = await db.execute(
                select(DataAsset)
                .options(
                    selectinload(DataAsset.organization),
                    selectinload(DataAsset.columns),
                    selectinload(DataAsset.quality_checks),
                )
                .where(DataAsset.asset_id == asset_id)
            )
            asset = result.scalar_one_or_none()
            if asset is None:
                return

            if asset.organization:
                self.create_organization(asset.organization.org_id, asset.organization.name)
                self.connect_org_dataset(asset.organization.org_id, asset.asset_id)

            self.create_dataset(asset)
            for column in asset.columns:
                self.create_column(asset.asset_id, column)
            for check in asset.quality_checks:
                self.create_quality(asset.asset_id, check)
        except Exception as exc:
            logger.warning("Unable to sync lineage graph for %s: %s", asset_id, exc)

    @staticmethod
    def _to_node(node: dict[str, Any]) -> LineageNode:
        metadata = node.get("metadata") or {}
        metadata_json = node.get("metadata_json")
        if metadata_json and not metadata:
            try:
                metadata = json.loads(metadata_json)
            except (TypeError, json.JSONDecodeError):
                metadata = {}
        return LineageNode(
            id=node["id"],
            name=node.get("name") or node["id"],
            type=node.get("type") or "asset",
            metadata=metadata,
        )


lineage_service = LineageService()
