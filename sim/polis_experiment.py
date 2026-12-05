"""The privacy experiment on real vote matrices (Polis openData). Numpy only. Writes sim/results/polis.json.

    python sim/polis_experiment.py

Same model, same token walk, same accountant and same metric as experiment.py; only the ratings differ.
See polis.py for what the data is: agree / disagree votes on opinion statements, not ratings of notes.

Two kinds of rows, do not mix them up:
  resampled = False   the real matrix, every real participant exactly once
  resampled = True    participants drawn with replacement from the real matrix, to reach 2000 / 4000 /
                      8000 users. Same statements, same real voting rows, but this is NOT a bigger real
                      dataset: it shows what more users of the same kind would give.

Each noisy run is compared with the noise-free run on the same data (same clipping, same walk).
"""
import json
from pathlib import Path

import numpy as np

from concorde_sim import shown, train
from experiment import C, DELTA, K, NOISE_SEEDS, law, sigma_for
from polis import CONVERSATIONS, load

HERE = Path(__file__).resolve().parent
EPSS = (2.0, 8.0)
SIZES = (2000, 4000, 8000)          # the laws for these are already cached by experiment.py
RESAMPLE_SEED = 0


def resample(U, Nn, R, n, size, seed=RESAMPLE_SEED):
    """`size` participants drawn with replacement; each copy is a separate user."""
    pick = np.random.default_rng(seed).integers(0, n, size=size)
    order = np.argsort(U, kind="stable")
    start = np.searchsorted(U[order], np.arange(n + 1))
    idx = np.concatenate([order[start[u]:start[u + 1]] for u in pick])
    newU = np.repeat(np.arange(size), (start[pick + 1] - start[pick]))
    return newU, Nn[idx], R[idx]


def fit(data, n, N, per, variant, sigma=0.0, noise_seed=0):
    U, Nn, R = data
    if variant == "none":
        _, i, f = train(U, Nn, R, n, N, "none", C=C, K=K, anchor=None, per=per)
    elif variant == "central":                              # same total noise, added once by the operator
        _, i, f = train(U, Nn, R, n, N, "central", sigma * np.sqrt(n), C, K, noise_seed=noise_seed,
                        anchor=None, per=per)
    else:
        _, i, f = train(U, Nn, R, n, N, "per_user", sigma, C, K, noise_seed=noise_seed, anchor=None, per=per)
    return shown(i, f)


def rows_for(name, data, n, N, per, resampled):
    base = fit(data, n, N, per, "none")
    votes = np.bincount(data[1], minlength=N)
    out = []
    for variant in ("central", "network", "local"):
        v, p = law(n, variant)
        for eps in EPSS:
            sigma = sigma_for(eps, v, p)
            noisy = [fit(data, n, N, per, variant, sigma, s) for s in NOISE_SEEDS]
            a = [float(np.mean(x == base)) for x in noisy]
            # agreement alone misleads when few statements are shown, so also count the two kinds of error:
            kept = [int(np.sum(x & base)) for x in noisy]           # shown without noise and still shown
            wrong = [int(np.sum(x & ~base)) for x in noisy]         # shown only because of the noise
            out.append(dict(dataset=name, resampled=resampled, n=n, statements=N,
                            votes_per_statement=int(np.median(votes)), variant=variant, eps=eps,
                            sigma=round(sigma, 3), agreement=round(float(np.mean(a)), 4),
                            worst=round(float(np.min(a)), 4), shown=int(base.sum()),
                            chance=round(float(np.mean(~base)), 4),  # agreement if nothing were shown
                            kept=kept, wrongly_shown=wrong))
            print(f"{name:32s} {'resampled' if resampled else 'real     '} n={n:5d} {variant:8s} eps={eps:3.0f} "
                  f"agreement={out[-1]['agreement']:.3f} (chance {out[-1]['chance']:.3f}) "
                  f"shown without noise {out[-1]['shown']}/{N}, kept {kept}, wrongly shown {wrong}", flush=True)
    return out


if __name__ == "__main__":
    rows = []
    for name in CONVERSATIONS:
        U, Nn, R, n, N = load(name)
        per = int(round(len(R) / n))                        # public constant, kept for the resampled runs too
        rows += rows_for(name, (U, Nn, R), n, N, per, resampled=False)
        for size in SIZES:
            rows += rows_for(name, resample(U, Nn, R, n, size), size, N, per, resampled=True)
    out = dict(settings=dict(K=K, C=C, delta=DELTA, noise_seeds=NOISE_SEEDS, neighbouring="replace one user",
                             source="Polis openData, CC BY 4.0, https://github.com/compdemocracy/openData",
                             note="agree/disagree votes on opinion statements, used as an analogue of note ratings; "
                                  "resampled rows draw real participants with replacement and are not a bigger real dataset"),
               rows=rows)
    (HERE / "results" / "polis.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote sim/results/polis.json")
