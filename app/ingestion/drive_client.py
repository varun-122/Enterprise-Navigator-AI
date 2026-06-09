import os

from google.oauth2 import service_account
from googleapiclient.discovery import build

from app.config import DRIVE_SA_JSON

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

def get_drive():
    if not os.path.isfile(DRIVE_SA_JSON):
        raise RuntimeError(
            f"Drive credentials file not found (or not a file): {DRIVE_SA_JSON}. "
            "If running Docker, ensure ./service_account.json exists before `docker compose up`."
        )
    creds = service_account.Credentials.from_service_account_file(
        DRIVE_SA_JSON, scopes=SCOPES
    )
    return build("drive", "v3", credentials=creds)
