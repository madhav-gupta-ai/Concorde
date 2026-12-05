"""How well the Grouper finds similar posts. Prints aggregate numbers only, never post texts.

    python -m grouping.eval                          # the posts the backend loads (database, or seed files)
    python -m grouping.eval --synthetic DOCS PAIRS   # D3lta's synthetic set, to check this reimplementation

Posts: each post in turn is the query, left out of its own results; a result is right when it is in the same
story. Synthetic set: DOCS and PAIRS are notebooks/synthetic_dataset_documents.csv and
notebooks/synthetic_dataset_pairs_unbalanced.csv from https://github.com/VIGINUM-FR/D3lta (MIT), not in this repo.
A predicted pair between two different seed groups (doc_id // 10) is a false match.
"""
import argparse
import json
import time
from collections import Counter

import numpy as np

from grouping.api import SHOW_FLOOR, Grouper
from grouping.d3lta import FLOOR, Embedder, PostIndex, match_type
from grouping.similar import load


def posts():
    stories, rows, _, source = load()
    t0 = time.time()
    g = Grouper(stories, rows)
    out = {"source": source, "posts": len(rows), "stories": len(stories), "build_seconds": round(time.time() - t0, 1)}
    c, assign_types = Counter(), Counter()
    for p in rows:
        role = "story_post" if p.get("story_id") else "other_post"
        c[role] += 1
        hits = g.index.search(p["text"], k=1, keep=lambda e: e["story_id"] is not None and e.get("id") != p["id"])
        if hits:
            entry, _, kind = hits[0]
            verdict = ("match" if kind else "borderline") + ("_right" if entry["story_id"] == p.get("story_id") else "_wrong")
            c[f"{role}: assign {verdict}"] += 1
            if kind:
                assign_types[kind] += 1
        else:
            c[f"{role}: assign none"] += 1
        top = g.similar_posts(p["text"], k=3, exclude=p["id"])
        same = [m["story_id"] is not None and m["story_id"] == p.get("story_id") for m in top]
        c[f"{role}: top3 shown"] += len(top)
        c[f"{role}: top3 with a D3lta match"] += any(m["match"] for m in top)
        c[f"{role}: top3 D3lta matches"] += sum(bool(m["match"]) for m in top)
        c[f"{role}: top3 D3lta matches in the same story"] += sum(s and bool(m["match"]) for s, m in zip(same, top))
        c[f"{role}: top3 close only"] += sum(not m["match"] for m in top)
        c[f"{role}: top3 close only in the same story"] += sum(s and not m["match"] for s, m in zip(same, top))
        if role == "story_post":
            c["story_post: top1 same story"] += bool(same and same[0])
            c["story_post: top3 has the same story"] += any(same)
    out["counts"] = dict(sorted(c.items()))
    out["assign_match_types"] = dict(assign_types)
    # cosine between posts of the same story and of different stories, to place SHOW_FLOOR
    ix = g.index
    rows_i = [i for i, e in enumerate(ix.items) if e["kind"] == "post"]
    sid = np.array([ix.items[i]["story_id"] or f"none{i}" for i in rows_i])
    cos = ix.vectors[rows_i] @ ix.vectors[rows_i].T
    iu = np.triu_indices(len(rows_i), 1)
    same = sid[iu[0]] == sid[iu[1]]
    q = [0.1, 0.5, 0.9, 0.99]
    out["cosine_same_story"] = dict(zip(map(str, q), np.quantile(cos[iu][same], q).round(3).tolist())) if same.any() else {}
    out["cosine_other_story"] = dict(zip(map(str, q), np.quantile(cos[iu][~same], q).round(3).tolist()))
    out["other_story_pairs_above_SHOW_FLOOR"] = round(float((cos[iu][~same] >= SHOW_FLOOR).mean()), 4)
    out["stories_with_copy_paste_signal"] = sum(g.signals(s["id"])["copy_paste"] for s in stories)
    lat = []
    for p in rows[:50]:  # a text not seen before: embed it and search
        t = time.perf_counter()
        g.similar_posts(p["text"] + " (bis)", k=3)
        lat.append(time.perf_counter() - t)
    out["ms_per_new_text_median"] = round(1000 * float(np.median(lat)), 1)
    print(json.dumps(out, indent=1, ensure_ascii=False))


def synthetic(docs_path, pairs_path):
    import pandas as pd
    docs = pd.read_csv(docs_path)
    ids = docs.doc_id.astype(str).tolist()
    pairs = pd.read_csv(pairs_path, dtype=str)
    if "true_label" in pairs:
        pairs = pairs[pairs.true_label != "nomatch"].rename(columns={"true_label": "label"})
    else:  # tab-separated source, target, label without a header
        pairs = pd.read_csv(pairs_path, sep="\t", names=["source", "target", "label"], dtype=str)
    gold = {frozenset(st): lab.replace("copypasta", "copy-pasta") for *st, lab in pairs[["source", "target", "label"]].itertuples(index=False)}
    t0 = time.time()
    ix = PostIndex(Embedder(cache=""))
    items = ix.add([{"id": i, "text": t} for i, t in zip(ids, docs.original)])
    secs = time.time() - t0
    out = {"documents": len(ids), "true_pairs": len(gold), "seconds_clean_detect_embed": round(secs, 1),
           "language_detected_right": round(float(np.mean([e["lang"] == lg for e, lg in zip(items, docs.language)])), 3)}
    cos = ix.vectors @ ix.vectors.T
    a, b = np.where(np.triu(cos >= FLOOR, 1))
    for name, langs in (("detected_language", [e["lang"] for e in items]), ("given_language", docs.language.tolist())):
        t0 = time.time()
        pred = {}
        for i, j in zip(a, b):
            kind = match_type({**items[i], "lang": langs[i]}, {**items[j], "lang": langs[j]}, float(cos[i, j]))
            if kind:
                pred[frozenset((ids[i], ids[j]))] = kind
        tp = sum(k in pred for k in gold)
        false = sum(len({int(x) // 10 for x in k}) > 1 for k in pred)
        res = {"predicted_pairs": len(pred), "precision": round(tp / max(1, tp + false), 4), "recall": round(tp / len(gold), 3),
               "false_matches": false, "typing_seconds": round(time.time() - t0, 1)}
        for lab in ("copy-pasta", "rewording", "translation"):
            keys = [k for k, v in gold.items() if v == lab]
            res[lab] = {"found": round(sum(k in pred for k in keys) / len(keys), 3),
                        "right_type": round(sum(pred.get(k) == lab for k in keys) / len(keys), 3)}
        out[name] = res
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--synthetic", nargs=2, metavar=("DOCS", "PAIRS"))
    args = ap.parse_args()
    synthetic(*args.synthetic) if args.synthetic else posts()
