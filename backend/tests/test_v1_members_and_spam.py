"""Posting a note by hand, invitation-only members, rate limits, and reports made in sync."""
import os

import pytest
from fastapi.testclient import TestClient

os.environ["CONCORDE_DB"] = ":memory:"

from backend.v1 import main, spam, stubs  # noqa: E402

client = TestClient(main.app)
URL = "https://example.org/standin/post/"


@pytest.fixture(autouse=True)
def fresh():
    main.reset()


def join():
    return {"X-Concorde-Token": client.post("/v1/join").json()["token"]}


def rate(h, note="n02"):
    return client.post("/v1/ballots", headers=h, json={"note_id": note, "requested": True, "contribution": stubs.encode(None, True)})


def share(h, n):
    return client.post("/v1/resolve", headers=h, json={"url": f"{URL}{n}"}).json()


def test_a_note_waits_for_1000_ratings_unless_the_team_posts_it():
    h = join()
    assert rate(h, "n01").status_code == 200
    card = share(h, 1)["cards"][0]
    assert card == {"type": "under_review", "count": 1, "ratings": 1, "needed": 1000}
    assert client.post("/v1/admin/post/n01").json() == {"status": "agreed", "released": None, "simulated": 0}
    card = share(h, 1)["cards"][0]
    assert card["type"] == "note" and card["badge"] == "early" and "Posted by the team" in card["meta"] and "1 rating." in card["meta"]
    assert client.post("/v1/admin/post/n01").status_code == 409
    assert rate(join(), "n01").status_code == 409
    assert client.post("/v1/admin/post/n02", headers={"x-forwarded-for": "1.2.3.4"}).status_code == 403


def test_invitation_only():
    guest, member = join(), join()
    code = client.post("/v1/admin/invites?n=1").json()["codes"][0]
    client.post("/v1/admin/members-only?on=true")
    assert rate(guest).status_code == 403
    assert client.post("/v1/join", json={"invite": "WRONG-CODE0"}, headers=guest).status_code == 400
    out = client.post("/v1/join", json={"invite": code.lower()}, headers=member).json()
    assert out == {"token": member["X-Concorde-Token"], "member": True}
    assert rate(member).status_code == 200
    assert client.post("/v1/join", json={"invite": code}, headers=guest).status_code == 400  # works once
    before = share(member, 10)["story"]["reports"]
    assert share(guest, 10)["story"]["reports"] == before  # a guest's report does not count
    stored = [r[0] for r in main.S.db.execute("select code_hash from invites")]
    assert code.replace("-", "") not in stored


def test_guessing_codes_is_slowed_down():
    codes = [client.post("/v1/join", json={"invite": f"NOPE{i}"}).status_code for i in range(12)]
    assert codes[:10] == [400] * 10 and codes[-1] == 429


def test_one_person_one_report_and_a_limit():
    h = join()
    assert share(h, 1)["story"]["reports"] == share(h, 1)["story"]["reports"]
    made = [client.post("/v1/stories", headers=h, json={"claim": f"claim {i}"}).status_code for i in range(11)]
    assert made == [200] * 10 + [429]


def test_bots_in_sync_count_as_one():
    posts = {"s01": 1, "s02": 7, "s04": 12}
    person = join()
    before = {s: share(person, n)["story"]["reports"] for s, n in posts.items()}
    for _ in range(20):
        bot = join()
        for n in posts.values():
            share(bot, n)
    for s, n in posts.items():
        story = share(person, n)["story"]
        # The person did the same within the window, so they are merged too: the group is one report.
        assert story["reports"] == before[s] and story["signals"]["coordinated"] is True
    assert share(person, 10)["story"]["signals"]["coordinated"] is False


def test_groups_need_repetition_and_timing():
    crowd = [(f"u{i}", "viral", i) for i in range(50)]
    assert spam.groups(crowd) == {}  # one story in common is not coordination
    slow = [(f"u{i}", s, i * 5000 + j) for i in range(5) for j, s in enumerate("abcd")]
    assert spam.groups(slow) == {}  # same stories, hours apart
    bots = [(f"b{i}", s, j * 9000 + i) for i in range(5) for j, s in enumerate("abcd")]
    found = spam.groups(crowd + slow + bots)
    assert set(found) == {f"b{i}" for i in range(5)} and len(set(found.values())) == 1


class NearGrouper(stubs.StubGrouper):
    """Stands for Sarah's grouper: no story for the text, but close posts."""
    def assign(self, text):
        return {"story_id": None, "score": 0.0, "borderline": False}

    def similar_posts(self, text, k=3):
        order = [("s01", 0.9, "rewording"), ("s01", 0.8, "rewording"), (None, 0.7, None), ("s02", 0.6, None), ("s03", 0.5, None)]
        return [{"story_id": s, "score": x, "match": m, "text": ""} for s, x, m in order][:k]


def test_a_post_without_a_note_gets_the_notes_of_the_closest_stories():
    client.post("/v1/admin/post/n01")
    main.S.grouper = NearGrouper([], [])
    h = join()
    near = client.post("/v1/resolve", headers=h, json={"text": "something new"}).json()["similar"]
    assert [(s["story"]["id"], s["match"]) for s in near] == [("s01", "rewording")]  # once per story, and only stories with a shown note
    assert [c["type"] for c in near[0]["cards"]] == ["note"]
    made = client.post("/v1/stories", headers=h, json={"claim": "something new"}).json()
    assert made["created"] and [s["story"]["id"] for s in made["similar"]] == ["s01"]


def test_a_post_with_a_note_gets_no_similar_notes():
    client.post("/v1/admin/post/n01")
    assert share(join(), 1)["similar"] == []


def test_the_stand_in_grouper_never_calls_a_close_post_a_match():
    hits = main.S.grouper.similar_posts("a photo shared as this week's flood in the city centre")
    assert 0 < len(hits) <= 3 and all(h["match"] is None for h in hits)


def test_every_form_of_an_instagram_link_is_the_same_post():
    h, made = join(), None
    for link in ("https://www.instagram.com/some.user/p/DgfCcpePsPU/?igsh=x", "https://www.instagram.com/p/DgfCcpePsPU",
                 "https://instagram.com/reel/DgfCcpePsPU/", "https://www.instagram.com/p/DgfCcpePsPUtoy3SdHuMiQWjPxsDVbnk3FKYL00/"):
        if not made:
            made = client.post("/v1/stories", headers=h, json={"claim": "zorblax quuxified plimsoll", "url": link}).json()
        assert client.post("/v1/resolve", headers=h, json={"url": link}).json()["story"]["id"] == made["story"]["id"], link
