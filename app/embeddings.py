from langchain_ollama import OllamaEmbeddings

from app.cache_valkey import get_json, make_key, set_json
from app.config import CACHE_TTL_EMBED_SECONDS, OLLAMA_BASE_URL

_EMBED_MODEL = "nomic-embed-text"
_embedder = OllamaEmbeddings(model=_EMBED_MODEL, base_url=OLLAMA_BASE_URL)


def embed_text(text: str):
    key = make_key("embed", ["embed", _EMBED_MODEL, text])
    cached = get_json(key)
    if cached is not None:
        return cached

    vec = _embedder.embed_query(text)
    set_json(key, vec, CACHE_TTL_EMBED_SECONDS)
    return vec
