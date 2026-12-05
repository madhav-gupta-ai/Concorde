"""Replay: send the dataset's posts to a running server as fresh reports, so the Watchlist moves on screen.

    python scripts/replay.py                       all stories, about 2 reports a second, to http://localhost:8100
    python scripts/replay.py --story s03 --n 40    make one story rise
    python scripts/replay.py --url https://...     another server

Each report is one POST /v1/resolve with a post's link, exactly what a phone sends on a share.
Every report uses a new token, as if a different person shared. This is a REPLAY of seeded posts, not live traffic:
say so when it is on screen.
"""
import argparse
import json
import random
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def call(base, path, body, token=None):
    headers = {"Content-Type": "application/json", "ngrok-skip-browser-warning": "1"}
    if token:
        headers["X-Concorde-Token"] = token
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=10) as res:
        return json.load(res)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default="http://localhost:8100")
    ap.add_argument("--story", help="only this story id")
    ap.add_argument("--n", type=int, default=60, help="number of reports to send")
    ap.add_argument("--rate", type=float, default=2.0, help="reports per second")
    args = ap.parse_args()
    path = ROOT / "data" / "posts.jsonl"
    path = path if path.exists() else ROOT / "backend" / "standin" / "posts.jsonl"
    posts = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    posts = [p for p in posts if p.get("story_id") and p.get("url") and (not args.story or p["story_id"] == args.story)]
    if not posts:
        raise SystemExit("no posts to replay")
    print(f"REPLAY of seeded posts from {path.relative_to(ROOT)} to {args.url}")
    for i in range(args.n):
        p = random.choice(posts)
        token = call(args.url, "/v1/join", {})["token"]
        out = call(args.url, "/v1/resolve", {"url": p["url"], "text": None, "platform": p.get("platform"), "report": True}, token)
        print(f"{i + 1:3d}/{args.n}  {p['story_id']}  reports={out['story']['reports']}  burst={out['story']['signals']['burst']}")
        time.sleep(1 / args.rate)


if __name__ == "__main__":
    main()
