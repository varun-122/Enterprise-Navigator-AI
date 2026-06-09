from app.ingestion.ingest import ingest_once


def ingest():
    return ingest_once()

if __name__ == "__main__":
    print(ingest())
