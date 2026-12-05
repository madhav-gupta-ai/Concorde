"""The mock server answers every contract path with the shapes in docs/CONTRACT.md."""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.v1.mock import app

client = TestClient(app)
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
CELLS = ["A_yes", "A_no", "B_yes", "B_no", "N_yes", "N_no"]
STORY_KEYS = {"id", "title", "claim", "status", "first_seen", "reports", "signals"}
STATUSES = {"noted", "under_review", "no_note", "no_agreement"}
CARD_KEYS = {
    "note": {"type", "note_id", "text", "sources", "badge", "meta"},
    "under_review": {"type", "count"},
    "factcheck": {"type", "publisher", "headline", "url", "verdict"},
    "official": {"type", "service", "headline", "url"},
    "none": {"type"},
}


def check_story(story):
    assert set(story) == STORY_KEYS
    assert story["status"] in STATUSES
    assert set(story["signals"]) == {"impersonation", "copy_paste", "voting", "burst"}


def check_cards(cards):
    assert cards
    for card in cards:
        assert set(card) == CARD_KEYS[card["type"]]


def test_every_fixture_is_valid_json():
    for path in FIXTURES.glob("*.json"):
        json.loads(path.read_text(encoding="utf-8"))


def test_join():
    assert isinstance(client.post("/v1/join", json={}).json()["token"], str)


def test_resolve_reaches_every_card_type():
    seen = set()
    for url in ("https://x.com/a/status/1", "https://x.com/review/2", "https://x.com/unknown/3", None):
        out = client.post("/v1/resolve", json={"text": None, "url": url, "platform": "x", "report": True}).json()
        assert set(out) == {"story", "match", "cards"}
        assert out["match"]["method"] in ("link", "text", "none")
        if out["story"] is not None:
            check_story(out["story"])
        check_cards(out["cards"])
        seen |= {c["type"] for c in out["cards"]}
    assert seen == set(CARD_KEYS)


def test_create_story_echoes_claim():
    out = client.post("/v1/stories", json={"claim": "a typed claim", "url": None, "platform": None}).json()
    assert out["created"] is True and out["story"]["claim"] == "a typed claim"
    check_story(out["story"])
    check_cards(out["cards"])


def test_stories_views():
    for view in ("public", "partners"):
        for story in client.get(f"/v1/stories?view={view}").json():
            check_story(story)
    assert client.get("/v1/stories?view=other").status_code == 400


def test_queue():
    notes = client.get("/v1/queue?n=1").json()["notes"]
    assert len(notes) == 1
    assert set(notes[0]) == {"note_id", "story_title", "post_text", "note_text", "sources", "requested"}


def test_ballot_and_note():
    request = json.loads((FIXTURES / "ballots_request.json").read_text(encoding="utf-8"))
    assert client.post("/v1/ballots", json=request).json() == {"accepted": True}
    assert client.get("/v1/notes/n02").json() == {"status": "open", "released": None}
    released = client.get("/v1/notes/n01").json()["released"]
    assert list(released["cells"]) == CELLS and set(released) == {"cells", "epsilon", "n"}


def test_table():
    for item in client.get("/v1/table").json():
        assert set(item) == {"note_id", "post_text", "note_text", "polarity", "intercept"}
        assert -2 <= item["polarity"] <= 2
