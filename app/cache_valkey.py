from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from typing import Any

import redis

from app.config import CACHE_NAMESPACE, VALKEY_URL


@lru_cache(maxsize=1)
def _client() -> redis.Redis:
    # Valkey is Redis-compatible; redis-py works fine.
    return redis.Redis.from_url(VALKEY_URL, decode_responses=True, socket_timeout=2)


def _hash(parts: list[str]) -> str:
    raw = "|".join(parts).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def make_key(prefix: str, parts: list[str]) -> str:
    return f"{CACHE_NAMESPACE}:{prefix}:{_hash(parts)}"


def get_json(key: str):
    v = _client().get(key)
    return None if v is None else json.loads(v)


def set_json(key: str, value: Any, ttl_seconds: int) -> None:
    _client().set(key, json.dumps(value), ex=int(ttl_seconds))
