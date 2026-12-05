"""SQLite schema, the publication rule, and the queries that build API responses.

Standard library only, so seed/seed.py can import it without FastAPI installed.

The database holds public data only: no f_u, no i_u, no individual ratings.
"""
import json
import sqlite3
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parent.parent / "concorde.db"

I_N_MIN = 0.40
F_N_ABS_MAX = 0.5

SCHEMA = """
CREATE TABLE accounts (id TEXT PRIMARY KEY, handle TEXT, display_name TEXT, created_at TEXT);
CREATE TABLE links (id TEXT PRIMARY KEY, domain TEXT, title TEXT);
CREATE TABLE signals (
  id TEXT PRIMARY KEY, subject_type TEXT, subject_id TEXT, position INTEGER,
  kind TEXT, label TEXT, tone TEXT, explanation TEXT, basis TEXT);
CREATE TABLE posts (
  id TEXT PRIMARY KEY, url TEXT UNIQUE, author_id TEXT, text TEXT, image TEXT, created_at TEXT,
  link_id TEXT, machine_written INTEGER);
CREATE TABLE notes (
  id TEXT PRIMARY KEY, post_id TEXT, position INTEGER, text TEXT, machine_written INTEGER,
  i_n REAL, f_n REAL, shown INTEGER, reason TEXT, scores_source TEXT,
  author TEXT, created_at TEXT, sources TEXT);
CREATE TABLE note_camp_share (note_id TEXT, camp TEXT, share REAL, ratings INTEGER);
CREATE TABLE alerts (
  id TEXT PRIMARY KEY, narrative TEXT, pattern TEXT, window_start TEXT, window_end TEXT,
  account_count INTEGER, post_count INTEGER, shared_domain TEXT, summary TEXT, source TEXT);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
"""


def is_shown(i_n: float, f_n: float) -> bool:
    """The publication rule."""
    return i_n >= I_N_MIN and abs(f_n) < F_N_ABS_MAX


def note_reason(i_n: float, f_n: float) -> str:
    score_ok = i_n >= I_N_MIN
    side_ok = abs(f_n) < F_N_ABS_MAX
    if score_ok and side_ok:
        return "Raters from both camps found this note helpful."
    if score_ok:
        return "Many raters found this note helpful, but support leans strongly to one camp."
    if not side_ok or abs(f_n) >= 0.3:
        return "Mostly one camp found this note helpful."
    return "Not enough raters found this note helpful, whatever their camp."


def connect(path=DEFAULT_DB) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def _signals(conn, subject_type, subject_id):
    rows = conn.execute(
        "SELECT id, kind, label, tone, explanation, basis FROM signals "
        "WHERE subject_type = ? AND subject_id = ? ORDER BY position",
        (subject_type, subject_id),
    )
    return [dict(r) | {"appealable": True} for r in rows]


def _account(conn, account_id):
    a = dict(conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone())
    a["signals"] = _signals(conn, "account", account_id)
    return a


def _notes(conn, post_id):
    notes = []
    for r in conn.execute("SELECT * FROM notes WHERE post_id = ? ORDER BY position", (post_id,)):
        shares = conn.execute(
            "SELECT camp, share, ratings FROM note_camp_share WHERE note_id = ? ORDER BY camp", (r["id"],)
        )
        notes.append({
            "id": r["id"],
            "post_id": r["post_id"],
            "text": r["text"],
            "author": r["author"],
            "created_at": r["created_at"],
            "sources": json.loads(r["sources"]),
            "machine_written": bool(r["machine_written"]),
            "i_n": r["i_n"],
            "f_n": r["f_n"],
            "shown": bool(r["shown"]),
            "reason": r["reason"],
            "scores_source": r["scores_source"],
            "camp_helpful_share": [dict(s) for s in shares],
        })
    return notes


def _link(conn, link_id):
    if not link_id:
        return None
    l = conn.execute("SELECT * FROM links WHERE id = ?", (link_id,)).fetchone()
    return {"domain": l["domain"], "title": l["title"], "signals": _signals(conn, "link", l["id"])}


def _post(conn, row):
    return {
        "id": row["id"],
        "url": row["url"],
        "author": _account(conn, row["author_id"]),
        "text": row["text"],
        "image": row["image"],
        "created_at": row["created_at"],
        "machine_written": bool(row["machine_written"]),
        "link": _link(conn, row["link_id"]),
        "notes": _notes(conn, row["id"]),
    }


def get_post(conn, post_id):
    row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    return _post(conn, row) if row else None


def get_notes_for_url(conn, url):
    """What the Concorde layer knows about a post: its URL, the notes on it and the signals of its link.
    Never the post's text, author or image. An unknown URL gives an empty answer, not an error."""
    row = conn.execute("SELECT id, link_id FROM posts WHERE url = ?", (url,)).fetchone()
    return {
        "meta": get_meta(conn),
        "url": url,
        "link": _link(conn, row["link_id"]) if row else None,
        "notes": _notes(conn, row["id"]) if row else [],
    }


def get_alerts(conn):
    return [dict(r) for r in conn.execute("SELECT * FROM alerts ORDER BY window_start DESC, id")]


def get_meta(conn):
    m = {r["key"]: json.loads(r["value"]) for r in conn.execute("SELECT key, value FROM meta")}
    return {
        "simulated": True,
        "seed": m["seed"],
        "demo_now": m["demo_now"],
        "scores_source": m["scores_source"],
        "thresholds": {"i_n_min": I_N_MIN, "f_n_abs_max": F_N_ABS_MAX},
        "camps": m["camps"],
    }


def get_feed(conn):
    rows = conn.execute("SELECT * FROM posts ORDER BY created_at DESC, id").fetchall()
    return {"meta": get_meta(conn), "alerts": get_alerts(conn), "posts": [_post(conn, r) for r in rows]}
