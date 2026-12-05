"""D3lta's rules (no model needed), then the Grouper on the backend's small test dataset."""
import json
from pathlib import Path

import pytest

for _package in ("sentence_transformers", "rapidfuzz", "py3langid"):  # pip install -r grouping/requirements.txt
    pytest.importorskip(_package)

from grouping.d3lta import clean, language, match_type, size  # noqa: E402


def entry(text, lang=None):
    g, _, t = clean(text)
    return {"grapheme": g, "size": size(g), "lang": language(t) if lang is None else lang}


def test_clean_drops_links_mentions_emoji_edge_hashtags_accents_and_punctuation():
    g, embed, lang = clean("#Lyon Eau du robinet INTERDITE à Lyon !! 😱 @someone https://x.example/a #partagez")
    assert g == "eaudurobinetinterditealyon"
    assert "https" not in embed and "@someone" not in embed and "😱" in embed
    assert lang == "Eau du robinet INTERDITE à Lyon !!"


def test_types():
    a = entry("Urgent : le vote de dimanche est reporté d'une semaine à cause de la grève")
    copy = entry("URGENT: le vote de dimanche est reporté d'une semaine, à cause de la grève !")
    other = entry("Le vote est repoussé de sept jours en raison du mouvement social, paraît-il")
    english = entry("Urgent: Sunday's vote is postponed by a week because of the strike", "en")
    assert match_type(a, copy, 0.72) == "copy-pasta"  # a copy counts from FLOOR
    assert match_type(a, copy, 0.69) is None           # but D3lta never looks below it
    assert match_type(a, other, 0.81) == "rewording" and match_type(a, other, 0.79) is None
    assert match_type(a, english, 0.81) == "translation" and match_type(a, english, 0.79) is None
    assert match_type(entry("trop vrai"), entry("trop vrai !"), 0.99) is None  # too short to tell


def test_unknown_language_is_not_a_translation():
    a, b = entry("x" * 30, ""), entry("y" * 30, "fr")
    assert match_type(a, b, 0.85) == "rewording"


def test_cjk_characters_count_twice():
    assert size("投票推迟一周因为罢工") == 20 and size("abc") == 3


@pytest.fixture(scope="module")
def grouper():
    from grouping.api import Grouper
    data = Path(__file__).resolve().parents[1] / "backend" / "tests" / "data"
    stories = json.loads((data / "stories.json").read_text())
    posts = [json.loads(line) for line in (data / "posts.jsonl").read_text().splitlines() if line.strip()]
    return Grouper(stories, posts)


def test_contract_and_similar_posts(grouper):
    out = grouper.assign("a forwarded message says the voting date has been moved by one week")
    assert out["story_id"] == "s02" and not out["borderline"] and set(out) >= {"story_id", "score", "borderline"}
    assert grouper.assign("recette du gratin dauphinois de ma grand-mère")["story_id"] is None
    assert grouper.signals("s01") == {"n_posts": 6, "n_near_copies": 4, "copy_paste": True}
    top = grouper.similar_posts("STAND-IN: The flood in the city centre this week, share before it is deleted", exclude="p003")
    assert len(top) == 3 and top[0]["match"] == "copy-pasta" and top[0]["story_id"] == "s01"
    assert all(m["post_id"] != "p003" for m in top) and top[0]["score"] >= top[-1]["score"]
    query = "a text that is only searched for, never stored by the server"
    grouper.similar_posts(query)
    assert grouper.index.embed.key(query) not in grouper.index.embed.known  # queries are not kept
    n = grouper.signals("s01")["n_posts"]
    grouper.add_post("s01", "STAND-IN: The flood in the city centre this week; share before it is deleted!!")
    assert grouper.signals("s01")["n_posts"] == n + 1
