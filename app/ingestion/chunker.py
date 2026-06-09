def chunk_text(text: str, *, chunk_size: int = 800, chunk_overlap: int = 150) -> list[str]:
    """
    Lightweight text chunker with overlap.
    Avoids external deps (LangChain) to keep Docker builds stable/small.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be > 0")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap must be >= 0")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be < chunk_size")

    text = (text or "").strip()
    if not text:
        return []

    chunks: list[str] = []
    step = chunk_size - chunk_overlap
    start = 0
    n = len(text)

    while start < n:
        end = min(n, start + chunk_size)
        # Prefer breaking on whitespace/newline near the end for cleaner chunks.
        if end < n:
            window = text[start:end]
            cut = max(window.rfind("\n"), window.rfind(" "))
            if cut > int(chunk_size * 0.6):
                end = start + cut

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= n:
            break
        start += step

    return chunks
