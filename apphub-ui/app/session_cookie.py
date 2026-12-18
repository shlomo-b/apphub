"""Shared session cookie for the app pod and the auth pod.

Both processes must sign the cookie with the same SESSION_SECRET.
Auth does not use Mongo. The app pod still uses Atlas or regular Mongo for tiles.
"""

from __future__ import annotations

import os

from starlette.middleware.sessions import SessionMiddleware


def _https_only() -> bool:
    return os.environ.get("SESSION_HTTPS_ONLY", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def session_secret() -> str:
    value = os.environ.get("SESSION_SECRET", "").strip()
    if not value:
        raise RuntimeError("Environment variable SESSION_SECRET must not be empty")
    return value


def install_session(app) -> None:
    app.add_middleware(
        SessionMiddleware,
        secret_key=session_secret(),
        same_site="lax",
        https_only=_https_only(),
    )
