"""Build the dataset files from content.json and content_more.json (invented, machine-written texts).

    python backend/standin/build.py

Writes stories.json, posts.jsonl, notes.json and reports.json next to this file, in the formats of docs/CONTRACT.md, section 3.
It assigns ids, invented post links and post times, and generates the report volumes (reports.json:
how many people reported each story in each hour, per platform). The texts are used unchanged.
Each story also gets an "origin": its first post as the website shows it (platform, an invented account name,
the post's text) and, for a story about a picture or a video, a drawing of it (pictures.py), written to
backend/v1/static/pictures/.
Deterministic (seed 42). The server moves all times at load so the newest post is 20 minutes old.
"""
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pictures

HERE = Path(__file__).parent
NOW = datetime(2026, 12, 3, 18, 0, tzinfo=timezone.utc)
# heat -> (oldest post, newest post) in hours before NOW
WINDOW = {5: (9, 0.3), 4: (30, 2), 3: (70, 20), 2: (120, 60), 1: (166, 110)}
# reports per story by heat: (fewest, most)
VOLUME = {5: (900, 2600), 4: (300, 900), 3: (150, 600), 2: (60, 300), 1: (20, 120)}
PLATFORMS = ["facebook", "x", "instagram", "tiktok"]
# how raters on the two sides answer a note of each quality
RATERS = {"good": (0.86, 0.80), "weak": (0.48, 0.42), "one_sided": (0.90, 0.22)}
PICTURED = {"ai image", "old footage"}  # kinds of story that are about a picture: each needs a drawing
PICTURES = HERE.parent / "v1" / "static" / "pictures"
FIRST_NAMES = ["lea", "hugo", "camille", "nico", "ines", "theo", "manon", "jules", "sarah", "yanis", "chloe", "bastien", "elodie", "karim", "margot", "remi"]


def poster(sid):
    """An invented account name for a story's first post. Its own generator, so the rest keeps its bytes."""
    rng = random.Random(f"poster-{sid}")
    return f"@{rng.choice(FIRST_NAMES)}{rng.choice('_.')}{rng.choice('bcdfglmprstv')}_{rng.randrange(1000, 9999)}"


def main():
    rng = random.Random(42)
    content = json.loads((HERE / "content.json").read_text(encoding="utf-8"))
    more = HERE / "content_more.json"
    if more.exists():
        content["stories"] += json.loads(more.read_text(encoding="utf-8"))["stories"]
    stories, posts, notes, reports = [], [], [], []
    for i, s in enumerate(content["stories"], 1):
        sid = f"s{i:02d}"
        old, new = WINDOW[s["heat"]]
        times = sorted(NOW - timedelta(hours=old - (old - new) * rng.random() ** (0.5 if s["heat"] >= 4 else 1)) for _ in s["posts"])
        origin = {"platform": s["posts"][0]["platform"], "poster": poster(sid), "text": s["posts"][0]["text"]}
        drawing = pictures.draw(s["title"])
        assert drawing or s.get("category") not in PICTURED, f"no drawing in pictures.py for: {s['title']}"
        if drawing:
            PICTURES.mkdir(exist_ok=True)
            (PICTURES / f"{sid}.svg").write_text(drawing, encoding="utf-8", newline="\n")
            origin["image"] = f"/static/pictures/{sid}.svg"
        stories.append({"id": sid, "title": s["title"], "claim": s["claim"], "first_seen": times[0].strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "scope": s["scope"], "signals_manual": {"impersonation": s["impersonation"], "voting": s["voting"]},
                        "factcheck": s["factcheck"] and {**s["factcheck"], "url": f"/source?story={sid}&fc=1"},
                        "official": s["official"],
                        **{k: s[k] for k in ("category", "region", "summary") if k in s}, "origin": origin})
        # report volume: one weight per hour from first seen to now; hot stories keep growing, old ones fade
        first = times[0].replace(minute=0, second=0, microsecond=0)
        hours = [first + timedelta(hours=h) for h in range(int((NOW - first).total_seconds() // 3600) + 1)]
        weights = []
        for k, h in enumerate(hours):
            x = k / max(1, len(hours) - 1)
            shape = (0.15 + x ** 2) if s["heat"] >= 4 else (x * 6 if x < 0.15 else max(0.03, 1 - x) ** 2)
            day = 0.25 if h.hour < 5 else 1.3 if 17 <= h.hour <= 21 else 1.0   # quiet nights, busy evenings (UTC)
            weights.append(shape * day * (0.6 + 0.8 * rng.random()))
        total = rng.randrange(*VOLUME[s["heat"]])
        mix = [rng.random() + (1.0 if p in {x["platform"] for x in s["posts"]} else 0.1) for p in PLATFORMS]
        for h, w in zip(hours, weights):
            for platform, m in zip(PLATFORMS, mix):
                n = round(total * w / sum(weights) * m / sum(mix))
                if n:
                    reports.append({"story_id": sid, "ts": h.strftime("%Y-%m-%dT%H:00:00Z"), "platform": platform, "n": n})
        for post, t in zip(s["posts"], times):
            pid = f"p{len(posts) + 1:03d}"
            posts.append({"id": pid, "story_id": sid, "platform": post["platform"], "url": f"https://{post['platform']}.example/post/{pid}",
                          "text": post["text"], "ts": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "lang": "en"})
        for k, n in enumerate(s["notes"]):
            nid = f"n{len(notes) + 1:02d}"
            # links stay on the site: /source shows the reference and what cites it (the server makes them absolute)
            note = {"id": nid, "story_id": sid, "text": n["text"], "author": "citizen",
                    "sources": [{"title": x["title"], "url": f"/source?story={sid}&note={nid}&i={j + 1}"} for j, x in enumerate(n["sources"])]}
            if i % 4 != 0:  # every fourth story keeps its notes open, so there is something to rate
                yes_a, yes_b = RATERS[n["quality"]]
                note["simulate"] = {"n": rng.randrange(90, 160), "yes_a": yes_a, "yes_b": yes_b}
            notes.append(note)
    for d in content["distractors"]:
        pid = f"p{len(posts) + 1:03d}"
        t = NOW - timedelta(hours=160 * rng.random())
        posts.append({"id": pid, "story_id": None, "platform": d["platform"], "url": f"https://{d['platform']}.example/post/{pid}",
                      "text": d["text"], "ts": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "lang": "en"})
    dump = lambda name, obj: (HERE / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    dump("stories.json", stories)
    dump("notes.json", notes)
    (HERE / "reports.json").write_text(json.dumps(reports, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    (HERE / "posts.jsonl").write_text("\n".join(json.dumps(p, ensure_ascii=False) for p in posts) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(stories)} stories, {len(posts)} posts, {len(notes)} notes, {sum(r['n'] for r in reports)} reports")


if __name__ == "__main__":
    main()
