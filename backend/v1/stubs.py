"""Stand-ins for grouping.api.Grouper and privacy.api (Engine, decide, encode).

Same signatures as docs/CONTRACT.md, section 2. The server uses the real packages
as soon as they can be imported and falls back to these otherwise.
The stub engine gives NO privacy: it adds plain one-hot ballots, with no noise.
"""
import re

CELLS = ["A_yes", "A_no", "B_yes", "B_no", "N_yes", "N_no"]


def _words(text):
    text = re.sub(r"https?://\S+|@\w+", " ", (text or "").lower())
    return {w for w in re.findall(r"\w+", text) if len(w) > 2}


def _similarity(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


class StubGrouper:
    """Word-overlap matcher. Match above 0.5, borderline between 0.3 and 0.5."""
    MATCH, BORDER = 0.5, 0.3

    def __init__(self, stories, posts):
        self.texts = {}
        for s in stories:
            self.add_story(s["id"], f"{s.get('title', '')} {s.get('claim', '')}")
        for p in posts:
            if p.get("story_id"):
                self.add_post(p["story_id"], p["text"])

    def add_story(self, story_id, text):
        self.texts.setdefault(story_id, []).append(text)

    add_post = add_story

    def assign(self, text):
        words, best, best_id = _words(text), 0.0, None
        for story_id, texts in self.texts.items():
            for t in texts:
                score = _similarity(words, _words(t))
                if score > best:
                    best, best_id = score, story_id
        if best < self.BORDER:
            return {"story_id": None, "score": round(best, 3), "borderline": False}
        return {"story_id": best_id, "score": round(best, 3), "borderline": best < self.MATCH}

    def similar_posts(self, text, k=3):
        """The closest posts, as grouping.api.Grouper gives them. Word overlap proves little, so `match` is always None."""
        words = _words(text)
        hits = [{"story_id": sid, "text": t, "score": round(_similarity(words, _words(t)), 3), "match": None}
                for sid, texts in self.texts.items() for t in texts]
        return sorted((h for h in hits if h["score"] >= 0.15), key=lambda h: -h["score"])[:k]

    def signals(self, story_id):
        texts = [_words(t) for t in self.texts.get(story_id, [])[1:]]  # [0] is the story's own claim
        near = sum(1 for i, a in enumerate(texts) if any(_similarity(a, b) >= 0.8 for j, b in enumerate(texts) if i != j))
        return {"n_posts": len(texts), "n_near_copies": near, "copy_paste": near >= 3}


def encode(side, helpful):
    """What leaves a phone in the stub protocol: a one-hot vector over CELLS. Not private."""
    cell = f"{side if side in ('A', 'B') else 'N'}_{'yes' if helpful else 'no'}"
    return {"protocol": "stub-onehot", "v": [int(c == cell) for c in CELLS]}


class StubEngine:
    def __init__(self):
        self.sums, self.closed, self.lines = {}, {}, []

    def submit(self, note_id, contribution):
        v = contribution.get("v") if isinstance(contribution, dict) else None
        if not (isinstance(v, list) and len(v) == 6 and sorted(v) == [0, 0, 0, 0, 0, 1]):
            raise ValueError("stub engine expects a one-hot vector of length 6 in 'v'")
        if note_id in self.closed:
            raise ValueError("note is closed")
        s = self.sums.setdefault(note_id, [0] * 6)
        for i, x in enumerate(v):
            s[i] += x
        self.lines.append(f"STUB ENGINE (no privacy yet): note {note_id} received one ballot in the clear: {v}")

    def close(self, note_id):
        s = self.sums.get(note_id, [0] * 6)
        self.closed[note_id] = {"cells": dict(zip(CELLS, s)), "epsilon": None, "n": sum(s)}
        self.lines.append(f"note {note_id} closed: totals released once, {sum(s)} ballots")
        return self.closed[note_id]

    def tally(self, note_id):
        return self.closed.get(note_id)

    def log(self, n=50):
        return self.lines[-n:]


def decide(cells, panel_size):
    """Quorum 60% of the panel. With both sides present: each side >= 60% helpful -> agreed;
    sides 40 points apart -> no_agreement. With no side information (guests without a profile):
    overall >= 60% helpful -> agreed, <= 40% -> no_agreement."""
    n = sum(cells.values())
    if n < 0.6 * panel_size:
        return "open"
    a, b = cells["A_yes"] + cells["A_no"], cells["B_yes"] + cells["B_no"]
    if a and b:
        ra, rb = cells["A_yes"] / a, cells["B_yes"] / b
        if ra >= 0.6 and rb >= 0.6:
            return "agreed"
        return "no_agreement" if abs(ra - rb) >= 0.4 else "open"
    share = (cells["A_yes"] + cells["B_yes"] + cells["N_yes"]) / n
    return "agreed" if share >= 0.6 else "no_agreement" if share <= 0.4 else "open"
