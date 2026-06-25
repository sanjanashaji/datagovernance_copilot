"""Sentence Transformers embedding service."""

from functools import lru_cache
import hashlib
import logging
import math
from typing import Any

import numpy as np

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache
def _load_model() -> Any:
    from sentence_transformers import SentenceTransformer

    settings = get_settings()
    return SentenceTransformer(settings.embedding_model)


def embed_text(text: str) -> list[float]:
    try:
        model = _load_model()
        vector = model.encode(text, normalize_embeddings=True)
        return vector.tolist()
    except Exception as exc:
        logger.warning("Falling back to deterministic embeddings: %s", exc)
        return _fallback_embed(text)


def embed_batch(texts: list[str]) -> list[list[float]]:
    try:
        model = _load_model()
        vectors = model.encode(texts, normalize_embeddings=True)
        return np.asarray(vectors).tolist()
    except Exception as exc:
        logger.warning("Falling back to deterministic batch embeddings: %s", exc)
        return [_fallback_embed(text) for text in texts]


def build_search_document(name: str, asset_type: str, description: str | None, columns: list[str]) -> str:
    parts = [f"Name: {name}", f"Type: {asset_type}"]
    if description:
        parts.append(f"Description: {description}")
    if columns:
        parts.append(f"Columns: {', '.join(columns)}")
    return " | ".join(parts)


def _fallback_embed(text: str) -> list[float]:
    settings = get_settings()
    dimension = max(settings.embedding_dimension, 8)
    vector = [0.0] * dimension

    for index, token in enumerate(text.lower().split()):
        digest = hashlib.sha256(f"{index}:{token}".encode("utf-8")).digest()
        slot = int.from_bytes(digest[:4], "big") % dimension
        value = (int.from_bytes(digest[4:8], "big") / 2**32) - 0.5
        vector[slot] += value

    norm = math.sqrt(sum(component * component for component in vector))
    if norm == 0:
        vector[0] = 1.0
        return vector
    return [component / norm for component in vector]
