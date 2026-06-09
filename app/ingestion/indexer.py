from app.vector.qdrant import upsert
from app.config import TENANT_ID

def index_chunks(
    chunks,
    embed_fn,
    source,
    *,
    source_id: str | None = None,
    mime_type: str | None = None,
    modified_time: str | None = None,
):
    sid = source_id or source

    for i, chunk in enumerate(chunks):
        raw_vec = embed_fn(chunk)

        # 🔥 CRITICAL FIX: convert to pure Python floats
        vector = [float(x) for x in raw_vec]

        print(f"🔢 Embedding size for {source} chunk {i}: {len(vector)}")

        payload = {
            "text": chunk,
            "tenant_id": TENANT_ID,
            "source": source,
            "source_id": sid,
        }

        if mime_type is not None:
            payload["mimeType"] = mime_type
        if modified_time is not None:
            payload["modifiedTime"] = modified_time

        upsert(
            id=f"{sid}-{i}",
            vector=vector,
            payload=payload,
        )
