from __future__ import annotations

from app.embeddings import embed_text
from app.ingestion.chunker import chunk_text
from app.ingestion.drive_client import get_drive
from app.ingestion.drive_fetch import (
    MIME_DOC,
    MIME_SHEET,
    MIME_SLIDE,
    download_bytes,
    export_bytes,
    list_files,
)
from app.ingestion.extract_text import bytes_to_text
from app.ingestion.indexer import index_chunks
from app.vector.qdrant import get_ingested_modified_time, set_ingested_modified_time


def ingest_once(embed_fn=embed_text) -> dict:
    print("🔥 INGESTION STARTED")
    """
    Incremental ingestion:
    - lists Drive files
    - skips files where Drive `modifiedTime` matches stored ingestion state
    - extracts text, chunks, embeds, indexes
    - updates ingestion state
    """
    drive = get_drive()

    scanned = 0
    ingested = 0
    skipped = 0
    errors: list[dict] = []

    for f in list_files(drive):
        
        scanned += 1
        file_id = f["id"]
        name = f.get("name") or file_id
        mime_type = f.get("mimeType") or ""
        modified_time = f.get("modifiedTime") or ""

        print(f"📄 Processing: {name} ({mime_type})")

        last = get_ingested_modified_time(file_id)
        if last and modified_time and last == modified_time:
            skipped += 1
            continue

        try:
            text = _fetch_text(drive, file_id, mime_type)
            if not text.strip():
                # Still mark state so we don't re-fetch empty files every run
                set_ingested_modified_time(
                    file_id,
                    modified_time,
                    payload={"name": name, "mimeType": mime_type},
                )
                skipped += 1
                continue

            chunks = chunk_text(text)
            index_chunks(
                chunks,
                embed_fn,
                name,
                source_id=file_id,
                mime_type=mime_type,
                modified_time=modified_time,
            )
            set_ingested_modified_time(
                file_id,
                modified_time,
                payload={"name": name, "mimeType": mime_type},
            )
            ingested += 1
            print(f"✅ Indexed {len(chunks)} chunks from {name}")
        except Exception as e:
            # FIX: Print the full error to console so you can see it
            print(f"   ❌ ERROR processing {name}: {str(e)}")
            errors.append({"file_id": file_id, "name": name, "error": str(e)})

    return {
        "scanned": scanned,
        "ingested": ingested,
        "skipped": skipped,
        "errors": errors,
    }


def _fetch_text(drive, file_id: str, mime_type: str) -> str:
    # Google-native -> export
    if mime_type == MIME_DOC:
        data = export_bytes(drive, file_id, "text/plain")
        return bytes_to_text(data, "text/plain")

    if mime_type == MIME_SHEET:
        data = export_bytes(drive, file_id, "text/csv")
        return bytes_to_text(data, "text/csv")

    if mime_type == MIME_SLIDE:
        # Slides don't reliably export to text; export to PDF and extract.
        data = export_bytes(drive, file_id, "application/pdf")
        return bytes_to_text(data, "application/pdf")

    # Non-native files -> download
    data = download_bytes(drive, file_id)
    return bytes_to_text(data, mime_type)
