"""HTTP endpoint for the email buttons (server mode). Served on port 8081 behind an HTTPS proxy."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, PlainTextResponse

from . import config, db, render, service

_settings = config.load()
if not _settings.buttons:
    raise SystemExit("The web endpoint needs PUBLIC_BASE_URL (server mode). Lite mode has no web endpoint.")
config.require_strong_secret(_settings)  # refuse to serve links signed with a weak key
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def _conn():
    return db.connect(_settings.db_path)


@app.get("/r/{token}", response_class=HTMLResponse)
def click(token: str, a: str = "") -> HTMLResponse:
    conn = _conn()
    try:
        res = service.apply_click(conn, _settings, token, a)
    finally:
        conn.close()
    status = {"applied": 200, "stale": 200, "invalid": 400}[res.kind]
    return HTMLResponse(render.page(res.title, res.message, _settings.lang), status_code=status,
                        headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"})


@app.get("/healthz", response_class=PlainTextResponse)
def healthz() -> str:
    conn = _conn()
    try:
        conn.execute("SELECT 1").fetchone()
    finally:
        conn.close()
    return "ok"


@app.get("/", response_class=HTMLResponse)
def root() -> HTMLResponse:
    return HTMLResponse(render.page("StudyBuddy", render.t(_settings.lang)["root_msg"], _settings.lang))
