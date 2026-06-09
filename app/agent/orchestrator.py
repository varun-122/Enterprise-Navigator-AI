import hashlib
import time
import uuid

from app.vector.qdrant import search, semantic_cache_search, semantic_cache_upsert
from app.agent.prompt import build_prompt
from app.agent.gemini import generate, generate_with_history
from app.config import (
    SEMANTIC_CACHE_MIN_SCORE,
    SEMANTIC_CACHE_TTL_SECONDS,
    TENANT_ID,
    TOP_K,
)

def answer_question(question, embed_fn, session_id="default_session"):
    query_embedding = embed_fn(question)
    hits = search(query_embedding, TOP_K)

    # Fingerprint the retrieved context so semantic cache stays correct after docs change.
    parts: list[str] = []
    for h in hits:
        p = h.payload or {}
        sid = p.get("source_id") or p.get("source") or str(getattr(h, "id", ""))
        mt = p.get("modifiedTime") or ""
        parts.append(f"{sid}:{mt}")
    parts.sort()
    
    parts.append(f"session:{session_id}")
    context_key = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()

    now = int(time.time())
    for ch in semantic_cache_search(query_embedding, TENANT_ID, context_key, limit=1):
        if getattr(ch, "score", None) is not None and ch.score < SEMANTIC_CACHE_MIN_SCORE:
            continue
        payload = ch.payload or {}
        expires_at = payload.get("expires_at")
        if isinstance(expires_at, int) and expires_at <= now:
            continue
        cached_answer = payload.get("answer")
        if isinstance(cached_answer, str) and cached_answer.strip():
            return cached_answer

    context = "\n".join([(h.payload or {}).get("text", "") for h in hits])
    if session_id == "default_session" or session_id is None:
        answer = generate(build_prompt(context, question))
    else:
        answer = generate_with_history(session_id, context, question)

    semantic_cache_upsert(
        id=str(uuid.uuid4()),
        vector=query_embedding,
        payload={
            "tenant_id": TENANT_ID,
            "context_key": context_key,
            "question": question,
            "answer": answer,
            "created_at": now,
            "expires_at": now + int(SEMANTIC_CACHE_TTL_SECONDS),
        },
    )
    return answer
