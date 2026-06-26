"""Health check endpoints."""

import httpx
from fastapi import APIRouter
from redis.asyncio import Redis
from sqlalchemy import text

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.core.neo4j_client import InMemoryNeo4j, get_neo4j
from app.core.qdrant_client import get_qdrant
from app.models.schemas import HealthResponse

router = APIRouter(prefix="/health", tags=["health"])
VERSION = "1.0.0"


async def _check_postgres() -> str:
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return "healthy"
    except Exception as exc:
        return f"unhealthy: {exc}"


async def _check_redis() -> str:
    settings = get_settings()
    try:
        client = Redis.from_url(settings.redis_url)
        await client.ping()
        await client.aclose()
        return "healthy"
    except Exception as exc:
        return f"unhealthy: {exc}"


def _check_neo4j() -> str:
    try:
        client = get_neo4j()
        if isinstance(client, InMemoryNeo4j):
            return "fallback: using in-memory lineage graph"
        client.run_query("RETURN 1 AS ok")
        return "healthy"
    except Exception as exc:
        return f"unhealthy: {exc}"


def _check_qdrant() -> str:
    try:
        get_qdrant().client.get_collections()
        return "healthy"
    except Exception as exc:
        return f"unhealthy: {exc}"


@router.get("", response_model=HealthResponse)
@router.get("/", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    services = {
        "postgres": await _check_postgres(),
        "redis": await _check_redis(),
        "neo4j": _check_neo4j(),
        "qdrant": _check_qdrant(),
    }
    status = "healthy" if all(v == "healthy" for v in services.values()) else "degraded"
    return HealthResponse(status=status, version=VERSION, services=services)
