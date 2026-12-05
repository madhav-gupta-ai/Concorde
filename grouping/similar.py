"""The 3 posts most similar to a text, with their community notes, from the backend's database.

    python -m grouping.similar "Eau du robinet interdite à Lyon pendant dix jours"
    python -m grouping.similar --post p001         # a post already in the database (left out of its own results)
    python -m grouping.similar --matches-only "..."  # only posts D3lta counts as a copy, rewording or translation
    python -m grouping.similar --json "..."

Reads backend/v1/concorde.db (env CONCORDE_DB). Until the backend has created it, reads the files the backend
seeds it from (data/, else backend/standin/), which hold the same posts and notes; notes then have no status yet.
Notes reach a post through its story: every note of the post's story is a note of the post.
"""
import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.environ.get("CONCORDE_DB", ROOT / "backend" / "v1" / "concorde.db"))


def seed_file(name):
    path = Path(os.environ.get("CONCORDE_DATA", ROOT / "data")) / name
    path = path if path.exists() else ROOT / "backend" / "standin" / name
    text = path.read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()] if name.endswith(".jsonl") else json.loads(text)


def load(db=DB):
    """(stories, posts, notes, source). Posts: id, story_id, platform, url, text, ts. Notes: id, story_id, text,
    sources, status."""
    if db.exists():
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        stories = [dict(r) for r in con.execute("select id, title, claim from stories")]
        posts = [dict(r) for r in con.execute("select id, story_id, platform, url, text, ts from posts")]
        notes = [{**dict(r), "sources": json.loads(r["sources"] or "[]")}
                 for r in con.execute("select id, story_id, text, sources, status from notes")]
        con.close()
        return stories, posts, notes, str(db)
    notes = [{"id": n["id"], "story_id": n["story_id"], "text": n["text"], "sources": n.get("sources", []), "status": None}
             for n in seed_file("notes.json")]
    return seed_file("stories.json"), seed_file("posts.jsonl"), notes, "seed files (no database yet)"


def with_notes(matches, notes):
    """Adds to each match the ids of its story's notes, and returns {"matches", "notes"}. "notes" lists once each
    note reached through a D3lta match, with the posts it came through ("via"). Notes of posts that are only close
    stay as ids on those posts: they may be about something else, so the app should ask the user first."""
    by_story = {}
    for n in notes:
        by_story.setdefault(n["story_id"], []).append(n)
    combined = {}
    for m in matches:
        mine = by_story.get(m["story_id"], []) if m["story_id"] else []
        m["notes"] = [n["id"] for n in mine]
        for n in mine if m["match"] else []:
            combined.setdefault(n["id"], {**n, "via": []})["via"].append(m["post_id"])
    return {"matches": matches, "notes": list(combined.values())}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("text", nargs="?", help="text of a post")
    ap.add_argument("--post", help="id of a post in the database, in place of text")
    ap.add_argument("-k", type=int, default=3)
    ap.add_argument("--matches-only", action="store_true", help="only posts D3lta counts as a match")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    stories, posts, notes, source = load()
    text = args.text
    if args.post:
        text = next((p["text"] for p in posts if p["id"] == args.post), None)
        if text is None:
            sys.exit(f"no post {args.post} in {source}")
    if not text:
        ap.error("give a text or --post")

    from grouping.api import Grouper  # loads the model: after the arguments are checked
    grouper = Grouper(stories, posts)
    out = with_notes(grouper.similar_posts(text, args.k, args.matches_only, exclude=args.post), notes)
    out = {"query": text, "source": source, **out}
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return
    print(f"{len(posts)} posts, {len(notes)} notes, from {source}\nquery: {text}\n")
    if not out["matches"]:
        print("no similar post" + (" (D3lta: no copy, rewording or translation)" if args.matches_only else ""))
    for i, m in enumerate(out["matches"], 1):
        print(f"{i}. {m['post_id']}  score {m['score']:.3f}  {m['match'] or 'close only, not a D3lta match'}  story {m['story_id']}  notes {m['notes'] or '-'}")
        print(f"   {m['text']}")
    if out["matches"] and not out["notes"]:
        print("\nno note through a D3lta match (notes of close posts: ask the user whether they apply)")
    for n in out["notes"]:
        print(f"\nnote {n['id']} (story {n['story_id']}, status {n['status'] or 'not rated yet'}, via {', '.join(n['via'])})\n   {n['text']}")


if __name__ == "__main__":
    main()
