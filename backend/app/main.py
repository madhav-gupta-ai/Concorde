"""Read-only API over the seeded SQLite file.

Run from the repo root:  uvicorn backend.app.main:app --port 8000
"""
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException

from . import db

app = FastAPI(title="Concorde demo API")


def _conn():
    path = Path(os.environ.get("CONCORDE_DB", db.DEFAULT_DB))
    if not path.exists():
        raise HTTPException(503, "No database yet. Run: python seed/seed.py")
    return db.connect(path)


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/feed")
def feed():
    conn = _conn()
    try:
        return db.get_feed(conn)
    finally:
        conn.close()


@app.get("/api/posts/{post_id}")
def post(post_id: str):
    conn = _conn()
    try:
        found = db.get_post(conn, post_id)
    finally:
        conn.close()
    if found is None:
        raise HTTPException(404, "No such post")
    return found


@app.get("/api/notes")
def notes(url: str):
    """Notes and link signals for a post URL. An unknown URL gives an empty list, not a 404."""
    conn = _conn()
    try:
        return db.get_notes_for_url(conn, url)
    finally:
        conn.close()


@app.get("/api/alerts")
def alerts():
    conn = _conn()
    try:
        return {"alerts": db.get_alerts(conn)}
    finally:
        conn.close()
