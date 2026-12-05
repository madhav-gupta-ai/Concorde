"""Piece 4: what privacy costs. Numpy only. Writes sim/results/experiment.json and prints the tables.

    python sim/experiment.py

Every noisy run is compared with the noise-free run that has the same clipping and the same token walk,
so the metric (share of notes with the same shown / not-shown decision) measures the noise alone.

The three private variants are put on the same footing: each gets the sigma that gives the same epsilon
(replace-one-user, delta = 1e-6, all K rounds composed) against its own adversary, from accountant.py:
  central   the operator adds the noise; adversary = an outsider who sees the released sums
  network   every user adds noise; adversary = one participant, who sees the token when it visits
  local     every user adds noise; adversary sees every single message

Parts:
  users     agreement against the number of users, at fixed epsilon (the figure)
  density   agreement against ratings per note (sparser data), network variant
  seeds     noise-free runs from different seeds: how much the decisions move without any noise
  campaign  a coordinated group rates one helpful note down: is it still shown?

The laws of the accountant do not depend on sigma and are cached in sim/data/laws/ (first run: minutes).
"""
import json
from pathlib import Path

import numpy as np

import accountant as acc
from concorde_sim import TARGET, make_data, shown, train

HERE = Path(__file__).resolve().parent
K, C, DELTA = 150, 3.0, 1e-6
NOISE_SEEDS = (0, 1, 2)


def law(n, variant):
    """(values, probabilities) of R for one variant, with T = n steps per round."""
    if variant == "local":
        return acc.local_law(n, n, K)
    m = {"central": 0, "network": 1}[variant]
    f = HERE / "data" / "laws" / f"m{m}_n{n}_K{K}.npz"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(f, p=acc.total_law(acc.round_law(n, n, m), K))
    p = np.load(f)["p"]
    return np.arange(len(p)) * acc.H, p


def sigma_for(eps, values, probs):
    """Smallest per-contribution sigma with delta(eps) <= DELTA (bisection on a log scale)."""
    lo, hi = 1e-3, 1e6
    for _ in range(50):
        mid = (lo * hi) ** 0.5
        if acc.delta(eps, mid, C, values, probs) > DELTA:
            lo = mid
        else:
            hi = mid
    return hi


def run(data, n, N, variant, sigma, noise_seed):
    U, Nn, R, _ = data
    if variant == "central":                                # same total noise, added once by the operator
        _, i, f = train(U, Nn, R, n, N, "central", sigma * np.sqrt(n), C, K, noise_seed=noise_seed)
    else:
        _, i, f = train(U, Nn, R, n, N, "per_user", sigma, C, K, noise_seed=noise_seed)
    return i, f


def agreement(data, n, N, variant, sigma, base):
    a = [float(np.mean(shown(*run(data, n, N, variant, sigma, s)) == base)) for s in NOISE_SEEDS]
    return round(float(np.mean(a)), 4), round(float(np.min(a)), 4)


def baseline(data, n, N, seed=1):
    U, Nn, R, kind = data
    _, i, f = train(U, Nn, R, n, N, "none", C=C, K=K, seed=seed)
    return i, f, shown(i, f), kind == 0


def part_users(ns=(500, 1000, 2000, 4000, 8000), epss=(2.0, 8.0), N=60):
    rows = []
    for n in ns:
        data = make_data(n, N)
        _, _, base, truth = baseline(data, n, N)
        for variant in ("central", "network", "local"):
            v, p = law(n, variant)
            for eps in epss:
                sigma = sigma_for(eps, v, p)
                mean, worst = agreement(data, n, N, variant, sigma, base)
                rows.append(dict(n=n, variant=variant, eps=eps, sigma=round(sigma, 3), agreement=mean,
                                 worst=worst, base_vs_truth=round(float(np.mean(base == truth)), 4),
                                 chance=round(float(np.mean(~base)), 4)))   # agreement if nothing were shown
                print(f"users    n={n:5d} {variant:8s} eps={eps:4.1f} sigma={sigma:9.3f} agreement={mean:.3f} (min {worst:.3f})",
                      flush=True)
    return rows


def part_density(n=2000, Ns=(60, 120, 240, 480), eps=8.0, per=15):
    rows = []
    v, p = law(n, "network")
    sigma = sigma_for(eps, v, p)
    for N in Ns:
        data = make_data(n, N, per)
        _, _, base, truth = baseline(data, n, N)
        mean, worst = agreement(data, n, N, "network", sigma, base)
        rows.append(dict(n=n, N=N, ratings_per_note=n * per // N, eps=eps, sigma=round(sigma, 3), agreement=mean,
                         worst=worst, base_vs_truth=round(float(np.mean(base == truth)), 4)))
        print(f"density  N={N:4d} ratings/note={n * per // N:4d} base_vs_truth={rows[-1]['base_vs_truth']:.3f} "
              f"agreement={mean:.3f} (min {worst:.3f})", flush=True)
    return rows


def part_seeds(n=2000, N=60, seeds=(1, 2, 3, 4, 5)):
    data = make_data(n, N)
    runs = [baseline(data, n, N, s) for s in seeds]
    ref = runs[0][2]
    rows = [dict(seed=s, agreement_with_seed_1=round(float(np.mean(r[2] == ref)), 4),
                 vs_truth=round(float(np.mean(r[2] == r[3])), 4),
                 margin=round(float(np.min(np.abs(r[0] - 0.40))), 4)) for s, r in zip(seeds, runs)]
    for r in rows:
        print("seeds   ", r, flush=True)
    return rows


def part_campaign(n=2000, N=60, shares=(0.0, 0.02, 0.05, 0.10, 0.20), eps=8.0):
    rows = []
    v, p = law(n, "network")
    sigma = sigma_for(eps, v, p)
    for share in shares:
        data = make_data(n, N, campaign=int(share * n))
        i0, _, base, truth = baseline(data, n, N)
        noisy = [bool(shown(*run(data, n, N, "network", sigma, s))[TARGET]) for s in NOISE_SEEDS]
        rows.append(dict(share=share, target_score=round(float(i0[TARGET]), 3), target_shown=bool(base[TARGET]),
                         target_shown_noisy=noisy, others_vs_truth=round(float(np.mean(base[1:] == truth[1:])), 4)))
        print("campaign", rows[-1], flush=True)
    return rows


if __name__ == "__main__":
    out = dict(settings=dict(K=K, C=C, delta=DELTA, noise_seeds=NOISE_SEEDS, neighbouring="replace one user",
                             note="simulated users; epsilon is for the simulation's parameters, not for a deployment"),
               seeds=part_seeds(), campaign=part_campaign(), density=part_density(), users=part_users())
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "experiment.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote sim/results/experiment.json")
