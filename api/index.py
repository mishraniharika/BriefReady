from __future__ import annotations

import hashlib
from typing import Optional
import os
import re
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from briefready import storage as store
from briefready.ai import extract_ai
from briefready.engine import (
    DOMAINS,
    ROLES,
    Change,
    Draft,
    SimulationAction,
    analyze,
    simulate,
)


@asynccontextmanager
async def lifespan(app):
    if store.db is not None and store.db.dialect.name == "sqlite":
        store.Base.metadata.create_all(store.db)
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
rate = defaultdict(deque)
lock = threading.Lock()


def allowed(key, limit):
    with lock:
        now = time.monotonic()
        if len(rate) > 10000:
            rate.clear()
        q = rate[key]
        while q and q[0] < now - 60:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        if request.method not in ("GET", "HEAD"):
            if request.method != "DELETE" and not request.headers.get(
                "content-type", ""
            ).startswith("application/json"):
                return JSONResponse(
                    {"detail": "Send a JSON document."}, status_code=415
                )
            size = request.headers.get("content-length", "0")
            if (
                not size.isdigit()
                or int(size) > 500000
                or len(await request.body()) > 500000
            ):
                return JSONResponse(
                    {"detail": "Document is too large."}, status_code=413
                )
        if not allowed(
            ("request", request.client.host if request.client else "local"), 180
        ):
            return JSONResponse(
                {"detail": "Too many requests. Try again in one minute."},
                status_code=429,
            )
    res = await call_next(request)
    if request.url.path.startswith("/api/"):
        res.headers["Cache-Control"] = "no-store"
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["Referrer-Policy"] = "no-referrer"
    res.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'self'"
    )
    return res


@app.exception_handler(RequestValidationError)
async def bad_data(request, exc):
    return JSONResponse(
        {"detail": "Check the request, role, domain and field lengths."},
        status_code=422,
    )


@app.exception_handler(SQLAlchemyError)
async def storage_failure(request, exc):
    return JSONResponse(
        {"detail": "Project storage is temporarily unavailable."},
        status_code=503,
    )


def owner(request: Request):
    token = request.headers.get("X-Brief-Session", "")
    if not re.fullmatch(r"[a-f0-9]{64}", token):
        raise HTTPException(401, "Anonymous session required.")
    if store.BROWSER:
        raise HTTPException(409, "This deployment uses browser storage.")
    return hashlib.sha256(token.encode()).hexdigest()


@app.get("/api/config")
def config():
    return {
        "roles": list(ROLES),
        "domains": list(DOMAINS),
        "ai": bool(os.getenv("OPENAI_API_KEY")),
        "browser": store.BROWSER,
    }


class Analysis(BaseModel):
    draft: Draft
    consent: bool = False


@app.post("/api/analyze")
def run(body: Analysis, request: Request):
    d = body.draft
    message = ""
    if body.consent:
        if not allowed(("ai", request.client.host if request.client else "unknown"), 6):
            raise HTTPException(429, "AI limit reached. Try local analysis.")
        d.candidates, message = extract_ai(d)
    return {"result": analyze(d), "candidates": d.candidates, "message": message}


class Snapshot(BaseModel):
    draft: Draft
    version: int = 0


@app.get("/api/projects")
def projects(user=Depends(owner)):
    return store.listing(user)


@app.post("/api/projects", status_code=201)
def create(body: Snapshot, user=Depends(owner)):
    return store.save(user, body.draft)


@app.get("/api/projects/{pid}")
def read(pid: str, version: Optional[int] = None, user=Depends(owner)):
    return store.load(user, pid, version)


@app.delete("/api/projects/{pid}")
def delete(pid: str, user=Depends(owner)):
    store.remove(user, pid)
    return {"deleted": True}


@app.post("/api/projects/{pid}/versions")
def update(pid: str, body: Snapshot, user=Depends(owner)):
    return store.save(user, body.draft, pid, body.version)


@app.post("/api/projects/{pid}/analyze")
def saved_analysis(pid: str, user=Depends(owner)):
    return analyze(Draft.model_validate(store.load(user, pid)["draft"]))


class Modification(BaseModel):
    version: int
    change: Change


@app.patch("/api/projects/{pid}/requirements/{key}")
@app.post("/api/projects/{pid}/answers")
def change(pid: str, body: Modification, key: Optional[str] = None, user=Depends(owner)):
    d = Draft.model_validate(store.load(user, pid)["draft"])
    if (
        key
        and key != body.change.key
        or body.change.key not in {h["key"] for h in analyze(d)["items"]}
    ):
        raise HTTPException(422, "Unknown requirement.")
    d = Draft.model_validate(
        {
            **d.model_dump(),
            "changes": [*d.changes, body.change],
            "approved": False,
            "checked": [k for k in d.checked if k != body.change.key],
        }
    )
    return store.save(user, d, pid, body.version)


class SimulationRequest(BaseModel):
    draft: Draft
    actions: list[SimulationAction]


@app.post("/api/analyze/simulate")
def run_simulation(body: SimulationRequest):
    return simulate(body.draft, body.actions)


class LinkCreate(BaseModel):
    question_keys: list[str]
    expires_in_hours: int = 48


@app.post("/api/projects/{pid}/links", status_code=201)
def create_link(pid: str, body: LinkCreate, user=Depends(owner)):
    if not (1 <= body.expires_in_hours <= 168):
        raise HTTPException(422, "Link lifetime must be between 1 and 168 hours.")
    return store.create_clarification_link(
        user, pid, body.question_keys, body.expires_in_hours
    )


@app.get("/api/clarify/{token}")
def read_clarification(token: str, request: Request):
    if not allowed(("clarify_get", request.client.host if request.client else "local"), 30):
        raise HTTPException(429, "Too many requests. Try again in one minute.")
    if store.BROWSER:
        raise HTTPException(409, "Clarification links require server storage.")
    return store.get_clarification_link(token)


class ClarificationSubmit(BaseModel):
    answers: dict[str, str]
    client_name: str = "Client (via link)"


@app.post("/api/clarify/{token}")
def submit_clarification(token: str, body: ClarificationSubmit, request: Request):
    if not allowed(("clarify_post", request.client.host if request.client else "local"), 10):
        raise HTTPException(429, "Too many requests. Try again in one minute.")
    if store.BROWSER:
        raise HTTPException(409, "Clarification links require server storage.")
    return store.submit_clarification_link(token, body.answers, body.client_name)


@app.get("/api/projects/{pid}/compare")
def compare(pid: str, v1: int, v2: int, user=Depends(owner)):
    return store.compare_versions(user, pid, v1, v2)


@app.get("/api/projects/{pid}/approvals")
def approvals(pid: str, user=Depends(owner)):
    return store.list_approvals(user, pid)


@app.post("/api/projects/{pid}/review")
def review(pid: str, version: int, user=Depends(owner)):
    return store.record_approval(user, pid, version, "Reviewer", "reviewer_session")


assets = Path(__file__).resolve().parents[1] / "web" / "dist"
if assets.is_dir() and not os.environ.get("VERCEL"):
    app.mount("/", StaticFiles(directory=assets, html=True), name="app")
