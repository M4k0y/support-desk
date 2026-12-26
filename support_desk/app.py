"""HTTP API. Nothing reaches the outbox unless a reviewer approved it."""
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .answer import draft
from .classify import SENSITIVE, classify
from .config import Settings
from .documents import load_documents
from .safety import MAX_MESSAGE_CHARS, looks_like_injection
from .search import Index
from .store import Store

STATIC = Path(__file__).with_name("static")
MAX_BODY = 20_000
LOCAL_HOSTS = {"127.0.0.1", "localhost", "testserver", "host.docker.internal"}


class NewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=3, max_length=MAX_MESSAGE_CHARS)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    reply: str | None = Field(default=None, min_length=1, max_length=4000)


class ResumeUrl(BaseModel):
    url: str = Field(max_length=500)


def create_app(settings=None):
    settings = settings or Settings()
    index = Index(load_documents(settings.docs_dir), settings)
    store = Store(settings.db_path)
    app = FastAPI(title="Support Desk")

    @app.middleware("http")
    async def guard(request: Request, call_next):
        # Host check stops DNS rebinding, Origin check stops cross-site form posts.
        host = urlsplit("//" + request.headers.get("host", "")).hostname
        origin = request.headers.get("origin")
        if host not in LOCAL_HOSTS:
            return JSONResponse({"detail": "host not allowed"}, 403)
        if request.method == "POST":
            if origin and urlsplit(origin).netloc != request.headers.get("host"):
                return JSONResponse({"detail": "cross-site request"}, 403)
            length = request.headers.get("content-length")
            if length is None or not length.isdigit() or int(length) > MAX_BODY:
                return JSONResponse({"detail": "request body too large or unsized"}, 413)
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        return response

    def reviewer(token):
        if settings.reviewer_token and token != settings.reviewer_token:
            raise HTTPException(401, "reviewer token required")

    def found(request_id):
        item = store.get(request_id)
        if not item:
            raise HTTPException(404, "no such request")
        return item

    def move(request_id, old, new, event, reply=None):
        found(request_id)
        if not store.move(request_id, old, new, event, reply):
            raise HTTPException(409, f"request is not {old}")

    @app.post("/api/requests", status_code=201)
    def create(body: NewRequest):
        topic = classify(body.message)
        result = draft(body.message, index)
        flagged = looks_like_injection(body.message)
        item = store.get(store.add(body.message, topic, result, flagged))
        item["route"] = ("specialist" if result["refused"] or flagged or topic in SENSITIVE
                         else "standard")
        item["retrieved"] = result["retrieved"]
        return item

    @app.get("/api/requests")
    def listing(x_reviewer_token: str = Header("")):
        reviewer(x_reviewer_token)
        return store.list()

    @app.get("/api/requests/{request_id}")
    def one(request_id: int, x_reviewer_token: str = Header("")):
        reviewer(x_reviewer_token)
        return found(request_id)

    @app.post("/api/requests/{request_id}/resume-url")
    def resume(request_id: int, body: ResumeUrl):
        found(request_id)
        # Only call back into the configured n8n server, never an arbitrary address.
        if urlsplit(body.url)[:2] != urlsplit(settings.n8n_url)[:2]:
            raise HTTPException(400, "resume url must point to the configured n8n server")
        store.set_resume_url(request_id, body.url)
        return {"ok": True}

    def notify_n8n(request_id, decision):
        url = store.resume_url(request_id)
        if not url:
            return False
        try:
            httpx.post(url, json={"decision": decision}, timeout=10).raise_for_status()
        except httpx.HTTPError:
            raise HTTPException(502, "decision saved, but n8n did not answer; press again to retry")
        return True

    @app.post("/api/requests/{request_id}/approve")
    def approve(request_id: int, body: Decision, x_reviewer_token: str = Header("")):
        reviewer(x_reviewer_token)
        item = found(request_id)
        if item["status"] != "approved":   # already approved: this is a retry of the n8n call
            if item["refused"] and body.reply is None:
                raise HTTPException(422, "there is no drafted answer: write a reply first")
            move(request_id, "pending", "approved", "approved", body.reply)
        if not notify_n8n(request_id, "approved"):
            move(request_id, "approved", "sent", "sent")
        return found(request_id)

    @app.post("/api/requests/{request_id}/reject")
    def reject(request_id: int, x_reviewer_token: str = Header("")):
        reviewer(x_reviewer_token)
        move(request_id, "pending", "rejected", "rejected")
        try:
            notify_n8n(request_id, "rejected")
        except HTTPException:
            pass  # rejected either way; nothing will be sent
        return found(request_id)

    @app.post("/api/requests/{request_id}/deliver")
    def deliver(request_id: int):
        """Called by n8n after approval. 'Sending' means writing to the local outbox."""
        move(request_id, "approved", "sent", "sent")
        return found(request_id)

    @app.get("/")
    def home():
        return FileResponse(STATIC / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
