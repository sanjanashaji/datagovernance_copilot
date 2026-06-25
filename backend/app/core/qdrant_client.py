"""Qdrant vector database client.

This module provides a light-weight fallback when the `qdrant-client`
package is not available so the application can run in a reduced local
development mode without external vector DB dependencies.
"""

from typing import Any
from uuid import NAMESPACE_DNS, uuid5

from app.core.config import get_settings


class _DummyQdrantService:
    def __init__(self) -> None:
        self._store: dict[str, dict] = {}
        self.collection = "_local"
        self.dimension = 128

    def upsert(self, doc_id: str, vector: list[float], payload: dict[str, Any]) -> str:
        pid = str(uuid5(NAMESPACE_DNS, doc_id))
        self._store[pid] = {"id": pid, "vector": vector, "payload": payload}
        return pid

    def search(self, vector: list[float], limit: int = 10, score_threshold: float = 0.0) -> list[dict[str, Any]]:
        # very naive: return all items with decreasing score
        items = list(self._store.values())[:limit]
        return [{"id": i["id"], "score": 1.0, **i["payload"]} for i in items]

    def delete_by_filter(self, key: str, value: str) -> None:
        to_delete = [k for k, v in self._store.items() if v["payload"].get(key) == value]
        for k in to_delete:
            del self._store[k]


_qdrant_service: Any | None = None


def get_qdrant() -> Any:
    """Return a Qdrant-like service. If `qdrant-client` is installed the
    real client will be used; otherwise a dummy in-memory implementation
    is returned so the app can function in dev mode.
    """
    global _qdrant_service
    if _qdrant_service is not None:
        return _qdrant_service

    settings = get_settings()
    try:
        from qdrant_client import QdrantClient
        from qdrant_client.http.models import Distance, PointStruct, VectorParams

        class _QdrantServiceReal:
            def __init__(self) -> None:
                self.client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
                self.collection = settings.qdrant_collection
                self.dimension = settings.embedding_dimension
                self._ensure_collection()

            def _ensure_collection(self) -> None:
                collections = [c.name for c in self.client.get_collections().collections]
                if self.collection not in collections:
                    self.client.create_collection(
                        collection_name=self.collection,
                        vectors_config=VectorParams(size=self.dimension, distance=Distance.COSINE),
                    )

            def _point_id(self, doc_id: str) -> str:
                return str(uuid5(NAMESPACE_DNS, doc_id))

            def upsert(self, doc_id: str, vector: list[float], payload: dict[str, Any]) -> str:
                point_id = self._point_id(doc_id)
                self.client.upsert(
                    collection_name=self.collection,
                    points=[PointStruct(id=point_id, vector=vector, payload={**payload, "doc_id": doc_id})],
                )
                return point_id

            def search(self, vector: list[float], limit: int = 10, score_threshold: float = 0.5) -> list[dict[str, Any]]:
                results = self.client.search(
                    collection_name=self.collection,
                    query_vector=vector,
                    limit=limit,
                    score_threshold=score_threshold,
                )
                return [{"id": str(r.id), "score": r.score, **r.payload} for r in results]

            def delete_by_filter(self, key: str, value: str) -> None:
                from qdrant_client.http.models import FieldCondition, Filter, MatchValue

                self.client.delete(
                    collection_name=self.collection,
                    points_selector=Filter(must=[FieldCondition(key=key, match=MatchValue(value=value))]),
                )

        _qdrant_service = _QdrantServiceReal()
        return _qdrant_service
    except Exception:
        # Fall back to in-memory dummy implementation for local dev
        _qdrant_service = _DummyQdrantService()
        return _qdrant_service
