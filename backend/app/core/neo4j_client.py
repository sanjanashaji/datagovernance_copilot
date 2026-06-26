"""Neo4j lineage client with a lightweight in-memory fallback."""

import json
import logging
from typing import Any

try:
    from neo4j import GraphDatabase
except ImportError:  # pragma: no cover - exercised only in incomplete local environments
    GraphDatabase = None

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class InMemoryNeo4j:
    """Small fallback used when Neo4j is unavailable during local development."""

    def __init__(self) -> None:
        self.nodes: dict[str, dict[str, Any]] = {}
        self.edges: list[dict[str, str]] = []

    def close(self) -> None:
        return None

    def run_query(self, query: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        if "RETURN 1" in query:
            return [{"ok": 1}]
        return []

    def upsert_lineage_node(
        self,
        node_id: str,
        name: str,
        node_type: str,
        metadata: dict[str, Any] | None = None,
        labels: list[str] | None = None,
    ) -> None:
        self.nodes[node_id] = {
            "id": node_id,
            "name": name,
            "type": node_type,
            "metadata": metadata or {},
        }

    def upsert_lineage_edge(
        self,
        source_id: str,
        target_id: str,
        relationship: str = "FLOWS_TO",
    ) -> None:
        edge = {"source": source_id, "target": target_id, "relationship": relationship}
        if edge not in self.edges:
            self.edges.append(edge)

    def create_organization(self, org_id: str, name: str) -> None:
        self.upsert_lineage_node(
            org_id,
            name,
            "organization",
            {"organization_id": org_id},
            ["Organization"],
        )

    def create_dataset(self, asset: Any) -> None:
        metadata = dict(asset.metadata_json or {})
        metadata.update(
            {
                "description": asset.description,
                "schema_name": asset.schema_name,
                "owner_team": asset.owner_team,
                "purpose": getattr(asset, "purpose", None),
                "tags": getattr(asset, "tags", []) or [],
                "consumers": getattr(asset, "consumers", []) or [],
            }
        )
        self.upsert_lineage_node(
            asset.asset_id,
            asset.name,
            "dataset",
            metadata,
            ["Dataset"],
        )

    def create_column(self, dataset_id: str, column: Any) -> None:
        column_id = f"{dataset_id}.{column.column_name}"
        self.upsert_lineage_node(
            column_id,
            column.column_name,
            "column",
            {
                "data_type": column.data_type,
                "is_pii": column.is_pii,
                "pii_type": column.pii_type,
                "description": getattr(column, "description", None),
                "is_nullable": getattr(column, "is_nullable", None),
            },
            ["Column"],
        )
        self.upsert_lineage_edge(dataset_id, column_id, "HAS_COLUMN")
        if column.is_pii:
            pii_id = f"{dataset_id}.{column.column_name}.pii"
            self.upsert_lineage_node(
                pii_id,
                column.pii_type or "PII",
                "pii",
                {"pii_type": column.pii_type, "column_name": column.column_name},
                ["PII"],
            )
            self.upsert_lineage_edge(column_id, pii_id, "CONTAINS_PII")

    def create_pii(self, dataset_id: str, column: Any) -> None:
        if column.is_pii:
            self.create_column(dataset_id, column)

    def connect_org_dataset(self, org_id: str, dataset_id: str) -> None:
        self.upsert_lineage_edge(org_id, dataset_id, "OWNS")

    def create_quality(self, dataset_id: str, check: Any) -> None:
        quality_id = f"{dataset_id}.quality.{check.metric_name}"
        self.upsert_lineage_node(
            quality_id,
            check.metric_name,
            "quality",
            {
                "check_type": check.check_type,
                "metric_name": check.metric_name,
                "expected_value": check.expected_value,
                "actual_value": check.actual_value,
                "status": check.status,
                "details": check.details or {},
                "checked_at": check.checked_at.isoformat() if check.checked_at else None,
            },
            ["Quality"],
        )
        self.upsert_lineage_edge(dataset_id, quality_id, "HAS_QUALITY")

    def get_lineage(self, asset_id: str, direction: str = "both") -> dict[str, list[dict[str, Any]]]:
        visited_nodes: dict[str, dict[str, Any]] = {}
        visited_edges: list[dict[str, Any]] = []

        def add_node(node_id: str) -> None:
            node = self.nodes.get(node_id)
            if node:
                visited_nodes[node_id] = node

        def add_edge(edge: dict[str, str]) -> None:
            source = edge["source"]
            target = edge["target"]
            add_node(source)
            add_node(target)
            source_node = self.nodes.get(source, {})
            target_node = self.nodes.get(target, {})
            item = {
                "source": source,
                "target": target,
                "relationship": edge.get("relationship", "FLOWS_TO"),
                "source_name": source_node.get("name", source),
                "target_name": target_node.get("name", target),
            }
            if item not in visited_edges:
                visited_edges.append(item)

        add_node(asset_id)
        frontier = {asset_id}
        seen = {asset_id}
        for _ in range(5):
            next_frontier: set[str] = set()
            for edge in self.edges:
                if direction in ("downstream", "both") and edge["source"] in frontier:
                    add_edge(edge)
                    if edge["target"] not in seen:
                        next_frontier.add(edge["target"])
                if direction in ("upstream", "both") and edge["target"] in frontier:
                    add_edge(edge)
                    if edge["source"] not in seen:
                        next_frontier.add(edge["source"])
            if not next_frontier:
                break
            seen.update(next_frontier)
            frontier = next_frontier

        return {"nodes": list(visited_nodes.values()), "edges": visited_edges}


class Neo4jClient:
    def __init__(self) -> None:
        if GraphDatabase is None:
            raise RuntimeError("neo4j Python package is not installed")
        settings = get_settings()
        self.driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )
        self.driver.verify_connectivity()
        self._ensure_constraints()

    def close(self) -> None:
        self.driver.close()

    def run_query(self, query: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        with self.driver.session() as session:
            result = session.run(query, params or {})
            return [record.data() for record in result]

    def _ensure_constraints(self) -> None:
        self.run_query(
            """
            CREATE CONSTRAINT lineage_node_id IF NOT EXISTS
            FOR (n:LineageNode) REQUIRE n.id IS UNIQUE
            """
        )

    def upsert_lineage_node(
        self,
        node_id: str,
        name: str,
        node_type: str,
        metadata: dict[str, Any] | None = None,
        labels: list[str] | None = None,
    ) -> None:
        self.run_query(
            """
            MERGE (n:LineageNode {id: $id})
            SET n.name = $name,
                n.type = $type,
                n.metadata_json = $metadata_json
            """,
            {
                "id": node_id,
                "name": name or node_id,
                "type": node_type or "asset",
                "metadata_json": json.dumps(metadata or {}),
            },
        )
        for label in labels or []:
            safe_label = self._safe_label(label)
            self.run_query(
                f"""
                MATCH (n:LineageNode {{id: $id}})
                SET n:{safe_label}
                """,
                {"id": node_id},
            )

    def upsert_lineage_edge(
        self,
        source_id: str,
        target_id: str,
        relationship: str = "FLOWS_TO",
    ) -> None:
        rel_type = self._safe_relationship(relationship)
        self.run_query(
            f"""
            MATCH (source:LineageNode {{id: $source_id}})
            MATCH (target:LineageNode {{id: $target_id}})
            MERGE (source)-[r:{rel_type}]->(target)
            SET r.updated_at = datetime()
            """,
            {"source_id": source_id, "target_id": target_id},
        )

    def create_organization(self, org_id: str, name: str) -> None:
        self.upsert_lineage_node(
            org_id,
            name,
            "organization",
            {"organization_id": org_id},
            ["Organization"],
        )

    def create_dataset(self, asset: Any) -> None:
        metadata = dict(asset.metadata_json or {})
        metadata.update(
            {
                "description": asset.description,
                "schema_name": asset.schema_name,
                "owner_team": asset.owner_team,
                "purpose": getattr(asset, "purpose", None),
                "tags": getattr(asset, "tags", []) or [],
                "consumers": getattr(asset, "consumers", []) or [],
            }
        )
        self.upsert_lineage_node(
            asset.asset_id,
            asset.name,
            "dataset",
            metadata,
            ["Dataset"],
        )

    def create_column(self, dataset_id: str, column: Any) -> None:
        column_id = f"{dataset_id}.{column.column_name}"
        self.upsert_lineage_node(
            column_id,
            column.column_name,
            "column",
            {
                "data_type": column.data_type,
                "is_pii": column.is_pii,
                "pii_type": column.pii_type,
                "description": getattr(column, "description", None),
                "is_nullable": getattr(column, "is_nullable", None),
            },
            ["Column"],
        )
        self.upsert_lineage_edge(dataset_id, column_id, "HAS_COLUMN")
        if column.is_pii:
            pii_id = f"{dataset_id}.{column.column_name}.pii"
            self.upsert_lineage_node(
                pii_id,
                column.pii_type or "PII",
                "pii",
                {"pii_type": column.pii_type, "column_name": column.column_name},
                ["PII"],
            )
            self.upsert_lineage_edge(column_id, pii_id, "CONTAINS_PII")

    def create_pii(self, dataset_id: str, column: Any) -> None:
        if column.is_pii:
            self.create_column(dataset_id, column)

    def connect_org_dataset(self, org_id: str, dataset_id: str) -> None:
        self.upsert_lineage_edge(org_id, dataset_id, "OWNS")

    def create_quality(self, dataset_id: str, check: Any) -> None:
        quality_id = f"{dataset_id}.quality.{check.metric_name}"
        self.upsert_lineage_node(
            quality_id,
            check.metric_name,
            "quality",
            {
                "check_type": check.check_type,
                "metric_name": check.metric_name,
                "expected_value": check.expected_value,
                "actual_value": check.actual_value,
                "status": check.status,
                "details": check.details or {},
                "checked_at": check.checked_at.isoformat() if check.checked_at else None,
            },
            ["Quality"],
        )
        self.upsert_lineage_edge(dataset_id, quality_id, "HAS_QUALITY")

    def get_lineage(self, asset_id: str, direction: str = "both") -> dict[str, list[dict[str, Any]]]:
        rows: list[dict[str, Any]] = []
        if direction in ("downstream", "both"):
            rows.extend(self._traverse(asset_id, "downstream"))
        if direction in ("upstream", "both"):
            rows.extend(self._traverse(asset_id, "upstream"))

        root_rows = self.run_query(
            """
            MATCH (n:LineageNode {id: $asset_id})
            RETURN n {.id, .name, .type, .metadata_json} AS node
            """,
            {"asset_id": asset_id},
        )

        nodes: dict[str, dict[str, Any]] = {}
        edges: dict[tuple[str, str, str], dict[str, Any]] = {}

        for row in root_rows:
            node = row.get("node")
            if node and node.get("id"):
                nodes[node["id"]] = node

        for row in rows:
            for node in row.get("nodes", []):
                if node.get("id"):
                    nodes[node["id"]] = node
            for edge in row.get("edges", []):
                key = (edge["source"], edge["target"], edge["relationship"])
                edges[key] = edge

        return {"nodes": list(nodes.values()), "edges": list(edges.values())}

    def _traverse(self, asset_id: str, direction: str) -> list[dict[str, Any]]:
        pattern = (
            "(root:LineageNode {id: $asset_id})-[*1..5]->(other:LineageNode)"
            if direction == "downstream"
            else "(root:LineageNode {id: $asset_id})<-[*1..5]-(other:LineageNode)"
        )
        query = f"""
        MATCH p = {pattern}
        WITH nodes(p) AS ns, relationships(p) AS rs
        UNWIND rs AS rel
        WITH ns, rel, startNode(rel) AS source, endNode(rel) AS target
        RETURN
            [n IN ns | n {{.id, .name, .type, .metadata_json}}] AS nodes,
            collect(DISTINCT {{
                source: source.id,
                target: target.id,
                relationship: type(rel),
                source_name: source.name,
                target_name: target.name
            }}) AS edges
        """
        return self.run_query(query, {"asset_id": asset_id})

    @staticmethod
    def _safe_relationship(relationship: str) -> str:
        rel = "".join(ch if ch.isalnum() else "_" for ch in relationship.upper())
        return rel or "FLOWS_TO"

    @staticmethod
    def _safe_label(label: str) -> str:
        safe = "".join(ch for ch in label.title() if ch.isalnum())
        return safe or "Asset"


_client: Neo4jClient | InMemoryNeo4j | None = None


def get_neo4j() -> Neo4jClient | InMemoryNeo4j:
    global _client
    if _client is not None:
        return _client

    try:
        _client = Neo4jClient()
    except Exception as exc:
        logger.warning("Neo4j unavailable, using in-memory lineage graph: %s", exc)
        _client = InMemoryNeo4j()
    return _client


def close_neo4j() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None
