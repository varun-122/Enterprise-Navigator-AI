import os
from dotenv import load_dotenv
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
PROJECT_ID = os.getenv("GCP_PROJECT_ID")
LOCATION = os.getenv("GCP_LOCATION")

VECTOR_COLLECTION = "drive_docs"
TENANT_ID = "default"

TOP_K = int(os.getenv("TOP_K", 5))
MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", 2048))

# Qdrant (Docker/remote) configuration
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

# Google Drive auth
DRIVE_SA_JSON = os.getenv("DRIVE_SA_JSON")
DRIVE_FOLDER_ID = os.getenv("DRIVE_FOLDER_ID")


# Ingestion scheduler
INGEST_INTERVAL_SECONDS = int(os.getenv("INGEST_INTERVAL_SECONDS", 3600))

# Exact cache (Valkey / Redis-compatible)
VALKEY_URL = os.getenv("VALKEY_URL", "redis://localhost:6379/0")

# Postgres Database
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://chatbot_user:chatbot_password@db:5432/Enterprise-Navigator-Chatbot")
CACHE_NAMESPACE = os.getenv("CACHE_NAMESPACE", "v1")
CACHE_TTL_EMBED_SECONDS = int(os.getenv("CACHE_TTL_EMBED_SECONDS", 7 * 24 * 3600))
CACHE_TTL_ANSWER_SECONDS = int(os.getenv("CACHE_TTL_ANSWER_SECONDS", 24 * 3600))

# Semantic cache (Qdrant)
SEMANTIC_CACHE_MIN_SCORE = float(os.getenv("SEMANTIC_CACHE_MIN_SCORE", 0.9))
SEMANTIC_CACHE_TTL_SECONDS = int(os.getenv("SEMANTIC_CACHE_TTL_SECONDS", 24 * 3600))

# Ollama
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
