"""Piece 2 for the feed: trains the bridging model on the seed's simulated ratings and writes the
public note parameters to sim/results/note_scores.json. The seed reads that file.

    python seed/seed.py          writes sim/data/ratings.csv
    python sim/score_notes.py    writes sim/results/note_scores.json
    python seed/seed.py          rebuilds the database and the fixtures with the model's scores

Noise-free training (same clipping and token walk as the private variants). Nothing here runs with
a privacy guarantee. Only i_n and f_n are written: no rater parameter leaves this script.
"""
import csv
import json
from pathlib import Path

import numpy as np

from concorde_sim import train

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    with open(HERE / "data" / "ratings.csv", encoding="utf-8") as f:
        rows = np.array([[int(r["user"]), int(r["note"]), int(r["rating"])] for r in csv.DictReader(f)])
    with open(HERE / "data" / "notes.csv", encoding="utf-8") as f:
        notes = list(csv.DictReader(f))
    U, Nn, R = rows[:, 0], rows[:, 1], rows[:, 2].astype(float)
    n, N = int(U.max()) + 1, len(notes)
    anchor = next(i for i, x in enumerate(notes) if x["kind"] == "camp_b")   # public reference note of known side
    _, i_n, f_n = train(U, Nn, R, n, N, mode="none", anchor=anchor)
    scores = {x["note_id"]: {"i_n": round(float(i_n[i]), 2), "f_n": round(float(f_n[i]), 2)}
              for i, x in enumerate(notes) if x["note_id"]}
    out = HERE / "results" / "note_scores.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"source": "model", "raters": n, "notes_trained": N, "scores": scores}, indent=1) + "\n",
                   encoding="utf-8", newline="\n")
    for x in notes:
        if not x["note_id"]:
            continue
        s = scores[x["note_id"]]
        ok = s["i_n"] >= 0.40 and abs(s["f_n"]) < 0.5
        print(f"{x['note_id']} {x['kind']:10s} i_n={s['i_n']:+.2f} f_n={s['f_n']:+.2f} {'shown' if ok else '-'}")
