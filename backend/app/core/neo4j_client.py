"""Neo4j graph database client for lineage.

Provides a lightweight in-memory fallback when the `neo4j` Python
package is not installed so lineage features remain available in dev.
"""

from contextlib import contextmanager
from typing import Any

from app.core.config import get_settings


class _InMemoryNeo4j:
    def __init__(self) -> None:
        self.nodes: dict[str, dict] = {}
        self.edges: list[dict] = []

    def close(self) -> None:
        return

    @contextmanager
    def session(self):
        yield self

    def run_query(self, query: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        # Very small subset: support simple upsert pattern used by the app
        return []

    def upsert_lineage_node(self, node_id: str, name: str, node_type: str, metadata: dict | None = None) -> None:
        self.nodes[node_id] = {"id": node_id, "name": name, "type": node_type, "metadata": metadata or {}}

    def upsert_lineage_edge(self, source_id: str, target_id: str, relationship: str = "FLOWS_TO") -> None:
        self.edges.append({"source": source_id, "target": target_id, "relationship": relationship})
        def create_organization(self, org_id, name):

    query = """
    MERGE (o:Organization {id:$id})

    SET

    o.name=$name,

    o.updated_at=datetime()

    """

    self.run_query(
        query,
        {
            "id": org_id,
            "name": name,
        },
    )
    def create_dataset(self, asset):

    query = """
    MERGE (d:Dataset {id:$id})

    SET

    d.name=$name,

    d.type=$type,

    d.description=$description,

    d.updated_at=datetime()

    """

    self.run_query(
        query,
        {
            "id": asset.asset_id,
            "name": asset.name,
            "type": asset.asset_type,
            "description": asset.description,
        },
    )
    def create_column(self,dataset_id,column):

    query="""

    MATCH(d:Dataset{id:$dataset})

    MERGE(c:Column{

        dataset:$dataset,

        name:$name

    })

    SET

    c.type=$type,

    c.pii=$pii,

    c.updated_at=datetime()

    MERGE(d)-[:HAS_COLUMN]->(c)

    """

    self.run_query(

        query,

        {

            "dataset":dataset_id,

            "name":column.column_name,

            "type":column.data_type,

            "pii":column.is_pii,

        }

    )
    def connect_org_dataset(self,org,dataset):

    query="""

    MATCH(o:Organization{id:$org})

    MATCH(d:Dataset{id:$dataset})

    MERGE(o)-[:OWNS]->(d)

    """

    self.run_query(

        query,

        {

            "org":org,

            "dataset":dataset

        }

    )
    
    
    

    def get_lineage(self, asset_id: str, direction: str = "both", depth: int = 5) -> dict[str, Any]:
        nodes = list(self.nodes.values())
        edges = [e for e in self.edges if e.get("source") == asset_id or e.get("target") == asset_id]
        return {"root_id": asset_id, "nodes": nodes, "edges": edges}


_neo4j_client: Any | None = None


def get_neo4j() -> Any:
    global _neo4j_client
    if _neo4j_client is not None:
        return _neo4j_client

    settings = get_settings()
    try:
        from neo4j import GraphDatabase

        class _Neo4jReal:
            def __init__(self) -> None:
                self._driver = GraphDatabase.driver(
                    settings.neo4j_uri,
                    auth=(settings.neo4j_user, settings.neo4j_password),
                )

            def close(self) -> None:
                self._driver.close()

            @contextmanager
            def session(self):
                session = self._driver.session()
                try:
                    yield session
                finally:
                    session.close()

            def run_query(self, query: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
                with self.session() as session:
                    result = session.run(query, params or {})
                    return [record.data() for record in result]

            def upsert_lineage_node(self, node_id: str, name: str, node_type: str, metadata: dict | None = None) -> None:
                query = """
                MERGE (n:DataAsset {id: $id})
                SET n.name = $name, n.type = $type, n.metadata = $metadata, n.updated_at = datetime()
                """
                self.run_query(query, {"id": node_id, "name": name, "type": node_type, "metadata": metadata or {}})

            def upsert_lineage_edge(self, source_id: str, target_id: str, relationship: str = "FLOWS_TO") -> None:
                query = f"""
                MATCH (s:DataAsset {{id: $source_id}}), (t:DataAsset {{id: $target_id}})
                MERGE (s)-[r:{relationship}]->(t)
                SET r.updated_at = datetime()
                """
                self.run_query(query, {"source_id": source_id, "target_id": target_id})

            def get_lineage(self, asset_id: str, direction: str = "both", depth: int = 5) -> dict[str, Any]:
                depth = min(max(depth, 1), 10)
                if direction == "upstream":
                    query = f"""
                    MATCH path = (n:DataAsset)-[:FLOWS_TO*1..{depth}]->(target:DataAsset {{id: $id}})
                    UNWIND relationships(path) AS rel
                    RETURN DISTINCT startNode(rel).id AS source, endNode(rel).id AS target,
                           startNode(rel).name AS source_name, endNode(rel).name AS target_name,
                           startNode(rel).type AS source_type, endNode(rel).type AS target_type
                    """
                elif direction == "downstream":
                    query = f"""
                    MATCH path = (source:DataAsset {{id: $id}})-[:FLOWS_TO*1..{depth}]->(n:DataAsset)
                    UNWIND relationships(path) AS rel
                    RETURN DISTINCT startNode(rel).id AS source, endNode(rel).id AS target,
                           startNode(rel).name AS source_name, endNode(rel).name AS target_name,
                           startNode(rel).type AS source_type, endNode(rel).type AS target_type
                    """
                else:
                    query = f"""
                    MATCH (center:DataAsset {{id: $id}})
                    OPTIONAL MATCH path1 = (n:DataAsset)-[:FLOWS_TO*1..{depth}]->(center)
                    OPTIONAL MATCH path2 = (center)-[:FLOWS_TO*1..{depth}]->(m:DataAsset)
                    WITH collect(path1) + collect(path2) AS paths
                    UNWIND paths AS path
                    UNWIND relationships(path) AS rel
                    RETURN DISTINCT startNode(rel).id AS source, endNode(rel).id AS target,
                           startNode(rel).name AS source_name, endNode(rel).name AS target_name,
                           startNode(rel).type AS source_type, endNode(rel).type AS target_type
                    """
                edges = self.run_query(query, {"id": asset_id})
                nodes: dict[str, dict] = {}
                for edge in edges:
                    for prefix in ("source", "target"):
                        nid = edge[f"{prefix}"]
                        if nid and nid not in nodes:
                            nodes[nid] = {
                                "id": nid,
                                "name": edge[f"{prefix}_name"],
                                "type": edge[f"{prefix}_type"],
                            }
                return {"root_id": asset_id, "nodes": list(nodes.values()), "edges": edges}

        _neo4j_client = _Neo4jReal()
        return _neo4j_client
    except Exception:
        _neo4j_client = _InMemoryNeo4j()
        return _neo4j_client
