"""Deterministic seed for the Concorde demo. Standard library only.

    python seed/seed.py            writes backend/concorde.db, contracts/fixtures/, web/public/posts/, sim/data/
    python seed/seed.py --out DIR  writes everything under DIR instead (used by the tests)

Same seed, same bytes: no clock, no unseeded randomness.

What goes where:
- backend/concorde.db    public data only (posts, notes with i_n / f_n, signals, the alerts that
                         seed/detect.py finds in the posts)
- contracts/fixtures/    example API responses, built by the same queries the API uses
- web/public/posts/      one generated SVG per post (seed/images.py). Every *.svg there is rewritten.
- web/public/reels/      the same for the posts that are a short animation instead of a picture
- extension/data/        noted-posts.js, the list of noted posts the browser extension ships with:
                         per post only its id, URL, link signals and notes, never its text or author.
                         sources/ holds the documents that notes cite (seed/sources.py)
- data/layer/            the same noted posts as a dataset for the /v1 server (backend/v1), which adds it to
                         its own: one story per noted post, the post's addresses (the Pictora one and the
                         real ones of extension/bindings.js) and its notes with the model's numbers. With it
                         the website, the phone app and the extension all read the same notes from the server
- backend/v1/static/posts/, reels/   a copy of the pictures of those noted posts, for the website's pages
- sim/data/ratings.csv   simulated individual ratings, for pieces 2-4 only. These never enter
                         the backend database: whoever holds them can rebuild viewpoints.

Note scores: if sim/results/note_scores.json exists (written by sim/score_notes.py from the ratings
above), the notes get the bridging model's i_n / f_n and "scores_source": "model". Otherwise they
get seeded placeholders ("scores_source": "mock"). The publication rule is applied for real either way.
"""
import argparse
import csv
import json
import random
import re
import shutil
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import content  # noqa: E402
import detect  # noqa: E402
import images  # noqa: E402
import sources  # noqa: E402
from backend.app import db  # noqa: E402

SEED = 42
DEMO_NOW = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
ALIAS_FIRST = ["quiet", "patient", "careful", "steady", "curious", "plain", "early", "level"]
ALIAS_SECOND = ["heron", "lantern", "harbour", "maple", "compass", "ferry", "orchard", "quill"]
N_WRITERS = 6
HOST = "https://pictora.example"   # the fictional host platform; notes are keyed to post URLs on it

# One noted post that exists only for the demo video and only in the extension's list (see
# extension/bindings.js). It is not in the feed, and its scores are set by hand, not by the model.
HAND_NOTED = {
    "id": "p90", "url": f"{HOST}/p/p90", "link": None,
    "notes": [{
        "id": "n90", "post_id": "p90",
        "text": "No study links pastries to cancer. The post gives no source.",
        "author": "quiet-heron-27", "created_at": "2026-12-03T14:40:00Z", "sources": [],
        "machine_written": True, "i_n": 0.488, "f_n": 0.02, "shown": True,
        "reason": "Raters from both camps found this note helpful.", "scores_source": "hand",
        "camp_helpful_share": [{"camp": "camp_a", "share": 0.91, "ratings": 214},
                               {"camp": "camp_b", "share": 0.89, "ratings": 198}],
    }],
}

HAND_TEXT = {"p90": "Too much pain au chocolat causes cancer."}  # the text of that post, for the server's dataset only

# Simulated raters, same shape as the quick test in concorde_sim.py.
N_RATERS = 2000
N_NOTES = 60
RATINGS_PER_RATER = 15
KINDS = ["bridging", "camp_a", "camp_b", "unhelpful"]
TRUE_PARAMS = {  # kind -> (i_n, f_n) used to generate ratings
    "bridging": (0.45, 0.0),
    "camp_a": (0.0, -0.45),
    "camp_b": (0.0, 0.45),
    "unhelpful": (-0.3, 0.0),
}


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def build_posts(rng):
    """Returns accounts, posts and notes as plain dicts, with ids assigned."""
    accounts = [dict(zip(("id", "handle", "display_name", "created_at", "type"), a)) for a in content.ACCOUNTS]
    posts = []
    for p in content.POSTS:
        posts.append({
            "author_id": p["author"],
            "text": p["text"],
            "created_at": DEMO_NOW - timedelta(minutes=p["minutes_ago"]),
            "link": p["link"],
            "notes": list(p["notes"]),
            "visual": content.STYLE_BY_AUTHOR.get(p["author"], {"style": "quote"}),
        })
    for p in content.FILLER:
        posts.append({
            "author_id": p["author"],
            "text": p["text"],
            "created_at": DEMO_NOW - timedelta(minutes=p["minutes_ago"]),
            "link": None,
            "notes": [],
            "visual": {"style": "scene", "kind": p["image"]},
        })

    # The campaign. Its accounts and posts are built like any other: nothing stored says they belong together.
    c = content.CAMPAIGN
    start = DEMO_NOW - timedelta(minutes=c["start_minutes_ago"])
    campaign = []
    for text in c["texts"]:
        acc_id = f"a{len(accounts) + 1:02d}"
        accounts.append({
            "id": acc_id,
            "handle": f"@verdane_voice_{rng.randrange(1000, 9999)}",
            "display_name": rng.choice(["Verdane Voice", "Truth for Verdane", "Verdane Patriot", "Free Verdane"]),
            "created_at": (DEMO_NOW - timedelta(days=rng.randint(1, 4))).strftime("%Y-%m-%d"),
            "type": "person",
        })
        campaign.append({
            "author_id": acc_id,
            "text": text,
            "created_at": start + timedelta(seconds=rng.randrange(c["window_minutes"] * 60)),
            "link": c["link"],
            "notes": [],
            "visual": content.CAMPAIGN_STYLE,
        })
    campaign.sort(key=lambda p: (p["created_at"], p["author_id"]))
    for rank, campaign_notes in c["notes"].items():
        campaign[rank]["notes"] = list(campaign_notes)
    posts += campaign
    assert len({a["handle"] for a in accounts}) == len(accounts)

    posts.sort(key=lambda p: (p["created_at"], p["author_id"]))

    # The posts of content.MORE come after all of the above, with their own accounts, so that every
    # older account, post and note keeps its id: the extension's demo bindings (extension/bindings.js)
    # point at post ids. The feed is ordered by time, so the newer posts still mix in with the older.
    more_ids = {}
    for key, (handle, name, created, kind) in content.MORE_ACCOUNTS.items():
        more_ids[key] = f"a{len(accounts) + 1:02d}"
        accounts.append({"id": more_ids[key], "handle": handle, "display_name": name, "created_at": created, "type": kind})
    assert len({a["handle"] for a in accounts}) == len(accounts)
    more = [{
        "author_id": more_ids[p["author"]],
        "text": p["text"],
        "created_at": DEMO_NOW - timedelta(minutes=p["minutes_ago"]),
        "link": p["link"],
        "notes": list(p["notes"]),
        "visual": p["visual"],
    } for p in content.MORE]
    more.sort(key=lambda p: (p["created_at"], p["author_id"]))
    older_posts = len(posts)
    posts += more

    notes = []
    for i, p in enumerate(posts):
        p["id"] = f"p{i + 1:02d}"
        p["url"] = f"{HOST}/p/{p['id']}"
        # A reel is taller than a picture; the host tells them apart by the folder.
        p["image"] = f"/{'reels' if p['visual']['style'] == 'reel' else 'posts'}/{p['id']}.svg"
        for position, (kind, text, *rest) in enumerate(p.pop("notes")):
            notes.append({"post_id": p["id"], "position": position, "kind": kind, "text": text,
                          "sources": rest[0] if rest else [], "post_created_at": p["created_at"],
                          "older": i < older_posts})
    # Who wrote each note and when. Writers appear under an alias, never a name; its own generator,
    # so the rest of the world stays byte-identical.
    meta_rng = random.Random(f"{SEED}-note-meta")
    # A small pool of writers, so that a writer's page has more than one note on it.
    writers = [f"{a}-{b}-{meta_rng.randrange(10, 100)}"
               for a, b in zip(meta_rng.sample(ALIAS_FIRST, N_WRITERS), meta_rng.sample(ALIAS_SECOND, N_WRITERS))]
    for i, n in enumerate(notes):
        n["id"] = f"n{i + 1:02d}"
        n["author"] = meta_rng.choice(writers)
        age = max(2, int((DEMO_NOW - n.pop("post_created_at")).total_seconds() // 60))
        n["created_at"] = DEMO_NOW - timedelta(minutes=meta_rng.randrange(1, age))
    return accounts, posts, notes


def write_images(public, posts, accounts):
    """One SVG per post, in public/posts or public/reels. Old ones are removed first."""
    for name in ("posts", "reels"):
        (public / name).mkdir(parents=True, exist_ok=True)
        for old in (public / name).glob("*.svg"):
            old.unlink()
    by_id = {a["id"]: a for a in accounts}
    for p in posts:
        author = by_id[p["author_id"]]
        svg = images.render(p["visual"], p["text"], author["handle"], author["display_name"])
        with open(public / p["image"].lstrip("/"), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)


def simulated_slots(notes, rng):
    """Which note of the simulated world each note under a post is, and the kind of all N_NOTES.

    The older notes are the first ones. Every other slot has a kind drawn at random, and a newer
    note takes a free slot of its own kind where one is left, so that adding notes changes as few
    of the simulated ratings as possible. Slots that no post uses are background notes."""
    older = [n for n in notes if n["older"]]
    kinds = [n["kind"] for n in older] + [rng.choice(KINDS) for _ in range(N_NOTES - len(older))]
    free = list(range(len(older), N_NOTES))
    for slot, n in enumerate(older):
        n["slot"] = slot
    for n in notes:
        if not n["older"]:
            n["slot"] = next((i for i in free if kinds[i] == n["kind"]), free[0])
            free.remove(n["slot"])
            kinds[n["slot"]] = n["kind"]
    return kinds


def simulate_ratings(rng, kinds):
    """Who rated what. A rater's camp and f_u exist only inside this loop and are never stored."""
    rows = []
    tally = [{"camp_a": [0, 0], "camp_b": [0, 0]} for _ in kinds]
    for u in range(N_RATERS):
        camp = "camp_a" if rng.random() < 0.5 else "camp_b"
        f_u = (-1.0 if camp == "camp_a" else 1.0) + 0.3 * rng.gauss(0, 1)
        i_u = 0.1 * rng.gauss(0, 1)
        for n in sorted(rng.sample(range(len(kinds)), RATINGS_PER_RATER)):
            i_n, f_n = TRUE_PARAMS[kinds[n]]
            p = min(1.0, max(0.0, 0.5 + i_u + i_n + f_u * f_n))
            r = 1 if rng.random() < p else 0
            rows.append((u, n, r))
            tally[n][camp][0] += r
            tally[n][camp][1] += 1
    return rows, tally


def mock_scores(rng, kind):
    if kind == "bridging":
        i_n, f_n = rng.uniform(0.41, 0.52), rng.uniform(-0.12, 0.12)
    elif kind == "camp_a":
        i_n, f_n = rng.uniform(-0.02, 0.10), -rng.uniform(0.44, 0.62)
    elif kind == "camp_b":
        i_n, f_n = rng.uniform(-0.02, 0.10), rng.uniform(0.44, 0.62)
    else:
        i_n, f_n = rng.uniform(-0.35, -0.20), rng.uniform(-0.10, 0.10)
    return round(i_n, 2), round(f_n, 2)


def model_scores(notes):
    """The bridging model's scores for every note, or None if the file is missing or incomplete."""
    path = ROOT / "sim" / "results" / "note_scores.json"
    if not path.exists():
        return None
    scores = json.loads(path.read_text(encoding="utf-8"))["scores"]
    if any(n["id"] not in scores for n in notes):
        return None
    return scores


def account_signals(acc):
    created = datetime.strptime(acc["created_at"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    days = (DEMO_NOW - created).days
    signals = []
    if days < 30:
        signals.append(("account_age", "New account", "caution",
                        f"This account was created {days} days ago.", "Public account creation date."))
    else:
        signals.append(("account_age", f"Active since {created.year}", "neutral",
                        f"This account was created in {created.year}.", "Public account creation date."))
    if acc["type"] == "institution":
        signals.append(("verified_institution", "Verified institution", "positive",
                        "The identity of this account was confirmed against the public register of state institutions.",
                        "Public institutions register."))
    if acc["type"] == "outlet":
        signals.append(("corrections_policy", "Publishes corrections", "positive",
                        "This outlet has a public corrections policy and a visible history of corrections.",
                        "The outlet's public corrections page."))
    return signals


def find_alerts(posts):
    """Runs the coordination detector on the public post data. It gets no hint about the campaign."""
    return detect.detect([{
        "author": p["author_id"],
        "text": p["text"],
        "created_at": iso(p["created_at"]),
        "link_domain": content.LINKS[p["link"]]["domain"] if p["link"] else None,
        "link_title": content.LINKS[p["link"]]["title"] if p["link"] else None,
    } for p in posts])


def write_db(path, accounts, posts, notes, tally, source, alerts):
    if path.exists():
        path.unlink()
    conn = sqlite3.connect(path)
    conn.executescript(db.SCHEMA)

    def add_signals(subject_type, subject_id, signals):
        for pos, (kind, label, tone, explanation, basis) in enumerate(signals):
            conn.execute("INSERT INTO signals VALUES (?,?,?,?,?,?,?,?,?)",
                         (f"s-{subject_id}-{kind}", subject_type, subject_id, pos, kind, label, tone, explanation, basis))

    for a in accounts:
        conn.execute("INSERT INTO accounts VALUES (?,?,?,?)", (a["id"], a["handle"], a["display_name"], a["created_at"]))
        add_signals("account", a["id"], account_signals(a))
    for link_id, l in content.LINKS.items():
        conn.execute("INSERT INTO links VALUES (?,?,?)", (link_id, l["domain"], l["title"]))
        add_signals("link", link_id, l["signals"])
    for p in posts:
        conn.execute("INSERT INTO posts VALUES (?,?,?,?,?,?,?,1)",
                     (p["id"], p["url"], p["author_id"], p["text"], p["image"], iso(p["created_at"]), p["link"]))
    for n in notes:
        conn.execute("INSERT INTO notes VALUES (?,?,?,?,1,?,?,?,?,?,?,?,?)",
                     (n["id"], n["post_id"], n["position"], n["text"], n["i_n"], n["f_n"],
                      int(db.is_shown(n["i_n"], n["f_n"])), db.note_reason(n["i_n"], n["f_n"]), source,
                      n["author"], iso(n["created_at"]), json.dumps(n["sources"])))
        for camp, (helpful, total) in tally[n["slot"]].items():
            conn.execute("INSERT INTO note_camp_share VALUES (?,?,?,?)",
                         (n["id"], camp, round(helpful / total, 2), total))

    for a in alerts:
        conn.execute("INSERT INTO alerts VALUES (?,?,?,?,?,?,?,?,?,?)", (
            a["id"], a["narrative"], a["pattern"], a["window_start"], a["window_end"],
            a["account_count"], a["post_count"], a["shared_domain"], a["summary"], a["source"]))

    for key, value in {"seed": SEED, "demo_now": iso(DEMO_NOW), "scores_source": source, "camps": content.CAMPS}.items():
        conn.execute("INSERT INTO meta VALUES (?,?)", (key, json.dumps(value)))
    conn.commit()
    conn.close()


def write_json(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def write_noted_posts(path, feed):
    """The list the browser extension matches posts against, as a script it loads with no request.
    Only what the layer may know: id, URL, link signals and notes. No text, author or image."""
    noted = {
        "meta": feed["meta"],
        "posts": [{"id": p["id"], "url": p["url"], "link": p["link"], "notes": p["notes"]}
                  for p in feed["posts"] if p["notes"] or (p["link"] and p["link"]["signals"])] + [HAND_NOTED],
    }
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("// Generated by seed/seed.py. Do not edit by hand.\n")
        f.write("// The last entry, p90 / n90, is not a seeded post: it was added on 3 December for the demo video\n"
                '// ("Too much pain au chocolat causes cancer."). Its numbers are set by hand in seed/seed.py to give\n'
                "// the video's score of 72, they are not computed by the model.\n")
        f.write("globalThis.CONCORDE_NOTED_POSTS = ")
        json.dump(noted, f, indent=2, ensure_ascii=False)
        f.write(";\n")


def real_address(key):
    """A post address that extension/src/urls.js turns back into this key."""
    platform, _, code = key.partition(":")
    if platform == "instagram":
        return f"https://www.instagram.com/p/{code}/"
    if code.isdigit():  # a Facebook photo
        return f"https://www.facebook.com/photo/?fbid={code}"
    return f"https://www.facebook.com/permalink.php?story_fbid={code}"


def write_layer(path, feed, bindings_js):
    """The noted posts as a dataset the /v1 server adds to its own (backend/v1/main.py, ADDON).
    One story per noted post. Its posts are the Pictora address and every real address bound to it in
    extension/bindings.js (posts of our own demo accounts). A note keeps the model's numbers, so the
    server decides it by the model's publication rule and hands the numbers on to the extension.
    "origin" is what the website shows of the post itself: where it was posted, by whom, and its picture
    (main copies the picture next to the site's pages). A post with no real address counts as Instagram."""
    bound = {}
    if bindings_js.exists():
        for key, post_id in re.findall(r"^\s*'((?:instagram|facebook):[\w.-]+)':\s*'(\w+)'", bindings_js.read_text(encoding="utf-8"), re.M):
            bound.setdefault(post_id, []).append(key)
    texts = {p["id"]: p for p in feed["posts"]}
    stories, posts, notes = [], [], []
    for p in [q for q in feed["posts"] if q["notes"]] + [HAND_NOTED]:
        text = texts.get(p["id"], {}).get("text") or HAND_TEXT[p["id"]]
        at = texts.get(p["id"], {}).get("created_at") or p["notes"][0]["created_at"]
        title = (p["link"] or {}).get("title") or (text if len(text) <= 90 else text[:90].rsplit(" ", 1)[0] + "…")
        stories.append({"id": p["id"], "title": title, "claim": text, "first_seen": at, "scope": "world",
                        "signals_manual": {}, "factcheck": None, "official": None,
                        "layer": "seed", "simulated": True, "machine_written": True, "link": p["link"]})
        if p["id"] in texts:  # the hand-noted post is not in the feed: it has no author and no picture
            real = bound.get(p["id"], [])
            stories[-1]["origin"] = {"platform": real[0].split(":")[0] if real else "instagram",
                                     "poster": texts[p["id"]]["author"]["handle"], "image": "/static" + texts[p["id"]]["image"]}
        posts.append({"id": f"layer-{p['id']}", "story_id": p["id"], "platform": "pictora", "url": p["url"], "text": text, "ts": at, "lang": "en"})
        for i, key in enumerate(bound.get(p["id"], []), 1):
            # The same post under a real address: no text, so it is not counted as a copy of itself.
            posts.append({"id": f"layer-{p['id']}-{i}", "story_id": p["id"], "platform": key.split(":")[0],
                          "url": real_address(key), "text": "", "ts": at, "lang": "en"})
        for n in p["notes"]:
            a, b = n["camp_helpful_share"]
            total = a["ratings"] + b["ratings"]
            notes.append({
                "id": f"seed-{n['id']}", "story_id": p["id"], "text": n["text"], "author": n["author"],
                "sources": [{"title": s["title"], "url": s["url"]} for s in n["sources"] if s.get("url")],
                "simulate": {"n": total, "share_a": round(a["ratings"] / total, 4), "yes_a": a["share"], "yes_b": b["share"]},
                # passed through by the server: what the extension draws its panel from
                "seed_id": n["id"], "created_at": n["created_at"], "machine_written": n["machine_written"],
                "i_n": n["i_n"], "f_n": n["f_n"], "shown": n["shown"], "reason": n["reason"],
                "scores_source": n["scores_source"], "camp_helpful_share": n["camp_helpful_share"],
                "sources_full": n["sources"]})
    path.mkdir(parents=True, exist_ok=True)
    write_json(path / "stories.json", stories)
    write_json(path / "notes.json", notes)
    with open(path / "posts.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for row in posts:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(stories), len(posts), len(notes), [s["origin"]["image"] for s in stories if "origin" in s]


def write_csv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, help="write everything under this directory instead of the repo")
    args = ap.parse_args()
    if args.out:
        db_path, fixtures, sim_data = args.out / "concorde.db", args.out / "fixtures", args.out / "sim-data"
        image_dir, ext_data = args.out / "web-public" / "posts", args.out / "extension-data"
        layer, site = args.out / "data-layer", args.out / "site-static"
    else:
        db_path, fixtures, sim_data = db.DEFAULT_DB, ROOT / "contracts" / "fixtures", ROOT / "sim" / "data"
        image_dir, ext_data = ROOT / "web" / "public" / "posts", ROOT / "extension" / "data"
        layer, site = ROOT / "data" / "layer", ROOT / "backend" / "v1" / "static"
    for d in (db_path.parent, fixtures, sim_data, ext_data):
        d.mkdir(parents=True, exist_ok=True)

    accounts, posts, notes = build_posts(random.Random(f"{SEED}-world"))

    # The notes under posts are some of the notes of the simulated world; the rest are background.
    kinds = simulated_slots(notes, random.Random(f"{SEED}-kinds"))
    rows, tally = simulate_ratings(random.Random(f"{SEED}-ratings"), kinds)

    score_rng = random.Random(f"{SEED}-scores")
    scores = model_scores(notes)
    for n in notes:
        n["i_n"], n["f_n"] = mock_scores(score_rng, n["kind"])
        if scores:
            n["i_n"], n["f_n"] = scores[n["id"]]["i_n"], scores[n["id"]]["f_n"]

    alerts = find_alerts(posts)
    write_db(db_path, accounts, posts, notes, tally, "model" if scores else "mock", alerts)
    write_images(image_dir.parent, posts, accounts)
    write_csv(sim_data / "ratings.csv", ["user", "note", "rating"], rows)
    in_slot = {n["slot"]: n["id"] for n in notes}
    write_csv(sim_data / "notes.csv", ["note", "note_id", "kind"],
              [(i, in_slot.get(i, ""), k) for i, k in enumerate(kinds)])

    conn = db.connect(db_path)
    feed = db.get_feed(conn)
    with_notes = next(p for p in feed["posts"] if len(p["notes"]) >= 2)
    write_json(fixtures / "feed.example.json", feed)
    write_json(fixtures / "post.example.json", db.get_post(conn, with_notes["id"]))
    write_json(fixtures / "alerts.example.json", {"alerts": db.get_alerts(conn)})
    with_link = max((p for p in feed["posts"] if p["link"]), key=lambda p: len(p["notes"]))
    write_json(fixtures / "notes.example.json", db.get_notes_for_url(conn, with_link["url"]))
    conn.close()
    write_noted_posts(ext_data / "noted-posts.js", feed)
    in_layer = write_layer(layer, feed, ROOT / "extension" / "bindings.js")
    for image in in_layer[3]:  # "/static/posts/p04.svg": the picture of a noted post, copied for the website
        (site / image[8:]).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(image_dir.parent / image[8:], site / image[8:])
    (ext_data / "sources").mkdir(exist_ok=True)
    for name, make in sources.FILES.items():
        (ext_data / "sources" / name).write_bytes(make())

    shown = sum(n["shown"] for p in feed["posts"] for n in p["notes"])
    print(f"seed {SEED}: {len(accounts)} accounts, {len(posts)} posts, {len(notes)} notes ({shown} shown), "
          f"{len(rows)} simulated ratings, {len(alerts)} alert(s) from the detector")
    print(f"  db        {db_path}")
    print(f"  fixtures  {fixtures}")
    print(f"  images    {image_dir} and {image_dir.parent / 'reels'}")
    print(f"  sim data  {sim_data}")
    print(f"  extension {ext_data}")
    print(f"  layer     {layer} ({in_layer[0]} stories, {in_layer[1]} post addresses, {in_layer[2]} notes for the /v1 server)")


if __name__ == "__main__":
    main()
