"""RBAC checks that stay on the app pod. Auth only records who logged in."""

from __future__ import annotations

import os
from typing import Any

from fastapi import HTTPException, Request

from app.sso_roles import is_sso_viewer_session


def _flag(name: str) -> bool:
    return os.environ.get(name, "false").strip().lower() in {"1", "true", "yes", "on"}


def reject_viewer_write(request: Request) -> None:
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    if is_sso_viewer_session(request.session):
        raise HTTPException(status_code=403, detail="Access denied: SSO viewer role is read-only")


def session_user_info(request: Request) -> dict[str, Any]:
    return {
        "is_sso": bool(request.session.get("is_sso")),
        "sso_role": str(request.session.get("sso_role") or ""),
        "saml_enabled": _flag("ENABLE_SAML"),
    }
