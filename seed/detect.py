"""Coordination detector: a simple, explainable rule. Standard library only.

Rule: an alert is raised when at least MIN_ACCOUNTS different accounts post near-identical text
within WINDOW_MINUTES. Two texts are near-identical when the Jaccard similarity of their word sets
(lower-cased, punctuation dropped) is at least MIN_SIMILARITY, so small rewordings stay together.

Input: public post data only (text, timestamp, author id, link domain and link title).
Output: alerts that describe the pattern. Author ids are used for counting and never leave this
module: an alert holds no account id, no handle, no post id and no post URL.

Limits, on purpose:
- This is a rule, not a graph neural network.
- It sees only the posts that reached Concorde, so its counts are a lower bound on a campaign.
- Posting the same text at the same time is not proof of bad faith. The alert does not judge.
"""
import math
import re
from datetime import datetime, timedelta

MIN_ACCOUNTS = 5        # N: different accounts needed
WINDOW_MINUTES = 10     # T: all of them within this many minutes
MIN_SIMILARITY = 0.8    # Jaccard similarity of word sets, 0..1

TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def words(text):
    return frozenset(re.findall(r"[a-z0-9]+", text.lower()))


def similarity(a, b):
    """Jaccard similarity of two word sets."""
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def _groups(posts):
    """Groups of posts linked by near-identical text (connected components)."""
    parent = list(range(len(posts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(posts)):
        for j in range(i + 1, len(posts)):
            if similarity(posts[i]["words"], posts[j]["words"]) >= MIN_SIMILARITY:
                parent[find(i)] = find(j)
    groups = {}
    for i, p in enumerate(posts):
        groups.setdefault(find(i), []).append(p)
    return list(groups.values())


def _busiest_window(group):
    """The stretch of at most WINDOW_MINUTES with the most different accounts."""
    best = []
    for i, first in enumerate(group):
        window = [p for p in group[i:] if p["time"] - first["time"] <= timedelta(minutes=WINDOW_MINUTES)]
        if (len({p["author"] for p in window}), len(window)) > (len({p["author"] for p in best}), len(best)):
            best = window
    return best


def _narrative(window):
    """The title of the shared link if there is one, otherwise the words every post has in common."""
    titles = {p["link_title"] for p in window}
    if len(titles) == 1 and None not in titles:
        return titles.pop()
    common = frozenset.intersection(*(p["words"] for p in window))
    seen, out = set(), []
    for w in re.findall(r"[a-z0-9]+", window[0]["text"].lower()):
        if w in common and w not in seen:
            seen.add(w)
            out.append(w)
    return " ".join(out)


def detect(posts):
    """posts: dicts with "author", "text", "created_at" (UTC, like 2026-11-20T09:42:31Z) and optionally
    "link_domain" and "link_title". Returns a list of alerts, earliest first."""
    prepared = sorted(
        ({"author": p["author"], "text": p["text"], "words": words(p["text"]),
          "time": datetime.strptime(p["created_at"], TIME_FORMAT),
          "link_domain": p.get("link_domain"), "link_title": p.get("link_title")} for p in posts),
        key=lambda p: (p["time"], p["text"], p["author"]))

    found = []
    for group in _groups(prepared):
        window = _busiest_window(group)
        accounts = len({p["author"] for p in window})
        if accounts < MIN_ACCOUNTS:
            continue
        start, end = window[0]["time"], window[-1]["time"]
        domains = {p["link_domain"] for p in window}
        domain = domains.pop() if len(domains) == 1 and None not in domains else None
        minutes = max(1, math.ceil((end - start).total_seconds() / 60))
        summary = (f"{accounts} accounts posted near-identical text in {len(window)} posts within "
                   f"{minutes} minute{'s' if minutes > 1 else ''}"
                   + (f", all linking to {domain}" if domain else "")
                   + ". This is the sample that reached Concorde through its users, not the whole campaign: "
                     "the real size is unknown and may be larger. "
                     "Posting together is a pattern, not proof of bad faith.")
        found.append({
            "narrative": _narrative(window),
            "pattern": "synchronized_link_sharing" if domain else "burst",
            "window_start": start.strftime(TIME_FORMAT),
            "window_end": end.strftime(TIME_FORMAT),
            "account_count": accounts,
            "post_count": len(window),
            "shared_domain": domain,
            "summary": summary,
            "source": "detector",
        })

    found.sort(key=lambda a: (a["window_start"], a["window_end"], a["narrative"]))
    return [{"id": f"alert-{i + 1:02d}"} | a for i, a in enumerate(found)]
