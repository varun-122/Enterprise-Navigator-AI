from __future__ import annotations

import io

import pdfplumber


def bytes_to_text(data: bytes, mime_type: str) -> str:
    """
    Convert downloaded/exported bytes to plain text.
    Supports PDFs and text-ish formats (txt/csv).
    """
    if mime_type == "application/pdf":
        return _pdf_to_text(data)

    # Default: treat as text-like
    return _decode_text(data)


def _decode_text(data: bytes) -> str:
    # UTF-8 is typical for Drive exports; keep it resilient.
    return data.decode("utf-8", errors="replace")


def _pdf_to_text(data: bytes) -> str:
    out: list[str] = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            txt = page.extract_text() or ""
            if txt.strip():
                out.append(txt)
    return "\n\n".join(out)
