"""Call the internal backup pod. Cloud keys never live on the app pod."""

from __future__ import annotations

import json
import logging
import os
import time
import urllib.error
import urllib.request
from typing import Any

from fastapi import HTTPException

log = logging.getLogger("apphub")

BACKUP_URL = os.environ.get("BACKUP_URL", "").strip().rstrip("/")
BACKUP_TOKEN = os.environ.get("BACKUP_SERVICE_TOKEN", "").strip()

_status_cache: dict[str, Any] = {"at": 0.0, "data": None}


def configured() -> bool:
    return bool(BACKUP_URL)


def _headers() -> dict[str, str]:
    return {
        "X-Backup-Token": BACKUP_TOKEN,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _call(method: str, path: str, body: dict[str, Any] | None = None, timeout: float = 120) -> dict[str, Any]:
    if not BACKUP_URL:
        raise HTTPException(status_code=400, detail="Cloud backup is disabled")
    if not BACKUP_TOKEN:
        raise HTTPException(status_code=500, detail="BACKUP_SERVICE_TOKEN is empty")
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        f"{BACKUP_URL}{path}",
        data=data,
        headers=_headers(),
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(detail)
            detail = str(parsed.get("detail") or detail)
        except Exception:
            pass
        status = exc.code if exc.code in {400, 401, 404} else 502
        raise HTTPException(status_code=status, detail=detail) from exc
    except Exception as exc:
        log.warning("Backup service %s %s failed: %s", method, path, exc)
        raise HTTPException(status_code=503, detail="Backup service is unavailable") from exc
    if not raw:
        return {}
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise HTTPException(status_code=502, detail="Backup service returned an invalid response")
    return parsed


def status() -> dict[str, Any]:
    """Cloud flag for the page. A down backup pod must not take the page down."""
    if not BACKUP_URL:
        return {"cloud": False, "aws": False, "backup_storage_label": "cloud storage"}
    now = time.monotonic()
    cached = _status_cache["data"]
    if cached is not None and now - _status_cache["at"] < 10:
        return cached
    try:
        data = _call("GET", "/internal/status", timeout=2)
    except HTTPException:
        log.warning("Backup status check failed; Backup/Restore will error until it is back")
        data = {"cloud": True, "aws": True, "backup_storage_label": "cloud storage"}
    _status_cache["at"] = now
    _status_cache["data"] = data
    return data


def push_snapshot(apps: list[dict[str, Any]], sections: list[dict[str, Any]], icons: list[dict[str, Any]]) -> None:
    _call("POST", "/internal/push", {"apps": apps, "sections": sections, "icons": icons})


def fetch_snapshot() -> dict[str, Any]:
    data = _call("POST", "/internal/fetch", {})
    payload = data.get("payload")
    if not isinstance(payload, dict):
        raise HTTPException(status_code=502, detail="Backup service returned an empty snapshot")
    return payload
