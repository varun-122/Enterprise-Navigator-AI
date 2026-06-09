from __future__ import annotations

import io
from typing import Any
from app.config import DRIVE_FOLDER_ID
from googleapiclient.http import MediaIoBaseDownload


MIME_FOLDER = "application/vnd.google-apps.folder"
MIME_DOC = "application/vnd.google-apps.document"
MIME_SHEET = "application/vnd.google-apps.spreadsheet"
MIME_SLIDE = "application/vnd.google-apps.presentation"


def list_files(drive: Any):
    """
    Yields Drive files (non-folders, not trashed) with metadata required for ingestion.
    """
    page_token = None
    while True:
        resp = (
            drive.files()
            .list(
                q=(
                    f"'{DRIVE_FOLDER_ID}' in parents "
                    "and trashed=false "
                    "and mimeType!='application/vnd.google-apps.folder'"
                ),
                fields="nextPageToken, files(id, name, mimeType, modifiedTime)",
                pageToken=page_token,
                pageSize=1000,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            )
            .execute()
        )
        for f in resp.get("files", []):
            yield f
        page_token = resp.get("nextPageToken")
        
        if not page_token:
            break


def download_bytes(drive: Any, file_id: str) -> bytes:
    """
    Downloads a non-Google-native file via `get_media`.
    """
    request = drive.files().get_media(fileId=file_id)
    fh = io.BytesIO()
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return fh.getvalue()


def export_bytes(drive: Any, file_id: str, export_mime: str) -> bytes:
    """
    Exports a Google-native file via `export_media`.
    """
    request = drive.files().export_media(fileId=file_id, mimeType=export_mime)
    fh = io.BytesIO()
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return fh.getvalue()
