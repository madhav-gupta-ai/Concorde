"""Concorde server: the /v1 API of docs/CONTRACT.md, plus the website pages.

Run from the repo root:  scripts/run.sh   (or: uvicorn backend.v1.main:app --host 0.0.0.0 --port 8100)

Stories, posts, notes and reports live in a SQLite file (backend/v1/concorde.db, or env CONCORDE_DB),
seeded from data/ (or backend/standin/) when empty; POST /v1/admin/reset wipes and reseeds it.
There is no table of votes: a ballot goes to the engine and only a per-note counter is kept here.
The engine keeps its sums in memory, so a restart loses the ratings of notes that were still open;
closed notes keep their released tally in the database.
"""
import contextvars
import csv
import hashlib
import io
import json
import math
import os
import random
import re
import secrets
import sqlite3
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
import httpx
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import spam, stubs

ROOT = Path(__file__).resolve().parents[2]
STANDIN, STATIC = ROOT / "backend" / "standin", Path(__file__).parent / "static"

try:  # Sarah's grouper, when it exists
    from grouping.api import Grouper
    GROUPER = "grouping.api"
except Exception:
    Grouper, GROUPER = stubs.StubGrouper, "stub (backend/v1/stubs.py)"
try:  # Aron's engine, when it exists
    from privacy.api import Engine, decide, encode
    ENGINE = "privacy.api"
except Exception:
    Engine, decide, encode, ENGINE = stubs.StubEngine, stubs.decide, stubs.encode, "stub (backend/v1/stubs.py), no privacy"

STORY_KEYS = {"id", "title", "claim", "first_seen", "scope", "signals_manual", "factcheck", "official"}
NOTE_KEYS = {"id", "story_id", "text", "sources", "author", "simulate"}
ADDON = "layer"  # optional folder inside the dataset folder; its stories, posts and notes are added to the dataset
# The bridging model's publication rule. A note that carries the model's two public numbers,
# i_n and f_n, is decided by this rule; every other note is decided by decide() on its ballot cells.
MODEL_I_MIN, MODEL_F_MAX = 0.40, 0.5
LEAD = 2  # stories with an agreed note that open /v1/feed
EMOJI = re.compile("[🀀-🫿☀-➿⬀-⯿]")
SHARER_PARAMS = {"igsh", "igshid", "si", "t", "s", "fbclid"}
# High-risk rule of the Watchlist: a young story with many reports in a day (see alert_for).
ALERT_HIGH = int(os.environ.get("CONCORDE_ALERT_HIGH", "500"))        # reports in 24 hours
ALERT_ELEVATED = int(os.environ.get("CONCORDE_ALERT_ELEVATED", "150"))
ALERT_MAX_AGE_H = float(os.environ.get("CONCORDE_ALERT_MAX_AGE_H", "72"))
RISING_DELAY_H = float(os.environ.get("CONCORDE_RISING_DELAY_H", "48"))
SHORT_HOSTS = {"t.co", "vm.tiktok.com", "vt.tiktok.com", "youtu.be", "fb.me", "fb.watch", "redd.it"}
lock = threading.RLock()
BASE = contextvars.ContextVar("base", default="")  # this request's own address, e.g. https://xxx.ngrok-free.dev


def absolute(url):
    """Links stored as /path are sent out with the address the client used, so a phone app can open them."""
    return BASE.get() + url if isinstance(url, str) and url.startswith("/") else url


def src(sources_json):
    return [{**x, "url": absolute(x.get("url"))} for x in json.loads(sources_json or "[]")]


class State:
    pass


S = State()


def seed_file(name):
    """data/<name> if the team's dataset has it, else the stand-in."""
    path = Path(os.environ.get("CONCORDE_DATA", ROOT / "data")) / name  # CONCORDE_DATA: another dataset folder (tests use it)
    path = path if path.exists() else STANDIN / name
    S.sources[name] = path.resolve().relative_to(ROOT).as_posix() if path.resolve().is_relative_to(ROOT) else str(path)
    rows = read_rows(path)
    addon = Path(os.environ.get("CONCORDE_DATA", ROOT / "data")) / ADDON / name
    if addon.exists() and name in ("stories.json", "posts.jsonl", "notes.json"):
        # the posts of our own demo accounts with the seeded notes (seed/seed.py), on top of whichever dataset is in use
        S.sources[f"{ADDON}/{name}"] = addon.resolve().relative_to(ROOT).as_posix() if addon.resolve().is_relative_to(ROOT) else str(addon)
        rows = rows + read_rows(addon)
    return rows


def read_rows(path):
    text = path.read_text(encoding="utf-8")
    if path.name.endswith(".jsonl"):
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return json.loads(text)


def reset(wipe=True):
    """Open the database. wipe=True starts again from the seed files."""
    with lock:
        S.sources = {}
        S.panel_size = int(os.environ.get("CONCORDE_PANEL", "1000"))
        # Invitation only: who may rate and write. Off by default, so guests of the Soirée can rate on the web page.
        S.members_only = os.environ.get("CONCORDE_MEMBERS_ONLY", "0") == "1"
        S.recent = defaultdict(deque)  # (what, token hash) -> times of the latest calls, in memory only
        S.groups = (None, {})
        S.rated = set()  # (token hash, note id): stops double rating; holds no vote
        path = os.environ.get("CONCORDE_DB", str(Path(__file__).parent / "concorde.db"))
        if getattr(S, "db", None):
            S.db.close()
        db = S.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("pragma journal_mode=wal")
        db.execute("pragma synchronous=normal")
        old = [r["name"] for r in db.execute("pragma table_info(stories)")]
        old_notes = [r["name"] for r in db.execute("pragma table_info(notes)")]
        if (old and "extra" not in old) or (old_notes and "extra" not in old_notes):
            wipe = True  # a database from an earlier version of this file: start again from the seed
        if wipe:  # empty the tables; the file itself may be held open (Windows refuses to delete it then)
            for name in ("stories", "posts", "notes", "reports", "notifications", "invites", "members"):
                db.execute(f"drop table if exists {name}")
        db.executescript("""
            create table if not exists stories(id primary key, title, claim, first_seen, scope, impersonation, voting, factcheck, official, extra);
            create table if not exists posts(id primary key, story_id, platform, url, text, ts);
            create table if not exists notes(id primary key, story_id, text, sources, author, status, ballots, simulated, released, extra);
            create table if not exists reports(story_id, at real, hour, platform, token_hash);
            create table if not exists invites(code_hash primary key, used integer not null default 0);
            create table if not exists members(token_hash primary key, joined_hour);
            create table if not exists notifications(id integer primary key autoincrement, at real, kind, title, body, story_id, note_id, token_hash);
            create index if not exists reports_story on reports(story_id, at);
            create index if not exists posts_url on posts(url);
            create index if not exists notes_story on notes(story_id);
        """)
        S.table = seed_file("table.json")
        fresh = db.execute("select count(*) from stories").fetchone()[0] == 0
        if fresh:
            db.execute("begin")  # one transaction: tens of thousands of rows would otherwise be written one by one
            seed(db)
            db.execute("commit")
        else:  # restart: the engine forgot the ballots of notes that were still open
            S.sources["database"] = "kept from the previous run"
            db.execute("update notes set ballots=0, simulated=0 where status='open'")
        stories = [dict(r) for r in db.execute("select id, title, claim from stories")]
        posts = [dict(r) for r in db.execute("select story_id, text from posts")]
        S.grouper, S.engine = Grouper(stories, posts), Engine()
        if fresh:  # notes the dataset marks as already rated
            db.execute("begin")
            for n in seed_file("notes.json"):
                if n.get("simulate"):
                    simulate(n["id"], **n["simulate"])
            db.execute("delete from notifications")  # what the seeding itself triggered is not announced
            now, rng, inbox = time.time(), random.Random(11), []
            for a in alerts_now():  # already high risk at load: marked as announced, so they do not fire again
                db.execute("insert into notifications values(null,?,?,?,?,?,?,?)", (now, "seen", "", "", a["story"]["id"], None, "-"))
            for a in alerts_now()[:4]:  # a few earlier notifications, so a first visit finds an inbox
                inbox.append((now - rng.uniform(1, 8) * 3600, "spreading", "A story is spreading fast",
                              f"{a['story']['title']}: {a['reports_24h']} reports in 24 hours.", a["story"]["id"], None))
            for n in db.execute("select n.id, s.id, s.title from notes n join stories s on s.id = n.story_id where n.status='open' limit 2").fetchall():
                inbox.append((now - rng.uniform(2, 30) * 3600, "rating_needed", "Your rating is needed", f"A new note was proposed on: {n[2]}", n[1], n[0]))
            for at, kind, title, body, story_id, note_id in sorted(inbox):
                db.execute("insert into notifications values(null,?,?,?,?,?,?,?)", (at, kind, title, body, story_id, note_id, None))
            db.execute("commit")


def parse_ts(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def seed(db):
    """Load the dataset. Every seeded post counts as one report at the post's own time.
    Unless CONCORDE_SHIFT=0, all times are moved together so that the newest post is 20 minutes old:
    the Watchlist then shows a live-looking timeline whenever the demo runs. Pages say the data is seeded."""
    stories, posts = seed_file("stories.json"), seed_file("posts.jsonl")
    volumes = []  # optional reports.json next to stories.json: [{"story_id", "ts" (an hour), "platform", "n"}]
    extra = ROOT / Path(S.sources["stories.json"]).parent / "reports.json"
    if extra.exists():
        volumes = json.loads(extra.read_text(encoding="utf-8"))
        S.sources["reports.json"] = extra.relative_to(ROOT).as_posix() if extra.is_relative_to(ROOT) else str(extra)
    times = [parse_ts(p["ts"]) for p in posts if p.get("ts")] + [parse_ts(v["ts"]) + 3600 for v in volumes]
    shift = 0.0
    if times and os.environ.get("CONCORDE_SHIFT", "1") != "0":
        shift = time.time() - 20 * 60 - max(times)
        S.sources["timeline"] = "seeded times moved so that the newest post is 20 minutes old"
    for s in stories:
        manual = s.get("signals_manual") or {}
        extra = {k: v for k, v in s.items() if k not in STORY_KEYS}  # optional editorial fields: category, region, summary...
        db.execute("insert into stories values(?,?,?,?,?,?,?,?,?,?)", (
            s["id"], s["title"], s["claim"], iso(parse_ts(s["first_seen"]) + shift), s.get("scope", "france"),
            bool(manual.get("impersonation")), bool(manual.get("voting")),
            json.dumps(s.get("factcheck")), json.dumps(s.get("official")), json.dumps(extra)))
    for p in posts:
        at = parse_ts(p["ts"]) + shift if p.get("ts") else 0
        db.execute("insert into posts values(?,?,?,?,?,?)", (p["id"], p.get("story_id"), p.get("platform"), clean_url(p.get("url")), p["text"], iso(at) if at else None))
        if p.get("story_id"):
            db.execute("insert into reports values(?,?,?,?,?)", (p["story_id"], at, iso(at)[:13] if at else "", p.get("platform"), "seed"))
    rng = random.Random(7)
    rows = []
    for v in volumes:  # each report gets its own minute inside the hour and its own token hash
        base = parse_ts(v["ts"]) + shift
        for _ in range(v["n"]):
            at = min(base + rng.random() * 3600, time.time() - 60)
            rows.append((v["story_id"], at, iso(at)[:13], v["platform"], f"{rng.getrandbits(64):016x}"))
    db.executemany("insert into reports values(?,?,?,?,?)", rows)
    for n in seed_file("notes.json"):
        extra = {k: v for k, v in n.items() if k not in NOTE_KEYS}  # optional fields, e.g. the model's i_n and f_n
        db.execute("insert into notes values(?,?,?,?,?,?,?,?,?,?)", (n["id"], n["story_id"], n["text"], json.dumps(n.get("sources", [])), n.get("author"), "open", 0, 0, None, json.dumps(extra)))


def simulate(note_id, n=100, share_a=0.5, yes_a=0.8, yes_b=0.8, close=True):
    """Add simulated raters to an open note, through the same engine as real ballots."""
    row = S.db.execute("select * from notes where id=?", (note_id,)).fetchone()
    if not row or row["status"] != "open":
        return False
    for _ in range(n):
        side = "A" if random.random() < share_a else "B"
        S.engine.submit(note_id, encode(side, random.random() < (yes_a if side == "A" else yes_b)))
    S.db.execute("update notes set ballots=ballots+?, simulated=simulated+? where id=?", (n, n, note_id))
    if close:  # the simulated raters are the panel, even when fewer than the real threshold
        total = S.db.execute("select ballots from notes where id=?", (note_id,)).fetchone()[0]
        close_note(note_id, min(S.panel_size, total))
    return True


def tally_of(note_id):
    """The released tally: from the engine, or from the database after a restart."""
    live = S.engine.tally(note_id)
    if live:
        return live
    row = S.db.execute("select released from notes where id=?", (note_id,)).fetchone()
    saved = json.loads(row["released"]) if row and row["released"] else None
    return None if saved and "posted_with" in saved else saved  # posted by the team: nothing was tallied


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()[:16]


def is_member(token):
    return bool(S.db.execute("select 1 from members where token_hash=?", (token_hash(token),)).fetchone())


LIMITS = {"resolve": (120, 3600), "story": (10, 3600), "ballot": (60, 3600), "note": (5, 86400), "bad code": (10, 60)}


def limit(what, who):
    """At most so many calls of one kind per token and period."""
    most, period = LIMITS[what]
    times, now = S.recent[what, who], time.time()
    while times and now - times[0] > period:
        times.popleft()
    if len(times) >= most:
        raise HTTPException(429, "too many requests, try again later")
    times.append(now)


def members_only(token):
    if S.members_only and not is_member(token):
        raise HTTPException(403, "members only: an invitation code is needed")


def resolve_short(url):
    """Follow a short link from an allowlist of platforms. Any failure returns the link unchanged."""
    try:
        if url and urlsplit(url).netloc.lower() in SHORT_HOSTS:
            return str(httpx.head(url, follow_redirects=True, timeout=3).url)
    except Exception:
        pass
    return url


def instagram_post(url):
    """The plain address of an Instagram post, from any of its forms: with the author's name in the path, as a
    reel, or with the long code a private profile gives (the post's own code is the first 11 characters)."""
    found = url and re.match(r"https?://(?:www\.)?instagram\.com/(?:[\w.]+/)?(?:p|reels?|tv)/([\w-]{5,})", url)
    return f"https://www.instagram.com/p/{found[1][:11]}" if found else url


def clean_url(url):
    """Drop the sharer's identifiers and tracking parameters; lowercase the host; drop the fragment."""
    if not url:
        return None
    parts = urlsplit(url.strip())
    query = [(k, v) for k, v in parse_qsl(parts.query) if k.lower() not in SHARER_PARAMS and not k.lower().startswith("utm_")]
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip("/"), urlencode(query), ""))


def coordinated():
    """Accounts that report in sync (spam.py), recomputed when a report has been added."""
    size = S.db.execute("select count(*) from reports").fetchone()[0]
    if S.groups[0] != size:
        rows = S.db.execute("select token_hash, story_id, at from reports where at > 0 order by at desc limit ?", (spam.MAX_REPORTS,))
        S.groups = (size, spam.groups([tuple(r) for r in rows]))
    return S.groups[1]


def counted_reports(story_id):
    """When each counted report came in, and whether a group reported in sync. One person counts once, a group counts once."""
    group_of, times, in_group = coordinated(), {}, defaultdict(int)
    members = {r[0] for r in S.db.execute("select token_hash from members")} if S.members_only else None
    for i, r in enumerate(S.db.execute("select at, token_hash from reports where story_id=? order by at", (story_id,))):
        who = r["token_hash"]
        if who == "seed":  # every seeded post is one earlier report
            times["seed", i] = r["at"]
            continue
        if members is not None and who not in members:
            continue
        if who in group_of:
            in_group[group_of[who]] += 1
            who = ("group", group_of[who])
        times.setdefault(who, r["at"])
    return list(times.values()), any(n >= spam.MIN_GROUP for n in in_group.values())


def story_json(row):
    db = S.db
    statuses = [r["status"] for r in db.execute("select status from notes where story_id=?", (row["id"],))]
    status = ("noted" if "agreed" in statuses else "under_review" if "open" in statuses
              else "no_agreement" if statuses else "no_note")
    times, in_sync = counted_reports(row["id"])
    total, recent = len(times), sum(t > time.time() - 6 * 3600 for t in times)
    earlier_per_window = (total - recent) / 28  # the week before, in six-hour windows
    return {"id": row["id"], "title": row["title"], "claim": row["claim"], "status": status,
            "first_seen": row["first_seen"], "reports": total,
            "signals": {"impersonation": bool(row["impersonation"]), "copy_paste": bool(S.grouper.signals(row["id"])["copy_paste"]),
                        "voting": bool(row["voting"]), "burst": round(recent / max(1.0, earlier_per_window), 1),
                        "coordinated": in_sync}}


def get_story(story_id):
    row = S.db.execute("select * from stories where id=?", (story_id,)).fetchone()
    return row and story_json(row)


def note_card(n):
    posted = json.loads(n["released"] or "{}").get("posted_with")
    if posted is not None:  # the team pressed "Post" on /control: the raters did not decide, and the card says so
        return {"type": "note", "note_id": n["id"], "text": n["text"], "sources": json.loads(n["sources"]), "badge": "early",
                "meta": f"Posted by the team for this demo, with {posted} rating{'' if posted == 1 else 's'}. Not decided by raters."}
    tally = tally_of(n["id"]) or {"cells": {}, "n": n["ballots"]}
    c = tally["cells"]
    sides = bool(c.get("A_yes", 0) + c.get("A_no", 0)) and bool(c.get("B_yes", 0) + c.get("B_no", 0))
    people = n["ballots"]
    meta = f"rated by {people} {'person' if people == 1 else 'people'}"
    if not sides:
        meta += "; leanings not measured"
    return {"type": "note", "note_id": n["id"], "text": n["text"], "sources": src(n["sources"]),
            "badge": "cross_side" if sides else "soiree", "meta": meta}


def note_extra(n):
    return json.loads(n["extra"] or "{}")


def model_verdict(extra):
    """ "agreed" or "no_agreement" by the bridging model's publication rule, or None when the note has no model numbers."""
    i_n, f_n = extra.get("i_n"), extra.get("f_n")
    if not isinstance(i_n, (int, float)) or not isinstance(f_n, (int, float)):
        return None
    return "agreed" if i_n >= MODEL_I_MIN and abs(f_n) < MODEL_F_MAX else "no_agreement"


def note_model(n):
    """The bridging model's two public numbers for a note, when the note has them."""
    extra = note_extra(n)
    return {"i_n": extra["i_n"], "f_n": extra["f_n"]} if model_verdict(extra) else None


def note_full(n):
    """A note with everything public about it, shown or not. For the browser extension's list."""
    return {"note_id": n["id"], "text": n["text"], "sources": src(n["sources"]), "author": n["author"],
            "status": n["status"], "ballots": n["ballots"], "released": tally_of(n["id"]), "extra": note_extra(n)}


def cards_for(story_id):
    row = S.db.execute("select * from stories where id=?", (story_id,)).fetchone()
    notes = S.db.execute("select * from notes where story_id=?", (story_id,)).fetchall()
    cards = [note_card(n) for n in notes if n["status"] == "agreed"]
    waiting = [n for n in notes if n["status"] == "open"]
    if not cards and waiting:
        cards.append({"type": "under_review", "count": len(waiting), "ratings": max(n["ballots"] for n in waiting), "needed": S.panel_size})
    for kind in ("factcheck", "official"):
        extra = json.loads(row[kind])
        if extra:
            cards.append({"type": kind, **extra, "url": absolute(extra.get("url"))})
    return cards or [{"type": "none"}]


SIMILAR = 3  # how many other stories are offered when a post has no community note


def similar_notes(text, skip=None):
    """The community notes of the closest other stories: at most one entry per story, closest first.
    `match` is the grouper's verdict (copy-pasta, rewording, translation), or null when the story is only close
    and may be about something else. The app shows those only after the reader says it is the same thing."""
    find = getattr(S.grouper, "similar_posts", None)
    if not find or not text:
        return []
    out, seen = [], {skip, None}
    for hit in find(text, k=40):
        if hit["story_id"] in seen:
            continue
        seen.add(hit["story_id"])
        notes = [c for c in cards_for(hit["story_id"]) if c["type"] == "note"]
        if notes:
            out.append({"story": get_story(hit["story_id"]), "score": round(float(hit["score"]), 3), "match": hit["match"], "cards": notes})
        if len(out) == SIMILAR:
            break
    return out


def notify(kind, title, body, story_id=None, note_id=None, token_hash=None):
    """Queue a notification. token_hash None: for everyone. Apps and pages fetch them from /v1/notifications."""
    S.db.execute("insert into notifications values(null,?,?,?,?,?,?,?)", (time.time(), kind, title, body, story_id, note_id, token_hash))


def alert_for(row, counts):
    """The Watchlist's high-risk rule. A story is high risk when it is young (first seen at most 72 hours ago)
    and has many reports for its age: 500 or more in the last 24 hours is "high", 150 or more "elevated".
    A voting-procedure or impersonation signal raises "elevated" to "high"."""
    now = time.time()
    total, r24, r6 = counts.get(row["id"], (0, 0, 0))
    age_h = max(0.0, (now - parse_ts(row["first_seen"])) / 3600)
    if age_h > ALERT_MAX_AGE_H or r24 < ALERT_ELEVATED:
        return None
    story = story_json(row)
    level = "high" if r24 >= ALERT_HIGH or story["signals"]["voting"] or story["signals"]["impersonation"] else "elevated"
    reasons = [f"{r24} reports in the last 24 hours", f"first seen {age_h:.0f} hours ago" if age_h >= 1 else "first seen less than an hour ago"]
    reasons += [label for key, label in (("voting", "about voting procedure"), ("impersonation", "imitates a real site"), ("copy_paste", "copy-paste spread")) if story["signals"][key]]
    if story["status"] in ("no_note", "no_agreement"):
        reasons.append("no agreed note yet")
    return {"story": story, "level": level, "reports_24h": r24, "reports_6h": r6, "age_hours": round(age_h, 1),
            "per_hour": round(total / max(age_h, 1.0), 1), "reasons": reasons}


def alerts_now():
    now = time.time()
    counts = {r[0]: (r[1], r[2], r[3]) for r in S.db.execute(
        "select story_id, count(*), coalesce(sum(at > ?), 0), coalesce(sum(at > ?), 0) from reports group by story_id", (now - 86400, now - 6 * 3600))}
    out = [a for a in (alert_for(r, counts) for r in S.db.execute("select * from stories")) if a]
    return sorted(out, key=lambda a: (a["level"] != "high", -a["reports_24h"]))


def announce_alerts(story_id):
    """Send "a story is spreading" once per story, the first time it becomes high risk."""
    if S.db.execute("select 1 from notifications where story_id=? and kind in ('spreading', 'seen')", (story_id,)).fetchone():
        return
    for a in alerts_now():
        if a["story"]["id"] == story_id:
            notify("spreading", "A story is spreading fast", f"{a['story']['title']}: {a['reports_24h']} reports in 24 hours. " +
                   ("Notes are waiting for your rating." if a["story"]["status"] == "under_review" else "It has no agreed note yet."), story_id)


def add_report(story_id, platform, token):
    who, now = token_hash(token), datetime.now(timezone.utc).strftime("%Y-%m-%dT%H")
    if not S.db.execute("select 1 from reports where story_id=? and token_hash=?", (story_id, who)).fetchone():  # one person, one report
        S.db.execute("insert into reports values(?,?,?,?,?)", (story_id, time.time(), now, platform, who))
        announce_alerts(story_id)


def close_note(note_id, panel=None):
    tally = tally_of(note_id) or S.engine.close(note_id)
    row = S.db.execute("select extra from notes where id=?", (note_id,)).fetchone()
    # A note scored by the bridging model follows the model's publication rule; the others follow the cell rule.
    verdict = model_verdict(note_extra(row)) or decide(tally["cells"], panel or S.panel_size)
    status = "agreed" if verdict == "agreed" else "no_agreement"
    S.db.execute("update notes set status=?, released=? where id=?", (status, json.dumps(tally), note_id))
    row = S.db.execute("select s.id, s.title from notes n join stories s on s.id = n.story_id where n.id=?", (note_id,)).fetchone()
    for th, rated_note in list(S.rated):  # tell the people who rated it
        if rated_note == note_id:
            notify("decided", "A note you rated was decided",
                   f"{row['title']}: " + ("the note is now shown to everyone." if status == "agreed" else "people did not agree, so nothing is shown."), row["id"], note_id, th)


def need_token(x_concorde_token: str | None = Header(None)):
    if not x_concorde_token:
        raise HTTPException(401, "missing token")
    return x_concorde_token


class JoinIn(BaseModel):
    invite: str | None = None


class ResolveIn(BaseModel):
    text: str | None = None
    url: str | None = None
    platform: str | None = None
    report: bool = True


class StoryIn(BaseModel):
    claim: str
    url: str | None = None
    platform: str | None = None


class BallotIn(BaseModel):
    note_id: str
    requested: bool = False
    contribution: dict


class NoteIn(BaseModel):
    story_id: str
    text: str
    sources: list[dict]


class NotifyIn(BaseModel):
    title: str
    body: str = ""
    story_id: str | None = None


class SurgeIn(BaseModel):
    story_id: str
    n: int = 1000
    hours: float = 2.0


class SimulateIn(BaseModel):
    note_id: str
    n: int = 100
    share_a: float = 0.5   # share of simulated raters on side A
    yes_a: float = 0.8     # share of side A that finds the note helpful
    yes_b: float = 0.8
    close: bool = True


app = FastAPI(title="Concorde server")
# Any page may call the API: the browser extension, the web app on another port, a teammate's laptop.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def no_stale_pages(request: Request, call_next):
    """Browsers must ask again for pages, scripts and styles, so an edit shows on the next load on every device."""
    host = request.headers.get("host")
    if host:
        BASE.set(f"{request.headers.get('x-forwarded-proto', request.url.scheme)}://{host}")
    response = await call_next(request)
    if not request.url.path.startswith("/v1/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


def local_only(request: Request):
    """Demo controls answer only on the laptop and its local network, never through the public tunnel."""
    if any(h in request.headers for h in ("cf-connecting-ip", "x-forwarded-for", "cf-ray")):
        raise HTTPException(403, "demo controls are not available through the public address")


reset(wipe=False)


@app.get("/v1/health")
def health():
    return {"ok": True, "mock": False, "grouper": GROUPER, "engine": ENGINE, "data": S.sources, "panel_size": S.panel_size, "members_only": S.members_only,
            # the rule's thresholds, for pages that draw it. Known only for the stub rule; null with another decide().
            "rule": {"quorum": 0.6, "side_helpful": 0.6, "gap": 0.4} if decide is stubs.decide else None,
            # notes that carry the bridging model's numbers follow its publication rule instead
            "model_rule": {"i_n_min": MODEL_I_MIN, "f_n_abs_max": MODEL_F_MAX}}


@app.post("/v1/join")
def join(body: JoinIn | None = None, x_concorde_token: str | None = Header(None)):
    """No name, email or password. An invitation code makes the token a member; a code works once.
    A phone that already has a token keeps it, so a code cannot be used to rate the same notes again."""
    token = x_concorde_token or secrets.token_urlsafe(12)
    with lock:
        if body and body.invite:
            code = hashlib.sha256(re.sub(r"[^A-Z0-9]", "", body.invite.upper()).encode()).hexdigest()
            if is_member(token):
                return {"token": token, "member": True}
            if len(S.recent["bad code", ""]) >= LIMITS["bad code"][0]:
                limit("bad code", "")  # refuses while there were too many wrong codes in the last minute
                S.recent["bad code", ""].pop()
            if not S.db.execute("update invites set used=1 where code_hash=? and used=0", (code,)).rowcount:
                limit("bad code", "")
                raise HTTPException(400, "this code is unknown or already used")
            S.db.execute("insert into members values(?,?)", (token_hash(token), datetime.now(timezone.utc).strftime("%Y-%m-%dT%H")))
        return {"token": token, "member": is_member(token)}


@app.post("/v1/resolve")
def resolve(body: ResolveIn, token: str = Depends(need_token)):
    with lock:
        limit("resolve", token_hash(token))
        url, text = body.url, (body.text or "").strip()
        if not url and text:  # Android puts the link inside the text, often with other words
            found = re.search(r"https?://\S+", text)
            if found:
                url, text = found.group(), text.replace(found.group(), " ").strip()
        url = clean_url(resolve_short(url))
        story_id, match = None, {"method": "none", "score": 0.0}
        hit = url and S.db.execute("select story_id from posts where url in (?, ?) and story_id is not null", (url, instagram_post(url))).fetchone()
        if hit:
            story_id, match = hit["story_id"], {"method": "link", "score": 1.0}
        elif text:
            guess = S.grouper.assign(text)
            if guess["story_id"] and not guess["borderline"]:
                story_id, match = guess["story_id"], {"method": "text", "score": guess["score"]}
        if not story_id:
            return {"story": None, "match": match, "cards": [{"type": "none"}], "similar": similar_notes(text)}
        if body.report:
            add_report(story_id, body.platform, token)
        story, cards = get_story(story_id), cards_for(story_id)
        noted = any(c["type"] == "note" for c in cards)
        # Found by its link: the other stories, when it has no note. Found by its text: the closest stories, this one included.
        near = similar_notes(text or story["claim"], skip=story_id if hit else None) if not (hit and noted) else []
        return {"story": story, "match": match, "cards": cards, "similar": near}


@app.post("/v1/stories")
def create_story(body: StoryIn, token: str = Depends(need_token)):
    claim = body.claim.strip()
    if not claim:
        raise HTTPException(400, "claim is empty")
    with lock:
        limit("story", token_hash(token))
        guess, url = S.grouper.assign(claim), instagram_post(clean_url(resolve_short(body.url)))
        story_id, created = guess["story_id"], False
        if story_id and not guess["borderline"]:
            S.grouper.add_post(story_id, claim)
        else:
            created = True
            story_id = f"s{S.db.execute('select count(*) from stories').fetchone()[0] + 1:02d}"
            now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            S.db.execute("insert into stories values(?,?,?,?,?,?,?,?,?,?)", (story_id, claim[:80], claim, now, "france", False, False, "null", "null", "{}"))
            S.grouper.add_story(story_id, claim)
        if url:  # remember the link, so the next share of it lands on this story
            post_id = f"u{S.db.execute('select count(*) from posts').fetchone()[0] + 1:04d}"
            S.db.execute("insert or ignore into posts values(?,?,?,?,?,?)", (post_id, story_id, body.platform, url, claim, None))
        add_report(story_id, body.platform, token)
        cards = cards_for(story_id)
        return {"story": get_story(story_id), "created": created, "cards": cards,
                "similar": [] if any(c["type"] == "note" for c in cards) else similar_notes(claim, skip=story_id)}


@app.get("/v1/stories")
def stories(view: str = "public", token: str = Depends(need_token)):
    if view not in ("public", "partners", "rising"):
        raise HTTPException(400, "view must be public, partners or rising")
    with lock:
        out = [story_json(r) for r in S.db.execute("select * from stories")]
    if view == "public":  # the public sees only stories with a note agreed or under review
        out = [s for s in out if s["status"] in ("noted", "under_review")]
    if view == "rising":  # stories without a note, shown to the public only after a delay (48 hours by default)
        limit = iso(time.time() - RISING_DELAY_H * 3600)
        out = [s for s in out if s["status"] in ("no_note", "no_agreement") and s["first_seen"] <= limit]
    return sorted(out, key=lambda s: (-s["signals"]["burst"], -s["reports"]))


@app.get("/v1/stories/{story_id}")
def story_detail(story_id: str, view: str = "partners", token: str = Depends(need_token)):
    """One story for the Watchlist: its notes, its reports over the last week in six-hour windows, and where
    they came from. Links to the posts are given only to partners, and only for stories with an impersonation
    or copy-paste signal."""
    with lock:
        row = S.db.execute("select * from stories where id=?", (story_id,)).fetchone()
        if not row:
            raise HTTPException(404, "unknown story")
        story, now = story_json(row), time.time()
        start = now - 28 * 6 * 3600
        windows = [0] * 28
        platforms = {}
        for r in S.db.execute("select at, platform from reports where story_id=?", (story_id,)):
            platforms[r["platform"] or "other"] = platforms.get(r["platform"] or "other", 0) + 1
            if r["at"] >= start:
                windows[min(27, int((r["at"] - start) // (6 * 3600)))] += 1
        notes = [{"note_id": n["id"], "text": n["text"], "sources": src(n["sources"]), "status": n["status"],
                  "ballots": n["ballots"], "simulated": n["simulated"], "released": tally_of(n["id"]), "model": note_model(n)}
                 for n in S.db.execute("select * from notes where story_id=?", (story_id,))]
        sig = S.grouper.signals(story_id)
        show_links = view == "partners" and (story["signals"]["impersonation"] or story["signals"]["copy_paste"])
        links = [r["url"] for r in S.db.execute("select url from posts where story_id=? and url is not null", (story_id,))] if show_links else []
        return {"story": story, "scope": row["scope"], "extra": json.loads(row["extra"] or "{}"), "notes": notes, "cards": cards_for(story_id),
                "timeline": [{"start": iso(start + i * 6 * 3600), "reports": c} for i, c in enumerate(windows)],
                "platforms": platforms, "posts": {"n_posts": sig["n_posts"], "n_near_copies": sig["n_near_copies"]},
                "post_urls": links}


def queue_item(n, requested):
    post = S.db.execute("select text from posts where story_id=? limit 1", (n["story_id"],)).fetchone()
    title = S.db.execute("select title from stories where id=?", (n["story_id"],)).fetchone()["title"]
    return {"note_id": n["id"], "story_title": title, "post_text": post["text"] if post else "",
            "note_text": n["text"], "sources": src(n["sources"]), "requested": requested}


@app.get("/v1/queue")
def queue(n: int = 5, token: str = Depends(need_token)):
    with lock:
        th = token_hash(token)
        todo = [r for r in S.db.execute("select * from notes where status='open' order by id") if (th, r["id"]) not in S.rated]
        random.Random(token).shuffle(todo)  # the draw depends on the token, not on anything about the person
        return {"notes": [queue_item(r, True) for r in todo[:n]]}


@app.post("/v1/ballots")
def ballots(body: BallotIn, token: str = Depends(need_token)):
    with lock:
        members_only(token)
        limit("ballot", token_hash(token))
        note = S.db.execute("select * from notes where id=?", (body.note_id,)).fetchone()
        if not note:
            raise HTTPException(404, "unknown note")
        key = (token_hash(token), note["id"])
        if note["status"] != "open":
            raise HTTPException(409, "note is closed")
        if key in S.rated:
            raise HTTPException(409, "already rated")
        try:
            S.engine.submit(note["id"], body.contribution)
        except ValueError as err:
            raise HTTPException(400, str(err))
        S.rated.add(key)
        S.db.execute("update notes set ballots=ballots+1 where id=?", (note["id"],))
        if note["ballots"] + 1 >= S.panel_size:
            close_note(note["id"])
        return {"accepted": True}


@app.get("/v1/notes/{note_id}")
def note(note_id: str, token: str = Depends(need_token)):
    with lock:
        row = S.db.execute("select status, simulated from notes where id=?", (note_id,)).fetchone()
        if not row:
            raise HTTPException(404, "unknown note")
        return {"status": row["status"], "released": tally_of(note_id), "simulated": row["simulated"]}


@app.get("/v1/table")
def table(token: str = Depends(need_token)):
    return S.table


# ---- additions for the website (docs/CONTRACT.md, section 6) ----

@app.get("/v1/feed")
def feed(scope: str = "all", n: int = 10, token: str = Depends(need_token)):
    """Stories to scroll: about 70% trending (most reported), 30% drawn at random from the rest."""
    if scope not in ("all", "france", "world"):
        raise HTTPException(400, "scope must be all, france or world")
    with lock:
        rows = [r for r in S.db.execute("select * from stories") if scope == "all" or r["scope"] == scope]
        ranked = sorted(rows, key=lambda r: -story_json(r)["reports"])
        n = min(n, len(ranked))
        # The first page should show what Concorde is for: up to two stories with an agreed note come first,
        # the plainest to read (fewest emoji) and, among those, the most reported.
        agreed = {r["story_id"]: r["text"] for r in S.db.execute("select story_id, text from notes where status='agreed'")}
        lead = sorted((r for r in ranked if r["id"] in agreed),
                      key=lambda r: len(EMOJI.findall(f'{r["title"]} {r["claim"]} {agreed[r["id"]]}')))[:min(LEAD, n)]
        ranked = [r for r in ranked if r not in lead]
        top = ranked[:math.ceil(0.7 * (n - len(lead)))]
        rest = random.sample(ranked[len(top):], n - len(lead) - len(top))
        out = []
        for pick, group in (("trending", lead), ("trending", top), ("random", rest)):
            for r in group:
                th = token_hash(token)
                notes = [{"note_id": x["id"], "text": x["text"], "sources": src(x["sources"]), "status": x["status"],
                          "rated": (th, x["id"]) in S.rated, "released": tally_of(x["id"]), "model": note_model(x)}
                         for x in S.db.execute("select * from notes where story_id=?", (r["id"],))]
                out.append({"story": story_json(r), "scope": r["scope"], "pick": pick, "notes": notes, "cards": cards_for(r["id"]),
                            "extra": json.loads(r["extra"] or "{}"), "lead": group is lead})
        return out


@app.post("/v1/notes")
def write_note(body: NoteIn, token: str = Depends(need_token)):
    """A visitor proposes a note. It starts open and enters the rating queue. The charter's rules that a
    machine can check are checked here: at most 500 characters and at least one source with a link."""
    text = body.text.strip()
    sources = [{"title": (s.get("title") or s["url"]).strip()[:120], "url": s["url"].strip()} for s in body.sources
               if isinstance(s.get("url"), str) and re.match(r"https?://\S+$", s["url"].strip())]
    if not 20 <= len(text) <= 500:
        raise HTTPException(400, "a note is between 20 and 500 characters")
    if not sources:
        raise HTTPException(400, "a note cites at least one source with a link")
    with lock:
        if not S.db.execute("select 1 from stories where id=?", (body.story_id,)).fetchone():
            raise HTTPException(404, "unknown story")
        members_only(token)
        limit("note", token_hash(token))
        note_id = f"w{S.db.execute('select count(*) from notes').fetchone()[0] + 1:03d}"
        S.db.execute("insert into notes values(?,?,?,?,?,?,?,?,?,?)", (note_id, body.story_id, text, json.dumps(sources), "citizen", "open", 0, 0, None, "{}"))
        title = S.db.execute("select title from stories where id=?", (body.story_id,)).fetchone()["title"]
        notify("rating_needed", "Your rating is needed", f"A new note was proposed on: {title}", body.story_id, note_id)
        return {"note_id": note_id, "status": "open", "story": get_story(body.story_id)}


@app.get("/v1/noted-posts")
def noted_posts():
    """Every known post link whose story has a card to show or a note of any status, with those cards and notes.
    For the browser extension: it downloads this list in one go and matches links locally, so no request says
    which post is being read. "notes" holds every note of the story, shown or not, with its public numbers."""
    with lock:
        out, seen = [], {}
        for r in S.db.execute("select url, story_id from posts where story_id is not null and url is not null"):
            if r["story_id"] not in seen:
                notes = [note_full(n) for n in S.db.execute("select * from notes where story_id=? order by id", (r["story_id"],))]
                seen[r["story_id"]] = (cards_for(r["story_id"]), notes)
            cards, notes = seen[r["story_id"]]
            if cards != [{"type": "none"}] or notes:
                out.append({"url": r["url"], "story_id": r["story_id"], "cards": cards, "notes": notes})
        return out


@app.get("/v1/alerts")
def alerts(token: str = Depends(need_token)):
    """High-risk stories: young, with many reports for their age. Most urgent first."""
    with lock:
        return alerts_now()


@app.get("/v1/notifications")
def notifications(since: int | None = None, token: str = Depends(need_token)):
    """Notifications for this token: those for everyone and those for it alone. Poll with since=<latest>.
    Without since: the five most recent, to fill an inbox."""
    th = hashlib.sha256(token.encode()).hexdigest()[:16]
    with lock:
        latest = S.db.execute("select coalesce(max(id), 0) from notifications").fetchone()[0]
        q = "select * from notifications where kind != 'seen' and (token_hash is null or token_hash=?)"
        rows = (S.db.execute(q + " and id > ? order by id", (th, since)).fetchall() if since is not None
                else S.db.execute(q + " order by id desc limit 5", (th,)).fetchall()[::-1])
        return {"latest": latest, "notifications": [
            {"id": r["id"], "at": iso(r["at"]), "kind": r["kind"], "title": r["title"], "body": r["body"],
             "story_id": r["story_id"], "note_id": r["note_id"]} for r in rows]}


@app.get("/v1/stats")
def stats():
    """Totals for page headers."""
    with lock:
        one = lambda q, *a: S.db.execute(q, a).fetchone()[0]
        return {"stories": one("select count(*) from stories"), "posts": one("select count(*) from posts where story_id is not null"),
                "reports": one("select count(*) from reports"), "reports_24h": one("select count(*) from reports where at > ?", time.time() - 86400),
                "reporters": one("select count(distinct token_hash) from reports"), "notes": one("select count(*) from notes"),
                "notes_agreed": one("select count(*) from notes where status='agreed'"),
                "notes_no_agreement": one("select count(*) from notes where status='no_agreement'"),
                "notes_open": one("select count(*) from notes where status='open'"), "ratings": one("select coalesce(sum(ballots), 0) from notes"),
                "circles": len(content_file("circles.json", [])), "members": sum(c.get("members", 0) for c in content_file("circles.json", []))}


def content_file(name, default):
    """Editorial content, read from disk on every request so an edit shows without a restart."""
    for folder in (Path(os.environ.get("CONCORDE_DATA", ROOT / "data")), STANDIN):
        if (folder / name).exists():
            return json.loads((folder / name).read_text(encoding="utf-8"))
    return default


@app.get("/v1/events")
def events():
    return sorted(content_file("events.json", []), key=lambda e: e["starts"])


@app.get("/v1/circles")
def circles():
    return content_file("circles.json", [])


@app.get("/v1/site")
def site():
    """Long-form copy for the editorial pages (about, charter, FAQ...)."""
    return content_file("site.json", {})


@app.get("/v1/privacy-log")
def privacy_log(n: int = 50):
    return {"engine": ENGINE, "lines": S.engine.log(n)}


# ---- demo controls: no login, for the laptop running the demo ----

@app.post("/v1/admin/reset", dependencies=[Depends(local_only)])
def admin_reset():
    reset()
    return {"ok": True}


@app.post("/v1/admin/panel", dependencies=[Depends(local_only)])
def admin_panel(size: int):
    S.panel_size = max(1, size)
    return {"panel_size": S.panel_size}


@app.post("/v1/admin/close/{note_id}", dependencies=[Depends(local_only)])
def admin_close(note_id: str):
    with lock:
        if not S.db.execute("select 1 from notes where id=?", (note_id,)).fetchone():
            raise HTTPException(404, "unknown note")
        close_note(note_id)
        return note(note_id, "admin")


@app.post("/v1/admin/post/{note_id}", dependencies=[Depends(local_only)])
def admin_post(note_id: str):
    """Demo only: show a note now, without waiting for the ratings. The card says the team posted it.
    The ratings received so far are not tallied or released."""
    with lock:
        row = S.db.execute("select * from notes where id=?", (note_id,)).fetchone()
        if not row or row["status"] != "open":
            raise HTTPException(409, "unknown or closed note")
        S.db.execute("update notes set status='agreed', released=? where id=?", (json.dumps({"posted_with": row["ballots"]}), note_id))
        return note(note_id, "admin")


@app.post("/v1/admin/invites", dependencies=[Depends(local_only)])
def admin_invites(n: int = 5):
    """New single-use invitation codes. Shown once: only their hashes are kept."""
    letters = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I/L
    codes = ["".join(secrets.choice(letters) for _ in range(10)) for _ in range(max(1, min(n, 50)))]
    with lock:
        S.db.executemany("insert into invites(code_hash) values(?)", [(hashlib.sha256(c.encode()).hexdigest(),) for c in codes])
    return {"codes": [f"{c[:5]}-{c[5:]}" for c in codes]}


@app.post("/v1/admin/members-only", dependencies=[Depends(local_only)])
def admin_members_only(on: bool):
    S.members_only = on
    return {"members_only": on}


@app.post("/v1/admin/simulate", dependencies=[Depends(local_only)])
def admin_simulate(body: SimulateIn):
    """Add simulated raters to a note. They are counted apart and named as simulated on the card."""
    with lock:
        if not simulate(body.note_id, body.n, body.share_a, body.yes_a, body.yes_b, body.close):
            raise HTTPException(409, "unknown or closed note")
        return note(body.note_id, "admin")


@app.post("/v1/admin/notify", dependencies=[Depends(local_only)])
def admin_notify(body: NotifyIn):
    """Send a notification to everyone."""
    with lock:
        notify("message", body.title, body.body, body.story_id)
        return {"ok": True}


@app.post("/v1/admin/surge", dependencies=[Depends(local_only)])
def admin_surge(body: SurgeIn):
    """Add n reports to a story, spread over the last hours, as if it were suddenly shared widely."""
    with lock:
        if not S.db.execute("select 1 from stories where id=?", (body.story_id,)).fetchone():
            raise HTTPException(404, "unknown story")
        now, rows = time.time(), []
        for _ in range(body.n):
            at = now - random.random() ** 2 * body.hours * 3600  # denser towards now
            rows.append((body.story_id, at, iso(at)[:13], random.choice(["x", "facebook", "instagram", "tiktok"]), f"{random.getrandbits(64):016x}"))
        S.db.execute("begin")
        S.db.executemany("insert into reports values(?,?,?,?,?)", rows)
        S.db.execute("commit")
        announce_alerts(body.story_id)
        return get_story(body.story_id)


# ---- pages ----

@app.get("/partners.csv", response_class=PlainTextResponse)
def partners_csv():
    buf = io.StringIO()
    out = csv.writer(buf)
    out.writerow(["id", "title", "status", "first_seen", "reports", "burst", "impersonation", "copy_paste", "voting"])
    for s in stories("partners", "csv"):
        g = s["signals"]
        out.writerow([s["id"], s["title"], s["status"], s["first_seen"], s["reports"], g["burst"], g["impersonation"], g["copy_paste"], g["voting"]])
    return buf.getvalue()


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/{page}", include_in_schema=False)
def page(page: str):
    """Any file backend/v1/static/<page>.html is served at /<page>."""
    if page in ("share", "pitch"):  # folders mounted below
        return RedirectResponse(f"/{page}/")
    path = STATIC / f"{page}.html"
    if not re.fullmatch(r"[a-z0-9-]+", page) or not path.exists():
        raise HTTPException(404, "no such page")
    return FileResponse(path)


app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.mount("/brand", StaticFiles(directory=ROOT / "brand"), name="brand")
# The iPhone share page loads the extension's own scripts from ../extension/ and the logo from ../brand/.
app.mount("/share", StaticFiles(directory=ROOT / "share", html=True), name="share")
app.mount("/extension", StaticFiles(directory=ROOT / "extension"), name="extension")
# The pitch deck. On Vercel the CDN serves public/ itself (the videos are too large for a function).
app.mount("/pitch", StaticFiles(directory=ROOT / "public" / "pitch", html=True, check_dir=False), name="pitch")
