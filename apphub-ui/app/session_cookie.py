"""Shared session cookie for the app pod and the auth pod.

Both processes must sign the cookie with the same secret. With Mongo that secret
lives in the settings collection. With a volume it lives in /app/data/.session_secret.
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from starlette.middleware.sessions import SessionMiddleware

ROOT = Path(__file__).resolve().parent.parent
SESSION_FILE = ROOT / "data" / ".session_secret"


def _https_only() -> bool:
    return os.environ.get("SESSION_HTTPS_ONLY", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def session_secret(atlas) -> str:
    if atlas.USE_MONGODB:
        col = atlas.mongo_db().settings
        try:
            doc = col.find_one_and_update(
                {"_id": "session"},
                {"$setOnInsert": {"secret": secrets.token_hex(32)}},
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
        except DuplicateKeyError:
            doc = col.find_one({"_id": "session"})
        secret = str((doc or {}).get("secret") or "").strip()
        if secret:
            return secret
        value = secrets.token_hex(32)
        col.update_one({"_id": "session"}, {"$set": {"secret": value}})
        return value
    SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
    if SESSION_FILE.exists() and SESSION_FILE.read_text(encoding="utf-8").strip():
        return SESSION_FILE.read_text(encoding="utf-8").strip()
    value = secrets.token_hex(32)
    SESSION_FILE.write_text(value, encoding="utf-8")
    return value


def install_session(app, atlas) -> None:
    app.add_middleware(
        SessionMiddleware,
        secret_key=session_secret(atlas),
        same_site="lax",
        https_only=_https_only(),
    )
