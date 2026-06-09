from fastapi import FastAPI
from app.api.chat import router
import asyncio
import logging

from app.config import INGEST_INTERVAL_SECONDS
from app.ingestion.ingest import ingest_once
from app.database import init_db

app = FastAPI(title="Gemini Drive Chatbot")
app.include_router(router)

log = logging.getLogger("ingestion")


async def _ingestion_loop() -> None:
    # Run once shortly after startup, then on a fixed interval.
    await asyncio.sleep(1)
    while True:
        try:
            result = await asyncio.to_thread(ingest_once)
            log.info("ingestion_complete %s", result)
        except Exception as e:
            # If creds are missing/mis-mounted in Docker, don't spam logs forever.
            msg = str(e)
            if "Drive credentials file not found" in msg:
                log.error("%s; stopping scheduled ingestion.", msg)
                return
            log.exception("ingestion_failed")
        await asyncio.sleep(max(60, INGEST_INTERVAL_SECONDS))


@app.on_event("startup")
async def _startup_ingestion() -> None:
    init_db()
    asyncio.create_task(_ingestion_loop())
