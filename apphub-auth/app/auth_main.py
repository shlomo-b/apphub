"""Azure SAML and local login. This pod does not use Mongo or cloud storage."""

from __future__ import annotations

import logging
import os
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app import saml as saml_mod
from app.session_cookie import install_session

log = logging.getLogger("apphub.auth")
logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(message)s")


def require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Environment variable {name} must not be empty")
    return value


APP_USER = require_env("APPHUB_USER")
APP_PASSWORD = require_env("APPHUB_PASSWORD")
require_env("SESSION_SECRET")

app = FastAPI(title="AppHub Auth")
install_session(app)
app.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")
saml_mod.attach(app)


class LoginIn(BaseModel):
    username: str
    password: str


@app.get("/healthz")
def healthz() -> dict[str, bool]:
    return {"ok": True}


@app.get("/readyz")
def readyz() -> dict[str, bool]:
    return {"ok": True}


@app.post("/api/login")
def login(body: LoginIn, request: Request) -> dict[str, Any]:
    if body.username != APP_USER or body.password != APP_PASSWORD:
        raise HTTPException(status_code=401, detail="Wrong username or password")
    request.session["user"] = body.username
    saml_mod.clear_sso_session(request)
    return {"user": body.username, **saml_mod.session_user_info(request)}


@app.post("/api/logout")
def logout(request: Request) -> dict[str, bool]:
    request.session.clear()
    return {"ok": True}
