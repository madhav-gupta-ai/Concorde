"""Grouper (docs/CONTRACT.md, section 2) with D3lta's method and MiniLM embeddings (grouping/d3lta.py).

Every post and every story claim is one entry. A new text goes with the story of the closest entry that D3lta
counts as a copy, a rewording or a translation of it. similar_posts returns the closest posts themselves, so their
community notes can be shown together (grouping/similar.py adds the notes from the database).
"""
from grouping.d3lta import FLOOR, Embedder, PostIndex, cosines, match_type

# The model loads with this module, so that the backend, which imports it inside a try, falls back to its stub
# grouper when the model cannot be loaded (not downloaded and no network), rather than failing at startup.
Embedder.shared()

COPIES_FOR_SIGNAL = 3  # posts of one story with a copy among them before "copy_paste" is set (as in the stub)
SHOW_FLOOR = 0.50      # similar_posts returns nothing below this cosine (see grouping/README.md)


class Grouper:
    def __init__(self, stories, posts, embedder=None):
        """stories: dicts with id, claim (or title). posts: dicts with story_id (may be None) and text, and
        optionally id, platform, url, ts, which similar_posts returns."""
        self.index = PostIndex(embedder or Embedder.shared())
        self._signals = {}
        self.index.add([{"kind": "story", "id": s["id"], "story_id": s["id"], "text": s.get("claim") or s.get("title", "")}
                        for s in stories])
        self.index.add([{"kind": "post", "id": p.get("id"), "story_id": p.get("story_id"), "text": p["text"],
                         **{f: p.get(f) for f in ("platform", "url", "ts")}} for p in posts])
        self.index.embed.save()

    def assign(self, text):
        """{"story_id", "score", "borderline", "match"}. A D3lta match: borderline False. Only close (cosine
        between FLOOR and SEMANTIC, not a copy): the closest story, borderline True. Nothing above FLOOR: None.
        "match" (copy-pasta, rewording, translation or None) is extra to the contract and may be ignored."""
        hits = self.index.search(text, k=1, keep=lambda e: e["story_id"] is not None)
        if not hits:
            return {"story_id": None, "score": 0.0, "borderline": False, "match": None}
        entry, score, kind = hits[0]
        return {"story_id": entry["story_id"], "score": score, "borderline": kind is None, "match": kind}

    def similar_posts(self, text, k=3, matches_only=False, floor=SHOW_FLOOR, exclude=None):
        """The k posts closest to text, closest first: [{"post_id", "story_id", "platform", "url", "text",
        "score", "match"}]. "match" is D3lta's verdict: copy-pasta, rewording, translation, or None for a post that
        is only close (its notes may not apply: ask the user). matches_only drops those.
        exclude: a post id to leave out (the post itself, when text comes from the database)."""
        keep = lambda e: e["kind"] == "post" and (exclude is None or e["id"] != exclude)  # noqa: E731
        hits = self.index.search(text, k, floor, matches_only, keep)
        return [{"post_id": e["id"], "story_id": e["story_id"], "platform": e.get("platform"), "url": e.get("url"),
                 "text": e["text"], "score": score, "match": kind} for e, score, kind in hits]

    def add_story(self, story_id, text):
        self.index.add([{"kind": "story", "id": story_id, "story_id": story_id, "text": text}])

    def add_post(self, story_id, text, **fields):
        self.index.add([{"kind": "post", "id": fields.get("id"), "story_id": story_id, "text": text,
                         **{f: fields.get(f) for f in ("platform", "url", "ts")}}])
        self._signals.pop(story_id, None)

    def signals(self, story_id):
        """n_posts: posts in the story. n_near_copies: those with a copy-pasta of themselves among the others."""
        if story_id not in self._signals:
            rows = [i for i, e in enumerate(self.index.items) if e["kind"] == "post" and e["story_id"] == story_id]
            cos = cosines(self.index.vectors[rows], self.index.vectors[rows].T.copy())
            items = [self.index.items[i] for i in rows]
            near = sum(1 for a in range(len(rows)) if any(
                b != a and cos[a, b] >= FLOOR and match_type(items[a], items[b], float(cos[a, b])) == "copy-pasta"
                for b in range(len(rows))))
            self._signals[story_id] = {"n_posts": len(rows), "n_near_copies": near, "copy_paste": near >= COPIES_FOR_SIGNAL}
        return self._signals[story_id]
