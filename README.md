# Enterprise-Navigator-AI — Google Drive RAG Chatbot

A Retrieval-Augmented Generation (RAG) chatbot that answers questions from your **Google Drive** documents using **Gemini** as the LLM, **Ollama (nomic-embed-text)** for embeddings, and **Qdrant** as the vector store.

---

## System Overview

```
User Question
     │
     ▼
 FastAPI /chat
     │
     ▼
 Embed question          ← Ollama (nomic-embed-text)
     │
     ▼
 Semantic cache check    ← Qdrant (llm_semantic_cache)
     │  (cache miss)
     ▼
 Vector search           ← Qdrant (drive_docs)
     │
     ▼
 Build prompt + Generate ← Gemini 2.5 Flash
     │
     ▼
 Cache answer + Return
```

### Components

| Component           | Technology                   | Purpose                                   |
| ------------------- | ---------------------------- | ----------------------------------------- |
| **API Server**      | FastAPI + Uvicorn            | REST API, `/chat` endpoint                |
| **LLM**             | Gemini 2.5 Flash (Google AI) | Answer generation                         |
| **Embeddings**      | Ollama `nomic-embed-text`    | Text → vector conversion                  |
| **Vector DB**       | Qdrant                       | Document search + semantic cache          |
| **Cache**           | Valkey (Redis-compatible)    | Embedding + answer exact cache            |
| **Document Source** | Google Drive                 | PDF, TXT, DOCX, Google Docs/Sheets/Slides |

### Qdrant Collections

| Collection           | Purpose                                      |
| -------------------- | -------------------------------------------- |
| `drive_docs`         | Chunked document embeddings (768-dim)        |
| `ingestion_state`    | Tracks last ingested `modifiedTime` per file |
| `llm_semantic_cache` | Caches LLM answers by semantic similarity    |

### Ingestion Pipeline

On startup (and every `INGEST_INTERVAL_SECONDS`), the app:

1. Lists all files in the configured Google Drive folder
2. Skips files whose `modifiedTime` hasn't changed (incremental)
3. Extracts text (PDF via `pdfplumber`, plain text, Google Docs/Sheets/Slides via export)
4. Chunks the text and embeds each chunk with `nomic-embed-text`
5. Upserts vectors into Qdrant

You can also trigger ingestion manually:

```bash
# Docker
docker compose run --rm app python scripts/ingest_drive.py

# Local
python scripts/ingest_drive.py
```

---

## Prerequisites

- **Python 3.11+**
- **Google API Key** with Gemini access → [Get one here](https://aistudio.google.com/app/apikey)
- **Google Service Account JSON** with Google Drive API enabled
- **Ollama** installed and running with `nomic-embed-text` pulled
- **Docker + Docker Compose** (for Docker deployment)

---

## Environment Variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

| Variable                     | Required | Default                           | Description                                         |
| ---------------------------- | -------- | --------------------------------- | --------------------------------------------------- |
| `GOOGLE_API_KEY`             | ✅       | —                                 | Gemini API key                                      |
| `DRIVE_FOLDER_ID`            | ✅       | —                                 | Google Drive folder ID to ingest from               |
| `DRIVE_SA_JSON`              | ✅       | `service_account.json`            | Path to service account JSON                        |
| `QDRANT_URL`                 |          | `http://localhost:6333/dashboard` | Qdrant instance URL                                 |
| `VALKEY_URL`                 |          | `redis://localhost:6379/0`        | Valkey/Redis URL                                    |
| `OLLAMA_BASE_URL`            |          | `http://localhost:11434`          | Ollama server URL                                   |
| `INGEST_INTERVAL_SECONDS`    |          | `3600`                            | How often to re-ingest Drive (seconds)              |
| `TOP_K`                      |          | `5`                               | Number of document chunks retrieved per query       |
| `MAX_OUTPUT_TOKENS`          |          | `2048`                            | Max tokens in LLM response                          |
| `CACHE_NAMESPACE`            |          | `v1`                              | Cache key namespace (bump to invalidate all caches) |
| `CACHE_TTL_EMBED_SECONDS`    |          | `604800`                          | Embedding cache TTL (7 days)                        |
| `CACHE_TTL_ANSWER_SECONDS`   |          | `86400`                           | Answer cache TTL (1 day)                            |
| `SEMANTIC_CACHE_MIN_SCORE`   |          | `0.9`                             | Minimum cosine similarity to use a cached answer    |
| `SEMANTIC_CACHE_TTL_SECONDS` |          | `86400`                           | Semantic cache TTL (1 day)                          |

---

## Google Service Account Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project (or use an existing one)
3. Enable the **Google Drive API**
4. Go to **IAM & Admin → Service Accounts** → Create a service account
5. Download the JSON key and save it as `service_account.json` in the project root
6. Share your Google Drive folder with the service account's email address (Viewer access is enough)

---

## Deployment: Docker (Recommended)

### 1. Clone and configure

```bash
git clone <repo-url>
cd Enterprise-Navigator-AI
cp .env.example .env
# Edit .env with your GOOGLE_API_KEY and DRIVE_FOLDER_ID
```

### 2. Add your service account

Place your Google service account JSON at the project root:

```
Enterprise-Navigator-AI/
└── service_account.json   ← here
```

### 3. Ensure Ollama is running with the required model

```bash
# Install Ollama: https://ollama.com/download
ollama pull nomic-embed-text
ollama serve   # if not already running as a service
```

### 4. Start all services

```bash
docker compose up --build -d
```

This starts:

- `Enterprise-Navigator-AI-app-1` — FastAPI app on port `8000`
- `Enterprise-Navigator-AI-qdrant-1` — Qdrant on port `6333`
- `Enterprise-Navigator-AI-valkey-1` — Valkey on port `6379`

The app connects to Ollama running on your host via `host.docker.internal:11434`.

### 5. Trigger initial ingestion (optional)

The app auto-ingests on startup. To run it manually:

```bash
docker compose run --rm app python scripts/ingest_drive.py
```

### 6. Test the API

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the HR leave policy?"}'
```

Or open the interactive docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### Useful Docker commands

```bash
# View logs
docker compose logs -f app

# Stop all services
docker compose down

# Stop and remove all data volumes (full reset)
docker compose down -v

# Rebuild after code changes
docker compose up --build -d
```

---

## Deployment: Local (Development)

### 1. Clone and configure

```bash
git clone <repo-url>
cd Enterprise-Navigator-AI
cp .env.example .env
# Edit .env — set QDRANT_URL=http://localhost:6333, VALKEY_URL=redis://localhost:6379/0
```

### 2. Add your service account

```
Enterprise-Navigator-AI/
└── service_account.json
```

### 3. Install Ollama and pull the embedding model

```bash
# Install from https://ollama.com/download, then:
ollama pull nomic-embed-text
```

### 4. Start Qdrant

```bash
docker run -d -p 6333:6333 qdrant/qdrant
```

### 5. Start Valkey (Redis-compatible)

```bash
docker run -d -p 6379:6379 valkey/valkey
```

### 6. Create a Python virtual environment and install dependencies

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 7. Run the app

```bash
export PYTHONPATH=$(pwd)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 8. Trigger ingestion

```bash
python scripts/ingest_drive.py
```

### 9. Test

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "Summarise the Finance Policy"}'
```

---

## API Reference

### `POST /chat`

Ask a question against your ingested documents.

**Request:**

```json
{
  "question": "What is the IT security password policy?"
}
```

**Response:**

```json
{
  "answer": "According to the IT Security Policy, passwords must be at least 12 characters long..."
}
```

### `GET /docs`

Interactive Swagger UI — [http://localhost:8000/docs](http://localhost:8000/docs)

---

## Project Structure

```
Enterprise-Navigator-AI/
├── app/
│   ├── main.py                  # FastAPI app + ingestion scheduler
│   ├── config.py                # All env var configuration
│   ├── embeddings.py            # Ollama nomic-embed-text wrapper
│   ├── api/
│   │   └── chat.py              # POST /chat endpoint
│   ├── agent/
│   │   ├── orchestrator.py      # RAG pipeline (embed → search → generate)
│   │   ├── gemini.py            # Gemini LLM wrapper with answer cache
│   │   └── prompt.py            # System prompt builder
│   ├── ingestion/
│   │   ├── ingest.py            # Main ingestion loop
│   │   ├── drive_client.py      # Google Drive auth
│   │   ├── drive_fetch.py       # File listing + download
│   │   ├── extract_text.py      # PDF / text extraction
│   │   ├── chunker.py           # Text chunking
│   │   └── indexer.py           # Embed + upsert to Qdrant
│   ├── vector/
│   │   └── qdrant.py            # Qdrant client, search, semantic cache
│   └── cache_valkey.py          # Valkey exact cache helpers
├── scripts/
│   └── ingest_drive.py          # Manual ingestion script
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── service_account.json         # ← you provide this (not committed)
```

---

## Troubleshooting

| Problem                                      | Fix                                                                                                             |
| -------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `ModuleNotFoundError: No module named 'app'` | Ensure `PYTHONPATH=/app` is set (already in Dockerfile) or run `export PYTHONPATH=$(pwd)` locally               |
| `model not found` (Ollama)                   | Run `ollama pull nomic-embed-text` on the host                                                                  |
| `Drive credentials file not found`           | Check `service_account.json` exists and is mounted correctly                                                    |
| `ingested: 0, skipped: N`                    | Files already ingested and unchanged. Delete Qdrant volume to force re-ingest: `docker compose down -v`         |
| Embedding dimension mismatch                 | If you switched embedding models, clear Qdrant: `docker compose down -v && docker compose up -d` then re-ingest |
| Port `11434` already in use                  | Ollama is already running on host — this is expected and correct                                                |
