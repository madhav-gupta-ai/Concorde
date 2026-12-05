"""Checks the coordination detector (seed/detect.py) on the seeded feed and on small made-up cases."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "seed"))

import detect  # noqa: E402

FEED = json.loads((ROOT / "contracts" / "fixtures" / "feed.example.json").read_text(encoding="utf-8"))
CAMPAIGN_DOMAIN = "verdane-courrier.example"


def as_input(post):
    link = post["link"] or {}
    return {"author": post["author"]["id"], "text": post["text"], "created_at": post["created_at"],
            "link_domain": link.get("domain"), "link_title": link.get("title")}


def campaign_posts():
    return [p for p in FEED["posts"] if p["link"] and p["link"]["domain"] == CAMPAIGN_DOMAIN]


def burst(n_accounts, minutes_apart=0.5, text="The ministry hid the flood report. Share before it is gone."):
    """n posts of the same text by n accounts, evenly spaced."""
    return [{"author": f"x{i}", "text": text,
             "created_at": f"2026-11-20T{10 + int(i * minutes_apart) // 60:02d}:"
                           f"{int(i * minutes_apart) % 60:02d}:{int(i * minutes_apart * 60) % 60:02d}Z"}
            for i in range(n_accounts)]


def test_finds_the_injected_pattern_with_the_real_numbers():
    injected = campaign_posts()
    alerts = detect.detect([as_input(p) for p in FEED["posts"]])
    assert len(alerts) == 1
    a = alerts[0]
    assert a["source"] == "detector" and a["pattern"] == "synchronized_link_sharing"
    assert a["post_count"] == len(injected) == 10
    assert a["account_count"] == len({p["author"]["id"] for p in injected}) == 10
    assert a["window_start"] == min(p["created_at"] for p in injected)
    assert a["window_end"] == max(p["created_at"] for p in injected)
    assert a["shared_domain"] == CAMPAIGN_DOMAIN
    assert a["narrative"] == injected[0]["link"]["title"]
    assert "10 accounts" in a["summary"] and "10 posts" in a["summary"]
    assert "not the whole campaign" in a["summary"] and "not proof of bad faith" in a["summary"]


def test_seeded_alert_is_the_detector_output():
    assert FEED["alerts"] == detect.detect([as_input(p) for p in FEED["posts"]])


def test_no_alert_on_filler_and_unrelated_political_posts():
    injected = {p["id"] for p in campaign_posts()}
    others = [p for p in FEED["posts"] if p["id"] not in injected]
    assert len(others) >= 25 and any(p["notes"] for p in others)
    assert detect.detect([as_input(p) for p in others]) == []


def test_alert_holds_no_account_or_post_identifier():
    posts = FEED["posts"]
    alerts = detect.detect([as_input(p) for p in posts])
    assert alerts
    text = json.dumps(alerts)
    for p in posts:
        assert p["author"]["handle"] not in text and p["url"] not in text
        for identifier in (p["id"], p["author"]["id"]):
            assert not re.search(rf"\b{re.escape(identifier)}\b", text), identifier
    assert set(alerts[0]) == {"id", "narrative", "pattern", "window_start", "window_end", "account_count",
                              "post_count", "shared_domain", "summary", "source"}
    # Without a shared link the narrative is built from the words all posts share, not from one post.
    plain = detect.detect(burst(detect.MIN_ACCOUNTS))
    assert plain[0]["shared_domain"] is None and plain[0]["pattern"] == "burst"
    assert not re.search(r"\bx\d\b", json.dumps(plain))


def test_no_alert_below_the_thresholds():
    injected = [as_input(p) for p in campaign_posts()]
    assert detect.detect(injected[:detect.MIN_ACCOUNTS])
    assert detect.detect(injected[:detect.MIN_ACCOUNTS - 1]) == []          # too few accounts
    assert detect.detect(burst(detect.MIN_ACCOUNTS))
    assert detect.detect(burst(detect.MIN_ACCOUNTS, minutes_apart=detect.WINDOW_MINUTES)) == []   # spread out
    one_account = [p | {"author": "x0"} for p in burst(detect.MIN_ACCOUNTS * 2)]
    assert detect.detect(one_account) == []                                # one account repeating itself
    different = [p | {"text": f"Topic {i}: {t}"} for i, (p, t) in enumerate(zip(burst(6), [
        "the harbour bridge reopens on Monday", "plum tart recipe for a rainy weekend",
        "tonight's debate starts at eight", "unemployment figures were revised",
        "the tram depot gets a new roof", "postal voting closes next Friday"]))]
    assert detect.detect(different) == []                                  # same minutes, different texts
