"""Real vote matrices from Polis openData (CC BY 4.0), as input for the bridging model. Numpy only.

    python sim/polis.py            download the matrices into sim/data/polis/ (needs the network, once)

Source: https://github.com/compdemocracy/openData  (The Computational Democracy Project)

What the data is: people voting agree / disagree / pass on short opinion statements in a public
consultation. It is NOT helpfulness ratings of notes. We use it because it has the same shape as our
problem (person x item, binary, two or more opinion groups, people choose what they vote on) and real
sparsity. "Shown" here means "a statement both sides agree with", the analogue of a bridging note.

Mapping: agree -> 1, disagree -> 0, pass and unseen -> no rating.
The raw files are not committed (sim/data/ is ignored); participant ids are the dataset's own numbers.
"""
import csv
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE / "data" / "polis"
URL = "https://raw.githubusercontent.com/compdemocracy/openData/master/{name}/participants-votes.csv"
CONVERSATIONS = ("vtaiwan.uberx", "american-assembly.bowling-green")
META_COLUMNS = 6            # participant, group-id, n-comments, n-votes, n-agree, n-disagree
MIN_VOTES_PER_STATEMENT = 20


def download(name):
    f = DATA / name / "participants-votes.csv"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(URL.format(name=name)) as r:
            f.write_bytes(r.read())
    return f


def load(name):
    """Returns U, Nn, R (one entry per agree/disagree vote), n users, N statements.

    Statements with fewer than MIN_VOTES_PER_STATEMENT votes and users left without a vote are dropped."""
    with open(download(name), encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))[1:]
    code = {"1": 1.0, "-1": 0.0}
    M = np.array([[code.get(x, np.nan) for x in r[META_COLUMNS:]] for r in rows])
    M = M[:, np.sum(~np.isnan(M), axis=0) >= MIN_VOTES_PER_STATEMENT]
    M = M[np.sum(~np.isnan(M), axis=1) >= 1]
    U, Nn = np.nonzero(~np.isnan(M))
    return U, Nn, M[U, Nn], M.shape[0], M.shape[1]


if __name__ == "__main__":
    for name in CONVERSATIONS:
        U, Nn, R, n, N = load(name)
        print(f"{name}: {n} users, {N} statements, {len(R)} votes, agree share {R.mean():.2f}, "
              f"median votes per statement {int(np.median(np.bincount(Nn, minlength=N)))}, "
              f"median votes per user {int(np.median(np.bincount(U, minlength=n)))}")
