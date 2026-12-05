"""Checks that the seed is deterministic and that fixtures and API responses follow the contracts."""
import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = ROOT / "contracts" / "schemas"
FIXTURES = ROOT / "contracts" / "fixtures"
IMAGES = ROOT / "web" / "public" / "posts"
PRIVATE_KEYS = {"f_u", "i_u", "viewpoint", "rating", "ratings_by_user", "accounts", "handles"}


def run_seed(out):
    subprocess.run([sys.executable, str(ROOT / "seed" / "seed.py"), "--out", str(out)], check=True)
    return out


@pytest.fixture(scope="session")
def seeded(tmp_path_factory):
    return run_seed(tmp_path_factory.mktemp("seed_a"))


@pytest.fixture(scope="session")
def validate():
    schemas = [json.loads(p.read_text(encoding="utf-8")) for p in SCHEMAS.glob("*.schema.json")]
    registry = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in schemas)
    by_name = {s["$id"].rsplit("/", 1)[1].removesuffix(".schema.json"): s for s in schemas}

    def check(name, obj):
        Draft202012Validator(by_name[name], registry=registry).validate(obj)

    return check


@pytest.fixture()
def client(seeded, monkeypatch):
    monkeypatch.setenv("CONCORDE_DB", str(seeded / "concorde.db"))
    from backend.app.main import app
    return TestClient(app)


def keys_in(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from keys_in(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from keys_in(v)


def test_seed_is_deterministic(seeded, tmp_path):
    again = run_seed(tmp_path / "seed_b")
    files = sorted(p.relative_to(seeded) for p in seeded.rglob("*") if p.suffix in {".json", ".csv", ".svg", ".js"})
    assert {f.suffix for f in files} == {".json", ".csv", ".svg", ".js"}
    for rel in files:
        assert (seeded / rel).read_bytes() == (again / rel).read_bytes(), rel


def test_committed_fixtures_are_current(seeded):
    for p in sorted((seeded / "fixtures").glob("*.json")):
        assert (FIXTURES / p.name).read_bytes() == p.read_bytes(), f"{p.name} is stale: run python seed/seed.py"


def test_committed_extension_data_is_current(seeded):
    fresh = (seeded / "extension-data" / "noted-posts.js").read_bytes()
    committed = (ROOT / "extension" / "data" / "noted-posts.js").read_bytes()
    assert committed == fresh, "extension/data/noted-posts.js is stale: run python seed/seed.py"


def test_note_source_files_exist(seeded):
    feed = json.loads((seeded / "fixtures" / "feed.example.json").read_text(encoding="utf-8"))
    files = {s["file"] for p in feed["posts"] for n in p["notes"] for s in n["sources"] if "file" in s}
    assert files
    for name in files:
        fresh = (seeded / "extension-data" / "sources" / name).read_bytes()
        assert fresh.startswith(b"%PDF") and (ROOT / "extension" / "data" / "sources" / name).read_bytes() == fresh


def test_extension_list_holds_no_post_content(seeded):
    text = (seeded / "extension-data" / "noted-posts.js").read_text(encoding="utf-8")
    noted = json.loads(text[text.index("{"):].rstrip().removesuffix(";"))
    assert noted["posts"]
    for p in noted["posts"]:
        assert set(p) == {"id", "url", "link", "notes"}


def test_committed_images_are_current(seeded):
    for folder in ("posts", "reels"):
        fresh = {p.name: p.read_bytes() for p in (seeded / "web-public" / folder).glob("*.svg")}
        committed = {p.name: p.read_bytes() for p in (IMAGES.parent / folder).glob("*.svg")}
        assert fresh and committed == fresh, f"web/public/{folder} is stale: run python seed/seed.py"


def test_fixtures_follow_schemas(validate):
    validate("notes_lookup", json.loads((FIXTURES / "notes.example.json").read_text(encoding="utf-8")))
    validate("feed", json.loads((FIXTURES / "feed.example.json").read_text(encoding="utf-8")))
    validate("post", json.loads((FIXTURES / "post.example.json").read_text(encoding="utf-8")))
    for a in json.loads((FIXTURES / "alerts.example.json").read_text(encoding="utf-8"))["alerts"]:
        validate("alert", a)


def test_api_follows_schemas(client, validate):
    assert client.get("/api/health").json() == {"ok": True}
    feed = client.get("/api/feed").json()
    validate("feed", feed)
    assert feed["posts"]
    first = feed["posts"][0]
    post = client.get(f"/api/posts/{first['id']}").json()
    validate("post", post)
    assert post == first
    for a in client.get("/api/alerts").json()["alerts"]:
        validate("alert", a)
    assert client.get("/api/posts/nope").status_code == 404


def test_posts_have_url_and_image(client, seeded):
    posts = client.get("/api/feed").json()["posts"]
    assert len({p["url"] for p in posts}) == len(posts)
    for p in posts:
        assert p["url"] == f"https://pictora.example/p/{p['id']}"
        assert p["image"] and (seeded / "web-public" / p["image"].lstrip("/")).is_file(), p["id"]


def test_notes_by_url(client, validate):
    posts = client.get("/api/feed").json()["posts"]
    assert any(p["link"] and p["notes"] for p in posts)
    for p in posts:
        found = client.get("/api/notes", params={"url": p["url"]}).json()
        validate("notes_lookup", found)
        assert set(found) == {"meta", "url", "link", "notes"}   # no text, author or image of the post
        assert found["url"] == p["url"]
        assert found["notes"] == p["notes"] and found["link"] == p["link"]

    unknown = client.get("/api/notes", params={"url": "https://pictora.example/p/nope"})
    assert unknown.status_code == 200
    validate("notes_lookup", unknown.json())
    assert unknown.json()["notes"] == [] and unknown.json()["link"] is None
    assert client.get("/api/notes").status_code == 422   # url is required


def test_backend_is_read_only(client):
    for method in ("post", "put", "patch", "delete"):
        assert getattr(client, method)("/api/notes", params={"url": "x"}).status_code == 405


def test_filler_posts_have_no_notes(client):
    posts = client.get("/api/feed").json()["posts"]
    plain = [p for p in posts if not p["notes"] and not p["link"]]
    assert len(plain) >= 10
    assert all(p["machine_written"] for p in posts)


def test_coordinated_pattern_is_in_public_data_only(client):
    """The campaign is findable from text and timestamps, and nothing else marks it."""
    posts = client.get("/api/feed").json()["posts"]

    def words(p):
        return set(re.findall(r"[a-z0-9]+", p["text"].lower()))

    def minute(p):
        h, m, sec = p["created_at"][11:19].split(":")
        return p["created_at"][:10], int(h) * 60 + int(m) + int(sec) / 60

    def alike(a, b):
        return (minute(a)[0] == minute(b)[0] and abs(minute(a)[1] - minute(b)[1]) <= 10
                and len(words(a) & words(b)) / len(words(a) | words(b)) >= 0.8)

    clusters = [{q["author"]["id"] for q in posts if alike(p, q)} for p in posts]
    biggest = max(clusters, key=len)
    assert len(biggest) >= 8
    # No other group of look-alike posts exists, so the pattern is unambiguous.
    assert set().union(*(c for c in clusters if len(c) > 1)) == biggest
    for p in posts:
        assert set(p) == {"id", "url", "author", "text", "image", "created_at", "machine_written", "link", "notes"}
        assert set(p["author"]) == {"id", "handle", "display_name", "created_at", "signals"}
        assert re.fullmatch(r"a\d+", p["author"]["id"]) and re.fullmatch(r"/(posts|reels)/p\d+\.svg", p["image"])


def test_publication_rule(client):
    notes = [n for p in client.get("/api/feed").json()["posts"] for n in p["notes"]]
    assert any(n["shown"] for n in notes) and any(not n["shown"] for n in notes)
    for n in notes:
        assert n["shown"] == (n["i_n"] >= 0.40 and abs(n["f_n"]) < 0.5), n["id"]


def test_no_private_data_leaves_the_backend(client, seeded):
    feed = client.get("/api/feed").json()
    assert not PRIVATE_KEYS & set(keys_in(feed))
    conn = sqlite3.connect(seeded / "concorde.db")
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    account_columns = {r[1] for r in conn.execute("PRAGMA table_info(accounts)")}
    conn.close()
    assert "ratings" not in tables
    assert account_columns == {"id", "handle", "display_name", "created_at"}


def test_alerts_describe_patterns_not_people(client):
    feed = client.get("/api/feed").json()
    handles = {p["author"]["handle"] for p in feed["posts"]}
    for a in feed["alerts"]:
        text = json.dumps(a)
        assert not any(h in text for h in handles)
