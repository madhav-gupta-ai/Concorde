"""Mock Concorde server: serves backend/fixtures/ at the real /v1 paths.

For building the app and the pages before the real server answers.
Run from the repo root:  scripts/run.sh --mock   (or: uvicorn backend.v1.mock:app --host 0.0.0.0 --port 8100)
It keeps no state and does not check the token. See docs/CONTRACT.md, section 4.
"""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"

app = FastAPI(title="Concorde mock server (fixtures)")


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


async def body(request: Request) -> dict:
    try:
        data = await request.json()
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


@app.get("/v1/health")
def health():
    return {"ok": True, "mock": True}


@app.post("/v1/join")
def join():
    return fixture("join.json")


@app.post("/v1/resolve")
async def resolve(request: Request):
    data = await body(request)
    seen = f"{data.get('url') or ''} {data.get('text') or ''}".lower().strip()
    if not seen or "unknown" in seen or "new" in seen:
        return fixture("resolve_none.json")
    if "review" in seen:
        return fixture("resolve_under_review.json")
    return fixture("resolve_note.json")


@app.post("/v1/stories")
async def create_story(request: Request):
    data = await body(request)
    out = fixture("stories_create.json")
    if data.get("claim"):  # echo the typed claim so the screen shows what was entered
        out["story"]["claim"] = out["story"]["title"] = data["claim"]
    return out


@app.get("/v1/stories")
def stories(view: str = "public"):
    if view not in ("public", "partners"):
        raise HTTPException(400, "view must be public or partners")
    return fixture(f"stories_{view}.json")


@app.get("/v1/queue")
def queue(n: int = 5):
    out = fixture("queue.json")
    out["notes"] = out["notes"][:n]
    return out


@app.post("/v1/ballots")
def ballots():
    return fixture("ballots.json")


@app.get("/v1/notes/{note_id}")
def note(note_id: str):
    return fixture("note_released.json" if note_id == "n01" else "note_open.json")


@app.get("/v1/table")
def table():
    return fixture("table.json")
