"""Azure SAML and local login. This pod does not serve tiles or talk to cloud storage."""

from __future__ import annotations

import logging
import os
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app import mongodb_atlas as atlas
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

if atlas.USE_MONGODB:
    atlas.wait_for_mongo()
    if atlas.using_atlas():
        log.info("Connected to MongoDB Atlas successfully")
    else:
        log.info("Connected to MongoDB successfully")

app = FastAPI(title="AppHub Auth")
install_session(app, atlas)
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
    if atlas.USE_MONGODB and not atlas.mongo_status().get("connected"):
        raise HTTPException(status_code=503, detail="mongodb unavailable")
    return {"ok": True}


@app.post("/api/login")
def login(body: LoginIn, request: Request) -> dict[str, Any]:
    if body.username != APP_USER or body.password != APP_PASSWORD:
        raise HTTPException(status_code=401, detail="Wrong username or password")
    request.session["user"] = body.username
    saml_mod.clear_sso_session(request)
    return {"user": body.username, "mongodb": atlas.mongo_status(), **saml_mod.session_user_info(request)}


@app.post("/api/logout")
def logout(request: Request) -> dict[str, bool]:
    request.session.clear()
    return {"ok": True}
