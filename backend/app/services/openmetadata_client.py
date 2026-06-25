"""OpenMetadata integration client."""

from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings


class OpenMetadataClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.openmetadata_host.rstrip("/")
        self.token = settings.openmetadata_api_token
        self.headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    async def _get(self, path: str, params: dict | None = None) -> Any:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.base_url}{path}",
                headers=self.headers,
                params=params,
            )
            response.raise_for_status()
            return response.json()

    async def health(self) -> bool:
        try:
            await self._get("/api/v1/system/version")
            return True
        except Exception:
            return False

    async def search_tables(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        try:
            data = await self._get(
                "/api/v1/search/query",
                params={"q": query, "index": "table_search_index", "from": 0, "size": limit},
            )
            hits = data.get("hits", {}).get("hits", [])
            return [hit.get("_source", {}) for hit in hits]
        except Exception:
            return []

    async def get_table(self, fqn: str) -> dict[str, Any] | None:
        try:
            return await self._get(f"/api/v1/tables/name/{fqn}")
        except Exception:
            return None


def get_openmetadata_client() -> OpenMetadataClient:
    return OpenMetadataClient()
