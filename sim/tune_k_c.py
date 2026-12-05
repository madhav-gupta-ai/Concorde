"""How many rounds (K) and how much clipping (C)? Measured on the real Polis matrices. Numpy only.

    python sim/tune_k_c.py          writes sim/results/tuning.json

K = 150 and C = 3 were picked by hand. Fewer rounds need less noise for the same epsilon, and a smaller C
needs less noise too, but both can change what the model decides even without noise. So for every (K, C):

  drift          statements whose noise-free decision differs from the reference (K = 150, C = 3, no noise)
  kept           statements shown by the reference that the noisy run (network DP) still shows
  wrongly_shown  statements the noisy run shows and the reference does not

The reference is the same for every row of one dataset, so rows can be compared with each other.
Also printed: the contribution norms before clipping, which say how hard a given C bites.
"""
import json
from pathlib import Path

import numpy as np

import accountant as acc
from concorde_sim import shown, train
from experiment import DELTA, NOISE_SEEDS
from polis import CONVERSATIONS, load
from polis_experiment import resample

HERE = Path(__file__).resolve().parent
EPS = 8.0
KS = (25, 50, 100, 150)
CS = (1.0, 2.0, 3.0, 6.0)
REF_K, REF_C = 150, 3.0
BIG = 8000                          # resampled size (real participants drawn with replacement)


def round_law(n, m=1):
    """One round's law of R for a coalition of m (the slow part of the accountant), cached."""
    f = HERE / "data" / "laws" / f"round_m{m}_n{n}.npz"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(f, p=acc.round_law(n, n, m))
    return np.load(f)["p"]


def sigma_for(eps, C, values, probs):
    lo, hi = 1e-3, 1e6
    for _ in range(50):
        mid = (lo * hi) ** 0.5
        if acc.delta(eps, mid, C, values, probs) > DELTA:
            lo = mid
        else:
            hi = mid
    return hi


def rows_for(name, data, n, N, per, resampled):
    U, Nn, R = data
    norms = []
    _, i, f = train(U, Nn, R, n, N, "none", C=REF_C, K=REF_K, anchor=None, per=per, norms=norms)
    ref = shown(i, f)
    pct = np.percentile(norms[-1], [10, 50, 90, 99]).round(2).tolist()
    print(f"{name} {'resampled' if resampled else 'real'} n={n}: reference shows {int(ref.sum())}/{N}; "
          f"contribution norm before clipping, percentiles 10/50/90/99: {pct}", flush=True)
    one_round = round_law(n)
    out = []
    for K in KS:
        tot = acc.total_law(one_round, K)
        values = np.arange(len(tot)) * acc.H
        for C in CS:
            sigma = sigma_for(EPS, C, values, tot)
            _, i, f = train(U, Nn, R, n, N, "none", C=C, K=K, anchor=None, per=per)
            drift = int(np.sum(shown(i, f) != ref))
            kept, wrong = [], []
            for s in NOISE_SEEDS:
                _, i, f = train(U, Nn, R, n, N, "per_user", sigma, C, K, noise_seed=s, anchor=None, per=per)
                kept.append(int(np.sum(shown(i, f) & ref)))
                wrong.append(int(np.sum(shown(i, f) & ~ref)))
            out.append(dict(dataset=name, resampled=resampled, n=n, statements=N, eps=EPS, K=K, C=C,
                            sigma=round(sigma, 3), noise_to_clip=round(sigma / C, 3),
                            reference_shown=int(ref.sum()), drift=drift, kept=kept, wrongly_shown=wrong,
                            norm_percentiles_10_50_90_99=pct))
            print(f"  K={K:3d} C={C:3.0f} sigma/C={sigma / C:6.2f} drift={drift:3d} kept={kept} wrongly shown={wrong}",
                  flush=True)
    return out


if __name__ == "__main__":
    rows = []
    for name in CONVERSATIONS:
        U, Nn, R, n, N = load(name)
        per = int(round(len(R) / n))
        rows += rows_for(name, (U, Nn, R), n, N, per, resampled=False)
        rows += rows_for(name, resample(U, Nn, R, n, BIG), BIG, N, per, resampled=True)
    out = dict(settings=dict(eps=EPS, delta=DELTA, variant="network", noise_seeds=NOISE_SEEDS,
                             reference=dict(K=REF_K, C=REF_C, noise="none"),
                             source="Polis openData, CC BY 4.0, https://github.com/compdemocracy/openData",
                             note="votes on opinion statements, an analogue of note ratings; resampled rows draw "
                                  "real participants with replacement and are not a bigger real dataset"),
               rows=rows)
    (HERE / "results" / "tuning.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote sim/results/tuning.json")
