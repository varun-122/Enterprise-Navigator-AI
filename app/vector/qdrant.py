from __future__ import annotations
import uuid
from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct
from qdrant_client.http.models import Filter, FieldCondition, MatchValue

from app.config import QDRANT_API_KEY, QDRANT_URL, VECTOR_COLLECTION, TENANT_ID

_DOC_VECTOR_SIZE = 768
_STATE_VECTOR_SIZE = 1
_STATE_COLLECTION = "ingestion_state"
_SEM_CACHE_COLLECTION = "llm_semantic_cache"
_SEM_CACHE_VECTOR_SIZE = 768


# ...existing code...

# helper to make a deterministic UUID from arbitrary string IDs
def _deterministic_uuid(id_str: str) -> str:
    # Use UUID5 with a fixed namespace so the same input -> same UUID
    return str(uuid.uuid5(uuid.NAMESPACE_URL, id_str))

@lru_cache(maxsize=1)
def _client() -> QdrantClient:
    return QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)


def _collection_exists(name: str) -> bool:
    c = _client()
    try:
        return bool(c.collection_exists(name))
    except Exception:
        # Older client fallback
        try:
            c.get_collection(name)
            return True
        except Exception:
            return False


@lru_cache(maxsize=1)
def _ensure_collections() -> None:
    c = _client()

    if not _collection_exists(VECTOR_COLLECTION):
        c.create_collection(
            collection_name=VECTOR_COLLECTION,
            vectors_config=VectorParams(size=_DOC_VECTOR_SIZE, distance=Distance.COSINE),
        )

    if not _collection_exists(_STATE_COLLECTION):
        c.create_collection(
            collection_name=_STATE_COLLECTION,
            vectors_config=VectorParams(size=_STATE_VECTOR_SIZE, distance=Distance.COSINE),
        )

    if not _collection_exists(_SEM_CACHE_COLLECTION):
        c.create_collection(
            collection_name=_SEM_CACHE_COLLECTION,
            vectors_config=VectorParams(size=_SEM_CACHE_VECTOR_SIZE, distance=Distance.COSINE),
        )


# Backwards-compatible API used by existing code
def upsert(id: str, vector: list[float], payload: dict) -> None:
    """
    Upsert a document chunk.
    Automatically converts the string ID (e.g., 'file-chunk-0') to a valid UUID.
    """
    _ensure_collections()
    # FIX: Convert arbitrary string ID to a deterministic UUID
    real_id = _deterministic_uuid(id)
    _client().upsert(
        collection_name=VECTOR_COLLECTION,
        points=[PointStruct(id=real_id, vector=vector, payload=payload)],
    )


def search(query_vector: list[float], limit: int = 5):
    _ensure_collections()
    client = _client()
    # Use client.search which accepts   query_vector on this qdrant-client version.
    results = client.query_points(
        collection_name=VECTOR_COLLECTION,
        query=query_vector,
        query_filter=Filter(
            must=[
                FieldCondition(
                    key="tenant_id",
                    match=MatchValue(value=TENANT_ID),
                )
            ]
        ),
        limit=limit,
        with_payload=True,
    )
    return results.points


# Ingestion state helpers (used to skip unchanged files)
# ...existing code...
def get_ingested_modified_time(file_id: str) -> str | None:
    """
    Returns last ingested Drive `modifiedTime` for a file_id, if present.
    """
    _ensure_collections()
    norm_id = _deterministic_uuid(file_id)
    hits = _client().retrieve(collection_name=_STATE_COLLECTION, ids=[norm_id], with_payload=True)
    if not hits:
        return None
    payload = hits[0].payload or {}
    return payload.get("modifiedTime")

# ...existing code...
def set_ingested_modified_time(file_id: str, modified_time: str, payload: dict | None = None) -> None:
    """
    Upserts ingestion state for file_id. Vector is a dummy 1-dim value.
    """
    _ensure_collections()
    p = dict(payload or {})
    p["modifiedTime"] = modified_time
    norm_id = _deterministic_uuid(file_id)
    _client().upsert(
        collection_name=_STATE_COLLECTION,
        points=[PointStruct(id=norm_id, vector=[0.0], payload=p)],
    )


def semantic_cache_upsert(id: str, vector: list[float], payload: dict) -> None:
    _ensure_collections()
    # FIX: Ensure cache IDs are also valid UUIDs
    real_id = _deterministic_uuid(id)
    _client().upsert(
        collection_name=_SEM_CACHE_COLLECTION,
        points=[PointStruct(id=real_id, vector=vector, payload=payload)],
    )


# ...existing code...
def semantic_cache_search(query_vector: list[float], tenant_id: str, context_key: str, limit: int = 1):
    _ensure_collections()
    client = _client()
    results = client.query_points(
        collection_name=_SEM_CACHE_COLLECTION,
        query=query_vector,
        query_filter=Filter(
            must=[
                FieldCondition(key="tenant_id", match=MatchValue(value=tenant_id)),
                FieldCondition(key="context_key", match=MatchValue(value=context_key)),
            ]
        ),
        limit=limit,
    )
    return results.points
