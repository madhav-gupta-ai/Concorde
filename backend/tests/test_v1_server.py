"""The real server on the stand-in data: the five steps of the vertical slice, minus the phone."""
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ["CONCORDE_DB"] = ":memory:"
os.environ["CONCORDE_DATA"] = str(Path(__file__).parent / "data")  # a small fixed dataset, independent of backend/standin

from backend.v1 import main, stubs  # noqa: E402
from backend.v1.main import app, clean_url  # noqa: E402

client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh():
    main.reset()


def join():
    return {"X-Concorde-Token": client.post("/v1/join").json()["token"]}


def test_token_is_required():
    assert client.post("/v1/resolve", json={"url": "https://example.org/x"}).status_code == 401


def test_clean_url_strips_sharer_identifiers():
    assert clean_url("https://Example.org/p/1/?igsh=abc&utm_source=x&id=7#top") == "https://example.org/p/1?id=7"


def test_share_of_a_known_link_counts_a_report():
    h = join()
    before = client.post("/v1/resolve", json={"url": "https://example.org/standin/post/1?si=me", "report": False}, headers=h).json()
    assert before["match"]["method"] == "link" and before["story"]["id"] == "s01"
    after = client.post("/v1/resolve", json={"url": "https://example.org/standin/post/1", "platform": "x"}, headers=h).json()
    assert after["story"]["reports"] == before["story"]["reports"] + 1


def test_link_inside_shared_text_is_found():
    out = client.post("/v1/resolve", json={"text": "look at this https://example.org/standin/post/1?igsh=abc"}, headers=join()).json()
    assert out["match"]["method"] == "link"


def test_unknown_link_then_claim_makes_a_story_and_the_link_is_remembered():
    h = join()
    url = "https://x.com/someone/status/999"
    assert client.post("/v1/resolve", json={"url": url}, headers=h).json()["cards"] == [{"type": "none"}]
    made = client.post("/v1/stories", json={"claim": "The town hall will close every swimming pool in January", "url": url}, headers=h).json()
    assert made["created"] is True
    again = client.post("/v1/resolve", json={"url": url}, headers=h).json()
    assert again["story"]["id"] == made["story"]["id"]
    assert made["story"]["id"] in [s["id"] for s in client.get("/v1/stories?view=partners", headers=h).json()]


def test_claim_close_to_a_story_joins_it():
    made = client.post("/v1/stories", json={"claim": "a forwarded message says the voting date has been moved by one week"}, headers=join()).json()
    assert made["created"] is False and made["story"]["id"] == "s02"


def test_ratings_close_a_note_and_change_the_card():
    main.S.panel_size = 3
    for _ in range(3):
        h = join()
        note = next(n for n in client.get("/v1/queue?n=50", headers=h).json()["notes"] if n["note_id"] == "n01")
        assert note["requested"] is True
        ballot = {"note_id": "n01", "requested": True, "contribution": stubs.encode(None, True)}
        assert client.post("/v1/ballots", json=ballot, headers=h).json() == {"accepted": True}
    assert client.post("/v1/ballots", json=ballot, headers=h).status_code == 409  # closed
    released = client.get("/v1/notes/n01", headers=h).json()
    assert released["status"] == "agreed" and released["released"]["cells"]["N_yes"] == 3
    card = client.post("/v1/resolve", json={"url": "https://example.org/standin/post/1"}, headers=h).json()["cards"][0]
    assert card["type"] == "note" and card["badge"] == "soiree" and "3 people" in card["meta"]


def test_one_token_rates_a_note_once():
    h = join()
    ballot = {"note_id": "n02", "requested": False, "contribution": stubs.encode(None, False)}
    assert client.post("/v1/ballots", json=ballot, headers=h).status_code == 200
    assert client.post("/v1/ballots", json=ballot, headers=h).status_code == 409
    assert client.post("/v1/ballots", json={**ballot, "contribution": {"v": [5, 0, 0, 0, 0, 0]}}, headers=join()).status_code == 400


def test_large_panels_decide_and_the_card_counts_them():
    split = client.post("/v1/admin/simulate", json={"note_id": "n03", "n": 200, "yes_a": 0.9, "yes_b": 0.1}).json()
    assert split["status"] == "no_agreement"
    client.post("/v1/admin/simulate", json={"note_id": "n01", "n": 200, "yes_a": 0.9, "yes_b": 0.9})
    card = client.post("/v1/resolve", json={"url": "https://example.org/standin/post/1"}, headers=join()).json()["cards"][0]
    assert card["badge"] == "cross_side" and "200 people" in card["meta"]
    assert client.get("/v1/stories/s01", headers=join()).json()["notes"][0]["simulated"] == 200  # still counted apart in the data


def test_feed_filters_by_scope_and_public_view_hides_un_noted_stories():
    h = join()
    assert {i["scope"] for i in client.get("/v1/feed?scope=world", headers=h).json()} == {"world"}
    assert {i["pick"] for i in client.get("/v1/feed?scope=all&n=5", headers=h).json()} == {"trending", "random"}
    assert "s03" not in [s["id"] for s in client.get("/v1/stories?view=public", headers=h).json()]


def test_feed_opens_with_stories_that_have_an_agreed_note():
    h = join()
    assert not any(i["lead"] for i in client.get("/v1/feed?n=50", headers=h).json())  # nothing agreed yet
    client.post("/v1/admin/simulate", json={"note_id": "n01"})
    items = client.get("/v1/feed?n=50", headers=h).json()
    assert [i["lead"] for i in items[:2]] == [True, False] and items[0]["story"]["status"] == "noted"
    assert len({i["story"]["id"] for i in items}) == len(items)


def test_pages_and_csv_load():
    for path in ("/", "/events", "/rate", "/watchlist", "/partners", "/privacy", "/control", "/card", "/story", "/notifications", "/static/concorde.js", "/brand/favicon.svg"):
        assert client.get(path).status_code == 200, path
    assert client.get("/partners.csv").text.startswith("id,title,status")
    assert isinstance(client.get("/v1/events").json(), list)


def test_visitor_writes_a_note_and_it_enters_the_queue():
    h = join()
    bad = {"story_id": "s03", "text": "The newspaper's real site carries no such article.", "sources": []}
    assert client.post("/v1/notes", json=bad, headers=h).status_code == 400
    good = {**bad, "sources": [{"title": "the newspaper", "url": "https://example.org/real"}]}
    made = client.post("/v1/notes", json=good, headers=h).json()
    assert made["status"] == "open" and made["story"]["status"] == "under_review"
    assert made["note_id"] in [n["note_id"] for n in client.get("/v1/queue?n=50", headers=h).json()["notes"]]


def test_database_file_survives_a_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("CONCORDE_DB", str(tmp_path / "c.db"))
    main.reset()
    made = client.post("/v1/stories", json={"claim": "The bridge on the river will be demolished next month"}, headers=join()).json()
    client.post("/v1/admin/simulate", json={"note_id": "n01", "n": 50})
    main.reset(wipe=False)  # a restart
    h = join()
    assert made["story"]["id"] in [s["id"] for s in client.get("/v1/stories?view=partners", headers=h).json()]
    assert client.get("/v1/notes/n01", headers=h).json()["released"]["n"] == 50
    assert client.post("/v1/stories", json={"claim": "the bridge on the river will be demolished next month"}, headers=h).json()["created"] is False
    monkeypatch.setenv("CONCORDE_DB", ":memory:")
    main.reset()


def test_extension_list_cors_and_admin_lock():
    posts = client.get("/v1/noted-posts").json()
    assert posts and {"url", "story_id", "cards", "notes"} == set(posts[0])
    assert all(p["story_id"] != "s03" for p in posts)  # s03 has nothing to show
    pre = client.options("/v1/resolve", headers={"Origin": "chrome-extension://abc", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "x-concorde-token,content-type"})
    assert pre.status_code == 200 and pre.headers["access-control-allow-origin"] == "*"
    assert client.post("/v1/admin/reset", headers={"cf-connecting-ip": "1.2.3.4"}).status_code == 403


def test_story_detail_timeline_and_links_only_for_signal_stories():
    h = join()
    d = client.get("/v1/stories/s01", headers=h).json()  # s01 has the copy-paste signal
    assert len(d["timeline"]) == 28 and sum(w["reports"] for w in d["timeline"]) == d["story"]["reports"]
    assert d["post_urls"] and d["posts"]["n_near_copies"] >= 3 and sum(d["platforms"].values()) == d["story"]["reports"]
    assert client.get("/v1/stories/s01?view=public", headers=h).json()["post_urls"] == []
    assert client.get("/v1/stories/s05", headers=h).json()["post_urls"] == []  # no signal: no links, even for partners
    assert client.get("/v1/stories/zz", headers=h).status_code == 404


def test_rising_list_waits_48_hours(monkeypatch):
    h = join()
    assert client.get("/v1/stories?view=rising", headers=h).json() == []  # s03 has no note but is too recent
    monkeypatch.setattr(main, "RISING_DELAY_H", 0)
    assert [s["id"] for s in client.get("/v1/stories?view=rising", headers=h).json()] == ["s03"]


def test_dataset_can_mark_notes_as_rated_by_simulated_raters(tmp_path, monkeypatch):
    import json, shutil
    shutil.copytree(Path(__file__).parent / "data", tmp_path / "d")
    notes = json.loads((tmp_path / "d" / "notes.json").read_text(encoding="utf-8"))
    notes[0]["simulate"] = {"n": 80, "yes_a": 0.9, "yes_b": 0.9}
    (tmp_path / "d" / "notes.json").write_text(json.dumps(notes), encoding="utf-8")
    monkeypatch.setenv("CONCORDE_DATA", str(tmp_path / "d"))
    main.reset()
    out = client.get("/v1/notes/n01", headers=join()).json()
    assert out["status"] == "agreed" and out["released"]["n"] == 80
    monkeypatch.undo()
    main.reset()


def test_surge_makes_a_story_high_risk_and_notifies_once():
    h = join()
    assert client.get("/v1/alerts", headers=h).json() == []
    start = client.get("/v1/notifications", headers=h).json()["latest"]
    client.post("/v1/admin/surge", json={"story_id": "s03", "n": 1000, "hours": 3})
    top = client.get("/v1/alerts", headers=h).json()[0]
    assert top["story"]["id"] == "s03" and top["level"] == "high" and top["reports_24h"] >= 1000
    assert any("reports in the last 24 hours" in r for r in top["reasons"])
    client.post("/v1/admin/surge", json={"story_id": "s03", "n": 10})
    new = client.get(f"/v1/notifications?since={start}", headers=h).json()
    assert [n["kind"] for n in new["notifications"]] == ["spreading"] and new["notifications"][0]["story_id"] == "s03"
    assert client.get(f"/v1/notifications?since={new['latest']}", headers=h).json()["notifications"] == []


def test_raters_are_told_when_their_note_is_decided_and_everyone_when_a_note_is_proposed():
    main.S.panel_size = 1
    rater, other = join(), join()
    since = client.get("/v1/notifications", headers=rater).json()["latest"]
    client.post("/v1/ballots", json={"note_id": "n02", "requested": True, "contribution": stubs.encode(None, True)}, headers=rater)
    kinds = lambda h: [n["kind"] for n in client.get(f"/v1/notifications?since={since}", headers=h).json()["notifications"]]
    assert kinds(rater) == ["decided"] and kinds(other) == []
    client.post("/v1/notes", json={"story_id": "s03", "text": "The newspaper's real site carries no such article.", "sources": [{"url": "https://example.org/real"}]}, headers=other)
    assert kinds(other) == ["rating_needed"]
    client.post("/v1/admin/notify", json={"title": "Soirée tonight", "body": "19:00"})
    assert kinds(other)[-1] == "message"


def test_stats_and_report_volumes(tmp_path, monkeypatch):
    import json, shutil
    shutil.copytree(Path(__file__).parent / "data", tmp_path / "d")
    (tmp_path / "d" / "reports.json").write_text(json.dumps([{"story_id": "s02", "ts": "2026-12-02T10:00:00Z", "platform": "x", "n": 700}]), encoding="utf-8")
    monkeypatch.setenv("CONCORDE_DATA", str(tmp_path / "d"))
    before = client.get("/v1/stats").json()["reports"]
    main.reset()
    st = client.get("/v1/stats").json()
    assert st["reports"] == before + 700 and st["reporters"] > 700 and st["stories"] == 5
    inbox = client.get("/v1/notifications", headers=join()).json()["notifications"]  # seeding leaves a short inbox of earlier items
    assert inbox and {n["kind"] for n in inbox} <= {"spreading", "rating_needed"} and "s02" in [n["story_id"] for n in inbox]
    assert "members" in st and "circles" in st
    monkeypatch.undo()
    main.reset()


def test_editorial_content_and_any_static_page():
    assert isinstance(client.get("/v1/circles").json(), list) and isinstance(client.get("/v1/site").json(), dict)
    assert client.get("/nope").status_code == 404 and client.get("/..%2Fmain").status_code == 404
    item = client.get("/v1/feed?scope=all&n=1", headers=join()).json()[0]
    assert item["extra"] == {} and client.get("/v1/stories/s01", headers=join()).json()["extra"] == {}


def test_layer_dataset_is_added_and_model_scored_notes_follow_the_model_rule(tmp_path, monkeypatch):
    """data/layer (written by seed/seed.py) is added to the dataset in use. A note that carries the model's
    i_n and f_n is decided by the publication rule, whatever its ballot cells say."""
    import json
    import shutil
    shutil.copytree(Path(__file__).parent / "data", tmp_path, dirs_exist_ok=True)
    layer = tmp_path / "layer"
    layer.mkdir()
    (layer / "stories.json").write_text(json.dumps([{"id": "p17", "title": "LAYER", "claim": "LAYER: an invented claim about a register", "first_seen": "2026-11-20T09:00:00Z"}]))
    (layer / "posts.jsonl").write_text(json.dumps({"id": "layer-p17", "story_id": "p17", "platform": "instagram", "url": "https://www.instagram.com/p/DEMOcode1/", "text": "", "ts": "2026-11-20T09:00:00Z"}) + chr(10))
    both = {"n": 60, "share_a": 0.5, "yes_a": 0.95, "yes_b": 0.95}
    (layer / "notes.json").write_text(json.dumps([
        {"id": "seed-n1", "story_id": "p17", "text": "LAYER: shown by the model", "author": "quiet-heron-27", "simulate": both, "i_n": 0.45, "f_n": 0.02, "reason": "both camps"},
        # both sides rate it helpful, so the cell rule would agree; the model says it belongs to one side
        {"id": "seed-n2", "story_id": "p17", "text": "LAYER: one-sided by the model", "author": "level-orchard-15", "simulate": both, "i_n": 0.45, "f_n": 0.8}]))
    monkeypatch.setenv("CONCORDE_DATA", str(tmp_path))
    main.reset()
    assert main.S.sources["layer/notes.json"]
    entry = next(p for p in client.get("/v1/noted-posts").json() if p["story_id"] == "p17")
    assert entry["url"] == "https://www.instagram.com/p/DEMOcode1"
    assert [c["note_id"] for c in entry["cards"] if c["type"] == "note"] == ["seed-n1"]
    notes = {n["note_id"]: n for n in entry["notes"]}
    assert notes["seed-n1"]["status"] == "agreed" and notes["seed-n1"]["extra"]["i_n"] == 0.45 and notes["seed-n1"]["author"] == "quiet-heron-27"
    assert notes["seed-n2"]["status"] == "no_agreement" and notes["seed-n2"]["released"]["n"] == 60
    assert client.get("/v1/health").json()["model_rule"] == {"i_n_min": 0.4, "f_n_abs_max": 0.5}
    assert any(p["story_id"] == "s01" for p in client.get("/v1/noted-posts").json())  # the main dataset is still there



def test_site_links_are_sent_absolute(tmp_path, monkeypatch):
    import json, shutil
    shutil.copytree(Path(__file__).parent / "data", tmp_path / "d")
    notes = json.loads((tmp_path / "d" / "notes.json").read_text(encoding="utf-8"))
    notes[0]["sources"] = [{"title": "a statement", "url": "/source?story=s01&note=n01&i=1"}]
    (tmp_path / "d" / "notes.json").write_text(json.dumps(notes), encoding="utf-8")
    monkeypatch.setenv("CONCORDE_DATA", str(tmp_path / "d"))
    main.reset()
    h = {**join(), "host": "demo.example", "x-forwarded-proto": "https"}
    urls = [n["sources"][0]["url"] for n in client.get("/v1/queue?n=50", headers=h).json()["notes"]]
    assert "https://demo.example/source?story=s01&note=n01&i=1" in urls
    assert client.get("/source").status_code == 200
    monkeypatch.undo()
    main.reset()
