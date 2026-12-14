"""Cloud backup and restore. Cluster-internal only. No login and no dashboard."""

from __future__ import annotations

import hmac
import logging
import os

from fastapi import FastAPI, HTTPException, Request

from app import cloud_upload

log = logging.getLogger("apphub.backup")
logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(message)s")

TOKEN = os.environ.get("BACKUP_SERVICE_TOKEN", "").strip()

app = FastAPI(title="AppHub Backup")


def require_token(request: Request) -> None:
    supplied = request.headers.get("x-backup-token", "")
    if not TOKEN or not hmac.compare_digest(supplied, TOKEN):
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/healthz")
def healthz() -> dict[str, bool]:
    return {"ok": True}


@app.get("/readyz")
def readyz() -> dict[str, bool]:
    return {"ok": True}


@app.get("/internal/status")
def status(request: Request) -> dict[str, str | bool]:
    require_token(request)
    enabled = cloud_upload.is_cloud_enabled()
    return {
        "cloud": enabled,
        "aws": enabled,
        "backup_storage_label": cloud_upload.get_backup_storage_label(),
    }


@app.post("/internal/push")
async def push(request: Request) -> dict[str, bool | str]:
    require_token(request)
    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Expected a JSON object")
    ok, err = cloud_upload.push_snapshot(
        list(body.get("apps") or []),
        list(body.get("sections") or []),
        list(body.get("icons") or []),
    )
    if not ok:
        label = cloud_upload.get_backup_storage_label()
        raise HTTPException(status_code=500, detail=f"Backup to {label} failed: {err}")
    return {"ok": True, "backup_storage_label": cloud_upload.get_backup_storage_label()}


@app.post("/internal/fetch")
def fetch(request: Request) -> dict[str, object]:
    require_token(request)
    payload, err = cloud_upload.fetch_snapshot()
    if err:
        label = cloud_upload.get_backup_storage_label()
        raise HTTPException(status_code=500, detail=f"Restore from {label} failed: {err}")
    return {"ok": True, "payload": payload or {}, "backup_storage_label": cloud_upload.get_backup_storage_label()}


cloud_upload.log_cloud_config()
