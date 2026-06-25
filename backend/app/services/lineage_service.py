"""Data lineage service using Neo4j."""

import logging
from app.core.neo4j_client import get_neo4j
from app.models.schemas import LineageEdge, LineageNode, LineageResponse

logger = logging.getLogger(__name__)


class LineageService:
    def get_lineage(self, asset_id: str, direction: str = "both") -> LineageResponse:
        try:
            neo4j = get_neo4j()
            data = neo4j.get_lineage(asset_id, direction=direction)
            nodes = [LineageNode(id=n["id"], name=n["name"], type=n["type"]) for n in data["nodes"]]
            edges = [
                LineageEdge(
                    source=e["source"],
                    target=e["target"],
                    source_name=e.get("source_name"),
                    target_name=e.get("target_name"),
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
            neo4j.upsert_lineage_node(source_id, source_name, source_type)
            neo4j.upsert_lineage_node(target_id, target_name, target_type)
            neo4j.upsert_lineage_edge(source_id, target_id)
        except Exception as exc:
            logger.warning("Skipping lineage registration %s -> %s: %s", source_id, target_id, exc)


lineage_service = LineageService()
