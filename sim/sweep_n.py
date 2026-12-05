"""How the privacy guarantee changes with the number of users. Numpy; matplotlib for the figures only.

    python sim/sweep_n.py          writes sim/out/sweep/ (results.json, CSV files, PNG figures, README.md)
    python sim/sweep_n.py readme   rewrites only README.md and the figures from the existing results.json

Model, as in concorde_sim.py: n users, K rounds, T = n steps per round, the holder of each step uniform over
the users, fresh N(0, sigma^2 I) noise at every step, the sum released after each round. Two rules:

  "every visit"        a user adds its clipped vector at EVERY visit (the vector is fixed before the round)
  "first visit only"   per-round cap: the vector enters at the first visit of the round, later visits add
                       noise only (train(..., cap=True))

Accounting ("Theorem A" of the team, the same statement as "Theorem 3b" in accountant.py; implemented, not
re-derived here). Adversary = m users (m = 0: an outsider who sees only the released sums). A block is a maximal
run of steps not held by the adversary; a = contributions of the target user u in it, l = its length.

    R(W) = sum over rounds and blocks of a^2 / l        mu(W) = (2C / sigma) * sqrt(R(W))
    delta(eps) = E_W[ Delta(eps; mu(W)) ]               eps is reported at delta = 1e-6

Baselines, same formula: local DP  R = number of contributions of u;  trusted server  R = K * (T/n)^2 / T.

Every record says how its eps was obtained (field `status`):
  certified   from the exact law of R (accountant.capped_law), rounded UP, dropped probability added to delta.
              An upper bound on the eps of Theorem A, in floating point (no interval arithmetic). It certifies
              the number given the theorem, not the theorem. Available for "first visit only".
  exact       closed form (trusted server).
  estimate    Monte Carlo average over WALKS walks. At delta = 1e-6 rare walks carry the result and are not
              sampled, so for small coalitions the estimate is too LOW, more so as n grows.

Other things to know before quoting a number:
- Walks are not simulated step by step. Given the visits of u, every other step is the adversary's with a fixed
  probability independently, so the blocks around u's visits have (truncated) geometric lengths. Same law.
- The trusted-server formula assumes every user contributes exactly T/n times a round. Its accuracy run (E2)
  uses the simulation's "central" mode, where the walk is random.
- E4 is one block only (Lemma B), E5 is an illustration. Neither is an end-to-end guarantee.
- Accuracy (E2, rounds) is measured on generated ratings (make_data), not on real ones.
"""
import csv
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

import accountant as acc
from concorde_sim import make_data, shown, train
from experiment import C, DELTA, K, NOISE_SEEDS

HERE = Path(__file__).resolve().parent
OUT = HERE / "out" / "sweep"
SEED = 20261203
WALKS = 20000
T_PER_N = 1                                   # concorde_sim.py: T = n
NS = (50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000)
SIGMAS = (1.0, 2.0, 4.0, 8.0)                 # the repo has no single default sigma; these are its demo values
FRACTIONS = (0.001, 0.01, 0.05, 0.10)
E2_EPS = 1.0
N_NOTES = 60                                  # make_data default used by experiment.py
BLOCKS = (1, 10, 100, 1000)
E4_EPS = (1.0, 8.0)
P_ON = (0.05, 0.2, 0.5)
ROUND_NS = (2000, 10000)
Z = 1.96
EVERY, FIRST = "every visit", "first visit only"
E1_NAMES = ("local DP", "outsider", "one participant", "coalition of 10", "coalition of 5%", "trusted server")
E2_NAMES = ("local DP", "one participant", "trusted server")
E3_NAMES = tuple(f"coalition of {fr:.1%}" for fr in FRACTIONS)


# ---------------------------------------------------------------- sampling R(W)

def _positions(T, A, amax, rng):
    """Sorted distinct positions of u's visits, one row per round; columns >= A hold padding (>= T)."""
    cols = np.arange(amax)
    valid = cols[None, :] < A[:, None]

    def draw(v):
        p = np.where(v, np.floor(rng.random(v.shape) * T), T + cols)
        p.sort(axis=1)
        return p

    pos = draw(valid)
    bad = np.flatnonzero((np.diff(pos, axis=1) == 0).any(axis=1))
    while len(bad):                           # rejection: independent draws, kept only if all distinct
        sub = draw(valid[bad])
        pos[bad] = sub
        bad = bad[(np.diff(sub, axis=1) == 0).any(axis=1)]
    return pos


def round_R(n, T, m, B, rng):
    """R of one round under "every visit", for B independent rounds."""
    A = rng.binomial(T, 1.0 / n, size=B)      # visits of u
    if m == 0:
        return A.astype(float) ** 2 / T
    amax = int(A.max())
    R = np.zeros(B)
    if amax == 0:
        return R
    ls = math.log1p(-m / (n - 1.0))           # log P(a step that is not u's is not the adversary's)

    def geom():                               # non-adversary steps before the first adversary step
        return np.floor(np.log(1.0 - rng.random(B)) / ls)

    pos = _positions(T, A, amax, rng)
    last = pos[:, 0].copy()
    start = last - np.minimum(geom(), last)   # first step of the current block
    a = (A > 0).astype(float)                 # visits of u in the current block
    for j in range(1, amax):
        act = A > j
        g = np.where(act, pos[:, j] - last - 1, 0.0)        # steps between two visits of u
        dirty = act & (rng.random(B) >= np.exp(g * ls))     # the adversary holds at least one of them
        r = np.clip(np.floor(np.log1p(rng.random(B) * np.expm1(g * ls)) / ls), 0, np.maximum(g - 1, 0))
        R += np.where(dirty, a * a / (last + r - start + 1), 0.0)
        left = np.minimum(geom(), g - r - 1)
        start = np.where(dirty, pos[:, j] - left, start)
        a = np.where(dirty, 1.0, a + (act & ~dirty))
        last = np.where(act, pos[:, j], last)
    right = np.minimum(geom(), T - 1 - last)
    R += np.where(A > 0, a * a / np.maximum(last + right - start + 1, 1.0), 0.0)   # rows without a visit: 0
    return R


def round_R_first(n, T, m, B, rng):
    """R of one round under "first visit only": 1 / (length of the block that holds u's first visit)."""
    lrho = math.log1p(-1.0 / n)
    pv = -math.expm1(T * lrho)
    visited = rng.random(B) < pv
    if m == 0:
        return visited / float(T)
    t = np.minimum(np.floor(np.log1p(-rng.random(B) * pv) / lrho), T - 1)     # first visit, given there is one
    left = np.minimum(np.floor(np.log(1.0 - rng.random(B)) / math.log1p(-m / (n - 1.0))), t)
    right = np.minimum(np.floor(np.log(1.0 - rng.random(B)) / math.log1p(-m / float(n))), T - 1 - t)
    return np.where(visited, 1.0 / (1.0 + left + right), 0.0)


def expected_round_R(n, T, m, cap=False):
    if cap:                                   # from the exact block law
        return float((acc.capped_block_law(n, T, m)[1:] / np.arange(1, T + 1)).sum())
    if m == 0:
        return (T / n) * (1 - 1 / n) / T + T / n ** 2
    q, p = m / n, 1.0 / (n - m)
    eb = (1 - q) + (T - 1) * q * (1 - q)
    return p * (1 - p) * eb + p * p * T * (1 - q)


_cache, _laws, sanity = {}, {}, []


def walks_R(n, m, rounds=K, cap=False, chunk=400_000):
    """R(W) for WALKS walks against a coalition of m users. Also records the sanity check of E[R per round]."""
    key = (n, m, rounds, cap)
    if key not in _cache:
        T = T_PER_N * n
        rng = np.random.default_rng([SEED, 1, n, m] if (rounds, cap) == (K, False) else [SEED, 11, n, m, rounds, int(cap)])
        B = WALKS * rounds
        one = round_R_first if cap else round_R
        per_round = np.concatenate([one(n, T, m, min(chunk, B - s), rng) for s in range(0, B, chunk)])
        mean, se, want = per_round.mean(), per_round.std(ddof=1) / math.sqrt(B), expected_round_R(n, T, m, cap)
        sanity.append(dict(rule=FIRST if cap else EVERY, n=n, m=m, T=T, K=rounds, mean_R_per_round=mean,
                           standard_error=se, formula=want, z=(mean - want) / se if se > 0 else 0.0))
        print(f"  sanity {'first' if cap else 'every'} n={n:6d} m={m:5d} K={rounds}: E[R per round] sampled {mean:.6g} "
              f"+- {se:.2g}, formula {want:.6g}, z = {sanity[-1]['z']:+.2f}", flush=True)
        _cache[key] = per_round.reshape(WALKS, rounds).sum(axis=1)
    return _cache[key]


def local_R(n, rounds=K):
    seed = [SEED, 2, n] if rounds == K else [SEED, 12, n, rounds]
    return np.random.default_rng(seed).binomial(rounds * T_PER_N * n, 1.0 / n, size=WALKS).astype(float)


def server_R(n, rounds=K):
    T = T_PER_N * n
    return np.array([rounds * (T / n) ** 2 / T])


def law_first(n, m, rounds=K):
    """Rounded-up law of R under "first visit only": (values, probabilities, info)."""
    key = (n, m, rounds)
    if key not in _laws:
        T = T_PER_N * n
        if m == "local":
            _laws[key] = acc.capped_local_law(n, T, rounds) + (dict(step=0.0, bins=0, lost=0.0, inflation=0.0),)
        elif m == "server":                   # every user contributes exactly once a round
            _laws[key] = (np.array([rounds / float(T)]), np.array([1.0]), dict(step=0.0, bins=0, lost=0.0, inflation=0.0))
        else:
            _laws[key] = acc.capped_law(n, T, rounds, m)
    return _laws[key]


# ---------------------------------------------------------------- eps

def delta_hat(eps, mu, z=0.0):
    d = acc.gaussian_delta(eps, mu)
    se = d.std(ddof=1) / math.sqrt(len(d)) if len(d) > 1 else 0.0
    return float(d.mean()) + z * se, se


def eps_for(mu, z=0.0):
    """Smallest eps with delta_hat(eps) + z * standard error <= DELTA."""
    top = float(mu.max())
    lo, hi = 0.0, top * top / 2 + 10 * top + 1
    if delta_hat(lo, mu, z)[0] <= DELTA:
        return 0.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if delta_hat(mid, mu, z)[0] > DELTA else (lo, mid)
    return hi


def record(experiment, adversary, n, m, sigma, R, rounds=K, **extra):
    """A record under "every visit", from sampled walks (or the closed form of the trusted server)."""
    mu = 2 * C / sigma * np.sqrt(R)
    eps = eps_for(mu)
    return dict(experiment=experiment, rule=EVERY, status="estimate" if len(R) > 1 else "exact", adversary=adversary,
                n=n, sigma=sigma, m=m, K=rounds, T=T_PER_N * n,
                eps=eps, delta_standard_error=delta_hat(eps, mu)[1], eps_low=eps_for(mu, -Z), eps_high=eps_for(mu, Z),
                mu_median=float(np.median(mu)), mu_p999=float(np.quantile(mu, 0.999)),
                walks=len(R) if len(R) > 1 else 0, **extra)


def record_first(experiment, adversary, n, m, sigma, rounds=K, **extra):
    """A record under "first visit only", from the rounded-up law. m: a coalition size, "local" or "server"."""
    v, p, info = law_first(n, m, rounds)
    cum = np.cumsum(p) / p.sum()
    mu = 2 * C / sigma * np.sqrt(v)
    out = dict(experiment=experiment, rule=FIRST, status="exact" if m == "server" else "certified", adversary=adversary,
               n=n, sigma=sigma, m=m if isinstance(m, int) else None, K=rounds, T=T_PER_N * n,
               eps=acc.epsilon(DELTA, sigma, C, v, p), mu_median=float(mu[np.searchsorted(cum, 0.5)]),
               mu_p999=float(mu[min(np.searchsorted(cum, 0.999), len(mu) - 1)]),
               mass_added_to_delta=info["lost"], rounding_raises_mean_R_by_at_most=info["inflation"], **extra)
    if isinstance(m, int):                    # the same quantity from sampled walks, as a check
        out["eps_monte_carlo"] = eps_for(2 * C / sigma * np.sqrt(walks_R(n, m, rounds, cap=True)))
    return out


def coalition(n, fraction):
    return min(max(1, int(round(fraction * n))), n - 2)


def sigma_needed(R, eps=E2_EPS):
    lo, hi = 1e-4, 1e7
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if delta_hat(eps, 2 * C / mid * np.sqrt(R))[0] > DELTA else (lo, mid)
    return hi


def sigma_needed_first(n, m, rounds=K, eps=E2_EPS):
    v, p, _ = law_first(n, m, rounds)
    lo, hi = 1e-4, 1e7
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if acc.delta(eps, mid, C, v, p) > DELTA else (lo, mid)
    return hi


# ---------------------------------------------------------------- experiments

def e1_rows(n, rounds=K, cap=False):
    m5 = coalition(n, 0.05)
    ms = (None, 0, 1, 10, m5, None)
    rows = []
    for name, m in zip(E1_NAMES, ms):
        for s in SIGMAS:
            if cap:
                key = m if m is not None else ("local" if name == "local DP" else "server")
                rows.append(record_first("E1", name, n, key, s, rounds))
            else:
                R = local_R(n, rounds) if name == "local DP" else server_R(n, rounds) if m is None else walks_R(n, m, rounds)
                rows.append(record("E1", name, n, m, s, R, rounds))
    print(f"E1 {'first' if cap else 'every'} K={rounds} n={n:6d} sigma=4: "
          + ", ".join(f"{r['adversary']} {r['eps']:.3g}" for r in rows if r["sigma"] == 4.0), flush=True)
    return rows


def e3_rows(n, cap=False):
    rows = []
    for fr, name in zip(FRACTIONS, E3_NAMES):
        m = coalition(n, fr)
        for s in SIGMAS:
            extra = dict(fraction=fr, fraction_actual=m / n)
            rows.append(record_first("E3", name, n, m, s, **extra) if cap else record("E3", name, n, m, s, walks_R(n, m), **extra))
    print(f"E3 {'first' if cap else 'every'} n={n:6d} sigma=4: "
          + ", ".join(f"{r['adversary']} (m={r['m']}) {r['eps']:.3g}" for r in rows if r["sigma"] == 4.0), flush=True)
    return rows


def e2_rows(n, rounds=K, cap=False):
    t0 = time.time()
    rows = []
    T, D = T_PER_N * n, 2 * N_NOTES + 1
    U, Nn, R, _ = make_data(n, N_NOTES)
    sums = []
    _, i, f = train(U, Nn, R, n, N_NOTES, "none", C=C, K=rounds, sums=sums, cap=cap)
    base = shown(i, f)
    for name, m in zip(E2_NAMES, (None, 1, None)):
        if cap:
            key = m if m is not None else ("local" if name == "local DP" else "server")
            sigma = sigma_needed_first(n, key, rounds)
        else:
            Rw = local_R(n, rounds) if name == "local DP" else server_R(n, rounds) if m is None else walks_R(n, m, rounds)
            sigma = sigma_needed(Rw)
        agree, kept, wrong = [], [], []
        for s in NOISE_SEEDS:
            if name == "trusted server":                 # same total noise, added once
                _, i, f = train(U, Nn, R, n, N_NOTES, "central", sigma * math.sqrt(T), C, rounds, noise_seed=s, cap=cap)
            else:
                _, i, f = train(U, Nn, R, n, N_NOTES, "per_user", sigma, C, rounds, noise_seed=s, cap=cap)
            sh = shown(i, f)
            agree.append(float(np.mean(sh == base)))
            kept.append(int(np.sum(sh & base)))
            wrong.append(int(np.sum(sh & ~base)))
        extra = dict(target_eps=E2_EPS, agreement=float(np.mean(agree)), agreement_min=float(np.min(agree)),
                     chance=float(np.mean(~base)), shown_without_noise=int(base.sum()), kept=kept, wrongly_shown=wrong,
                     relative_rmse_of_sum=float(np.median(sigma * math.sqrt(T * D) / np.array(sums))))
        rows.append(record_first("E2", name, n, key, sigma, rounds, **extra) if cap
                    else record("E2", name, n, m, sigma, Rw, rounds, **extra))
        r = rows[-1]
        print(f"E2 {'first' if cap else 'every'} K={rounds} n={n:6d} {name:16s} sigma={sigma:9.3f} agreement={r['agreement']:.3f} "
              f"(chance {r['chance']:.3f}) kept {kept} of {r['shown_without_noise']}, wrongly shown {wrong}, "
              f"relative RMSE of the sum {r['relative_rmse_of_sum']:.3g}", flush=True)
    print(f"   ({time.time() - t0:.0f} s)", flush=True)
    return rows


def e4():
    rows = []
    for n in NS:
        for l in BLOCKS:
            if l > T_PER_N * n:               # a block cannot be longer than the round
                continue
            eta = -math.expm1(l * math.log1p(-1.0 / n))
            for eps in E4_EPS:
                rows.append(dict(experiment="E4", label="per block", n=n, block_length=l, eps_in=eps, eta=eta,
                                 eps_block=math.log1p(eta * math.expm1(eps))))
    return rows


def e5(trials=20000):
    rows = []
    for n in NS:
        for p_on in P_ON:
            rng = np.random.default_rng([SEED, 5, n, int(p_on * 100)])
            others = np.full(trials, n - 1)   # candidates besides the true holder
            visits = np.zeros(trials, dtype=int)
            while (others > 0).any():
                live = others > 0
                visits += live
                others = rng.binomial(others, p_on)          # the ones who were online at this visit too
            closed = math.ceil(math.log(-math.expm1(math.log(0.5) / (n - 1))) / math.log(p_on))
            rows.append(dict(experiment="E5", label="illustrative, not a guarantee", n=n, p_on=p_on,
                             median_visits=float(np.median(visits)), p90_visits=float(np.quantile(visits, 0.9)),
                             median_closed_form=closed, trials=trials))
    return rows


def cross_check():
    """"every visit": Monte Carlo eps against accountant.py's law without sampling, where that law is cached."""
    rows = []
    for n in NS:
        for m in (0, 1):
            f = HERE / "data" / "laws" / f"m{m}_n{n}_K{K}.npz"
            if not f.exists():
                continue
            p = np.load(f)["p"]
            v = np.arange(len(p)) * acc.H
            R = walks_R(n, m)
            for s in SIGMAS:
                mu = 2 * C / s * np.sqrt(R)
                rows.append(dict(n=n, m=m, sigma=s, eps_monte_carlo=eps_for(mu), eps_low=eps_for(mu, -Z),
                                 eps_high=eps_for(mu, Z), eps_accountant=acc.epsilon(DELTA, s, C, v, p)))
    return rows


def rounds_needed():
    """Noise-free runs: from which K on is the model as accurate (against the generator's truth) as at K = 150?"""
    rows = []
    for n in ROUND_NS:
        U, Nn, R, kind = make_data(n, N_NOTES)
        truth = kind == 0
        for cap in (False, True):
            trace = []
            train(U, Nn, R, n, N_NOTES, "none", C=C, K=K, cap=cap, trace=trace)
            sh = np.array([shown(i, f) for i, f in trace])
            accuracy = (sh == truth).mean(axis=1)
            below = np.flatnonzero(accuracy < accuracy[-1] - 1e-12)
            differ = np.flatnonzero(~(sh == sh[-1]).all(axis=1))
            rows.append(dict(n=n, rule=FIRST if cap else EVERY, accuracy_at_K_150=float(accuracy[-1]),
                             K_first_reached=int(np.argmax(accuracy >= accuracy[-1] - 1e-12)) + 1,
                             K_stable=int(below[-1]) + 2 if len(below) else 1,
                             K_same_decisions=int(differ[-1]) + 2 if len(differ) else 1,
                             accuracy_by_round=[round(float(a), 4) for a in accuracy]))
            r = rows[-1]
            print(f"rounds n={n} {r['rule']}: accuracy at K=150 {r['accuracy_at_K_150']:.3f}, first reached at K="
                  f"{r['K_first_reached']}, stays from K={r['K_stable']}, same decisions from K={r['K_same_decisions']}", flush=True)
    return rows


# ---------------------------------------------------------------- output

def sel(rows, **kw):
    return [r for r in rows if all(r.get(k) == v for k, v in kw.items())]


def write_csv(name, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, keys, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def g(x):
    return "n/a" if x is None else f"{x:.3g}"


def table(rows, sigma, names):
    out = ["| n | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for n in NS:
        cells = []
        for a in names:
            r = sel(rows, n=n, adversary=a, sigma=sigma)[0]
            cells.append(f"{g(r['eps'])} ({g(r['eps_low'])} to {g(r['eps_high'])})")
        out.append(f"| {n} | " + " | ".join(cells) + " |")
    return out


def pair_table(rows, experiment, sigma, names):
    """eps under both rules, K = 150: "every visit -> first visit only"."""
    out = ["| n | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for n in NS:
        cells = []
        for a in names:
            e = sel(rows, experiment=experiment, K=K, n=n, adversary=a, sigma=sigma, rule=EVERY)[0]
            f = sel(rows, experiment=experiment, K=K, n=n, adversary=a, sigma=sigma, rule=FIRST)[0]
            cells.append(f"{g(e['eps'])} → {g(f['eps'])}")
        out.append(f"| {n} | " + " | ".join(cells) + " |")
    return out


def readme(D, notes):
    rec, checks, rounds = D["records"], D["accountant_cross_check"], D["rounds"]
    old = [r for r in rec if r.get("rule", EVERY) == EVERY and r.get("K", K) == K]
    R1, R2, R3 = sel(old, experiment="E1"), sel(old, experiment="E2"), sel(old, experiment="E3")
    R4, R5 = sel(rec, experiment="E4"), sel(rec, experiment="E5")
    L = ["# Sweep over the number of users", "",
         "Written by `python sim/sweep_n.py`. Do not edit by hand; the notes at the end come from the `NOTES` list "
         "in the script.", "",
         "## Parameters", "",
         f"- K = {K} rounds, C = {C} (clipping norm), T = {T_PER_N} x n steps per round, delta = {DELTA:g}: the values "
         "of `sim/experiment.py` and `sim/concorde_sim.py`.",
         f"- sigma: the repository has no single default. {SIGMAS} are used throughout (the values of the demo loop "
         "in `concorde_sim.py`).",
         f"- n: {NS}.",
         f"- Monte Carlo: {WALKS} walks per setting, seed {SEED}. Neighbouring datasets replace one user's data.",
         "- Two rules. **Every visit**: a user adds its vector at every visit (what the simulation did so far). "
         "**First visit only**: per-round cap, the vector enters at the first visit of a round and later visits add "
         "noise only (`train(..., cap=True)`). In both, the vector is fixed before the round and does not depend on "
         "the token inside the round.", "",
         "## Certified or estimate", "",
         "Every record has a `status`:", "",
         "- **certified**: computed from the exact law of R (`accountant.capped_law`), every rounding upwards, every "
         "dropped probability added to delta. An upper bound on the eps of Theorem A, in floating point (no interval "
         "arithmetic). It certifies the number given the theorem; the theorem itself is the team's own statement and "
         "is not checked here. All \"first visit only\" numbers are certified, for every coalition size, up to "
         "n = 100000.",
         "- **exact**: closed form (trusted server).",
         "- **estimate**: Monte Carlo over walks. All \"every visit\" numbers except the trusted server. At delta = "
         "1e-6 a few rare walks carry the average and are not sampled, so for small coalitions the estimate is too "
         "low. `eps_low` and `eps_high` move the average by 1.96 standard errors, estimated from the same walks.",
         "- For \"every visit\" and one participant, `sim/accountant.py` has a law without sampling up to n = 8000 "
         "(accurate, interpolated, not rounded up). Beyond that there is NO certified number under \"every visit\".",
         "- \"Provably private\" refers to E1 to E3 only, and there to the summation under Theorem A "
         "(honest-but-curious participants). E4 is per block. E5 is illustrative, not a guarantee.", "",
         "## Curves", "",
         "- **local DP**: every noisy contribution is seen on its own; R = number of contributions of the target.",
         "- **outsider**: sees only the K released sums (m = 0).",
         "- **one participant**: one curious user, who sees the token each time it visits them (m = 1).",
         "- **coalition of 10**: ten users pooling what they see; a shrinking share of the network as n grows.",
         "- **coalition of x%**: m = max(1, round(x% of n)) users; for small n the real share is larger (column "
         "`fraction_actual`).",
         "- **trusted server**: an operator sums the exact contributions and adds the same total noise once; assumes "
         "every user contributes exactly T/n times a round.", "",
         "## Sanity checks", "",
         "E[R per round], sampled against the formula (z = difference in standard errors). For \"first visit only\" "
         "the formula is the mean of the exact block law.", "",
         "| rule | n | m | K | sampled | standard error | formula | z |", "|---|---|---|---|---|---|---|---|"]
    san = D["sanity_checks"]
    L += [f"| {s.get('rule', EVERY)} | {s['n']} | {s['m']} | {s.get('K', K)} | {s['mean_R_per_round']:.6g} | "
          f"{s['standard_error']:.2g} | {s['formula']:.6g} | {s['z']:+.2f} |"
          for s in sorted(san, key=lambda s: (s.get("rule", EVERY), s.get("K", K), s["m"] > 0, s["n"], s["m"]))]
    zs = np.array([s["z"] for s in san])
    L += ["", f"{len(zs)} checks; largest |z| = {np.abs(zs).max():.2f}; {int((np.abs(zs) > 3).sum())} beyond 3 standard "
          f"errors (about {0.0027 * len(zs):.1f} expected by chance).", "",
          "The exact block law of \"first visit only\" was also compared with a brute-force enumeration for five small "
          "settings (largest difference 2e-16); that check is not part of this script.", "",
          "\"Every visit\": Monte Carlo eps against the law computed without sampling by `sim/accountant.py` (only "
          "where that law was already cached):", "",
          "| n | m | sigma | eps, Monte Carlo (low to high) | eps, accountant |", "|---|---|---|---|---|"]
    L += [f"| {c['n']} | {c['m']} | {c['sigma']:g} | {g(c['eps_monte_carlo'])} ({g(c['eps_low'])} to {g(c['eps_high'])}) | "
          f"{g(c['eps_accountant'])} |" for c in checks]
    for s in SIGMAS:
        L += ["", f"## E1: eps against n, every visit, sigma = {s:g} (estimates)", ""] + table(R1, s, list(E1_NAMES))
    L += ["", f"## E2: sigma needed for eps = {E2_EPS:g}, and what it costs (every visit)", "",
          "Agreement = share of notes with the same shown / not shown decision as the noise-free run (mean of "
          f"{len(NOISE_SEEDS)} noise seeds); chance = the agreement if nothing were shown. Relative RMSE of the sum = "
          "noise norm over the norm of the exact round sum, median over rounds.", "",
          "| n | setting | sigma | agreement | chance | kept of shown | wrongly shown | relative RMSE of the sum |",
          "|---|---|---|---|---|---|---|---|"]
    L += [f"| {r['n']} | {r['adversary']} | {g(r['sigma'])} | {r['agreement']:.3f} | {r['chance']:.3f} | "
          f"{r['kept']} of {r['shown_without_noise']} | {r['wrongly_shown']} | {g(r['relative_rmse_of_sum'])} |" for r in R2]
    for s in SIGMAS:
        L += ["", f"## E3: collusion, every visit, sigma = {s:g} (estimates)", ""] + table(R3, s, list(E3_NAMES))
    L += ["", "Coalition sizes: " + "; ".join(f"n = {n}: m = " + ", ".join(str(coalition(n, fr)) for fr in FRACTIONS)
                                               for n in NS) + "."]

    # ---- per-round cap
    L += ["", "## Per-round cap: every visit → first visit only", "",
          f"eps at delta = {DELTA:g}, K = {K}. Left of the arrow: every visit (estimate, see above; trusted server "
          "exact). Right: first visit only (certified; trusted server exact). The trusted server is the same under both "
          "rules because T = n."]
    for s in SIGMAS:
        L += ["", f"### E1, sigma = {s:g}", ""] + pair_table(rec, "E1", s, list(E1_NAMES))
    for s in SIGMAS:
        L += ["", f"### E3, sigma = {s:g}", ""] + pair_table(rec, "E3", s, list(E3_NAMES))
    L += ["", f"### E2: eps = {E2_EPS:g}, every visit → first visit only", "",
          "Each rule is compared with its own noise-free run. The sigma of \"every visit\" for one participant is an "
          "estimate and too small at large n; the sigma of \"first visit only\" is certified.", "",
          "| n | setting | sigma | agreement | chance | kept of shown | wrongly shown |", "|---|---|---|---|---|---|---|"]
    for n in NS:
        for a in E2_NAMES:
            e = sel(rec, experiment="E2", K=K, n=n, adversary=a, rule=EVERY)[0]
            f = sel(rec, experiment="E2", K=K, n=n, adversary=a, rule=FIRST)[0]
            L.append(f"| {n} | {a} | {g(e['sigma'])} → {g(f['sigma'])} | {e['agreement']:.3f} → {f['agreement']:.3f} | "
                     f"{e['chance']:.3f} → {f['chance']:.3f} | {e['kept']} of {e['shown_without_noise']} → {f['kept']} of "
                     f"{f['shown_without_noise']} | {e['wrongly_shown']} → {f['wrongly_shown']} |")
    L += ["", "### One curious participant: certified numbers", "",
          "First visit only, K = 150. `certified` is the number to quote; `Monte Carlo` is the same quantity from "
          f"{WALKS} sampled walks and shows how much sampling misses.", "",
          "| n | " + " | ".join(f"sigma = {s:g}: certified (Monte Carlo)" for s in SIGMAS) + " |",
          "|---|" + "---|" * len(SIGMAS)]
    for n in NS:
        cells = []
        for s in SIGMAS:
            r = sel(rec, experiment="E1", K=K, n=n, adversary="one participant", sigma=s, rule=FIRST)[0]
            cells.append(f"{g(r['eps'])} ({g(r['eps_monte_carlo'])})")
        L.append(f"| {n} | " + " | ".join(cells) + " |")
    worst = max((r for r in rec if r.get("status") == "certified"), key=lambda r: r["rounding_raises_mean_R_by_at_most"])
    lost = max(r["mass_added_to_delta"] for r in rec if r.get("status") == "certified")
    L += ["", f"Over all certified records, the rounding raises the mean of R by at most "
          f"{worst['rounding_raises_mean_R_by_at_most']:.2%} and the probability added to delta is at most {lost:.1e}."]

    # ---- rounds
    L += ["", "## Rounds", "",
          f"Noise-free runs on generated ratings, {N_NOTES} notes. Accuracy = share of notes whose shown / not shown "
          f"decision matches the generator's truth. `K stable` is the smallest K from which the accuracy never falls "
          f"below its value at K = {K}; it is the K used in the reruns below. It was chosen by looking at the truth, "
          "which only a simulation has.", "",
          "| n | rule | accuracy at K = 150 | first reached at K | K stable | same decisions as K = 150 from |",
          "|---|---|---|---|---|---|"]
    L += [f"| {r['n']} | {r['rule']} | {r['accuracy_at_K_150']:.3f} | {r['K_first_reached']} | {r['K_stable']} | "
          f"{r['K_same_decisions']} |" for r in rounds]
    L += ["", "eps at K = 150 → at K stable (every visit: estimates; first visit only: certified):", "",
          "| n | rule | K | adversary | " + " | ".join(f"sigma = {s:g}" for s in SIGMAS) + " |",
          "|---|---|---|---|" + "---|" * len(SIGMAS)]
    for r in rounds:
        for a in E1_NAMES:
            cells = []
            for s in SIGMAS:
                x = sel(rec, experiment="E1", K=K, n=r["n"], adversary=a, sigma=s, rule=r["rule"])[0]
                y = sel(rec, experiment="E1", K=r["K_stable"], n=r["n"], adversary=a, sigma=s, rule=r["rule"])[0]
                cells.append(f"{g(x['eps'])} → {g(y['eps'])}")
            L.append(f"| {r['n']} | {r['rule']} | {r['K_stable']} | {a} | " + " | ".join(cells) + " |")
    L += ["", f"E2 (eps = {E2_EPS:g}) at K = 150 → at K stable; each run is compared with the noise-free run of the same K "
          "and rule:", "",
          "| n | rule | K | setting | sigma | agreement | chance | kept of shown | wrongly shown |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in rounds:
        for a in E2_NAMES:
            x = sel(rec, experiment="E2", K=K, n=r["n"], adversary=a, rule=r["rule"])[0]
            y = sel(rec, experiment="E2", K=r["K_stable"], n=r["n"], adversary=a, rule=r["rule"])[0]
            L.append(f"| {r['n']} | {r['rule']} | {r['K_stable']} | {a} | {g(x['sigma'])} → {g(y['sigma'])} | "
                     f"{x['agreement']:.3f} → {y['agreement']:.3f} | {x['chance']:.3f} → {y['chance']:.3f} | "
                     f"{x['kept']} of {x['shown_without_noise']} → {y['kept']} of {y['shown_without_noise']} | "
                     f"{x['wrongly_shown']} → {y['wrongly_shown']} |")

    E6 = sel(rec, experiment="E6_hidden_route")
    if E6:
        L += ["", "## E6: route known against route hidden (FFT composition, `sim/fft_walk.py`)", "",
              f"Written by `python sim/e6_hidden_route.py`. C = {C:g}, K = {K}, T = n, delta = {DELTA:g}, every visit. Cells: "
              "lower to upper endpoint of the enclosure (floating point).", "",
              "- **route known**: the adversary knows which blocks hold the target's visits (Theorem A). Same quantity as "
              "E1/E3 \"every visit\", but computed without sampling, so these replace the Monte Carlo estimates where "
              "both exist.",
              "- **route hidden**: each block amplified by subsampling (Lemma B), then the blocks composed. **The "
              "composition is the team's claim; it is not proved or checked here, and this column is not a guarantee.** "
              "E4 below is the per-block statement only.",
              "- **first visit only**: route known under the per-round cap, certified. No hidden-route number exists "
              "under the cap: Lemma B as given does not cover it.",
              "- **trusted server**: closed form.", "",
              "| n | coalition | m | sigma | route known | route hidden | route known, first visit only | trusted server |",
              "|---|---|---|---|---|---|---|---|"]
        for r in E6:
            if r["run"] == "yes":
                known = f"{r['eps_route_known_low']:.4g} to {r['eps_route_known_high']:.4g}"
                hidden = ("n/a" if r["eps_route_hidden_high"] is None else
                          f"{g(r['eps_route_hidden_low'])} to {r['eps_route_hidden_high']:.4g}")
            else:
                known = hidden = r["run"]
            L.append(f"| {r['n']} | {r['adversary']} | {r['m']} | {r['sigma']:g} | {known} | {hidden} | "
                     f"{r['eps_route_known_first_visit_only']:.4g} | {r['eps_trusted_server']:.4g} |")
        chk = [r for r in E6 if r["run"] == "yes" and r["eps_route_known_accountant"] is not None]
        L += ["", "Route known against `sim/accountant.py` (the law without sampling, where it is cached):", "",
              "| n | m | sigma | fft_walk, lower to upper | accountant.py | inside |", "|---|---|---|---|---|---|"]
        seen = set()
        for r in chk:
            if (r["n"], r["m"], r["sigma"]) in seen:
                continue
            seen.add((r["n"], r["m"], r["sigma"]))
            inside = r["eps_route_known_low"] - 1e-3 <= r["eps_route_known_accountant"] <= r["eps_route_known_high"] + 1e-3
            L.append(f"| {r['n']} | {r['m']} | {r['sigma']:g} | {r['eps_route_known_low']:.5g} to {r['eps_route_known_high']:.5g} | "
                     f"{r['eps_route_known_accountant']:.5g} | {'yes' if inside else 'NO'} |")
        L += ["", "\"Inside\" allows 0.001 for the accountant's interpolation grid. With fft_walk's own parameters (T = 2000, "
              "K = 50, C = 1; n = 500, 1000, 2000; m = 1) the two agreed to four digits in all 12 cases, while the Monte "
              "Carlo estimate was up to 30% lower at n = 2000; that comparison is not part of this script."]
    L += ["", "## E4: hidden-route gain, per block (Lemma B; not an end-to-end result)", "",
          "eta = 1 - (1 - 1/n)^l, eps' = ln(1 + eta (exp(eps) - 1)). p = 1/n is our reading of the lemma. Blocks longer "
          "than the round (l > T) are left out.", "",
          "| n | " + " | ".join(f"l = {l}, eps = {e:g}" for e in E4_EPS for l in BLOCKS) + " |",
          "|---|" + "---|" * (len(E4_EPS) * len(BLOCKS))]
    for n in NS:
        cells = []
        for e in E4_EPS:
            for l in BLOCKS:
                r = sel(R4, n=n, block_length=l, eps_in=e)
                cells.append(g(r[0]["eps_block"]) if r else "n/a")
        L.append(f"| {n} | " + " | ".join(cells) + " |")
    L += ["", "## E5: timing attack on mailboxes (illustrative, not a guarantee)", "",
          "Each other user is online at a step with probability p_on, independently; the holder is online. An observer "
          "who sees who is online keeps the users online at every visit to one mailbox. Median number of visits until "
          "only the true holder is left (20000 trials):", "",
          "| n | " + " | ".join(f"p_on = {p:g}" for p in P_ON) + " |", "|---|" + "---|" * len(P_ON)]
    for n in NS:
        L.append(f"| {n} | " + " | ".join(g(sel(R5, n=n, p_on=p)[0]["median_visits"]) for p in P_ON) + " |")
    L += ["", "## What did not behave as expected, and other notes", ""] + [f"- {x}" for x in notes]
    L += ["", "## Figures", "",
          "Drawn with matplotlib in the colours of `brand/concorde-tokens.json` (dark theme; the red line is our "
          "setting, one curious participant; E3 to E5 have no red line). Both axes are logarithmic except where the "
          "axis label says otherwise. The CSV files hold the same data. `e1`, `e2`, `e3` show \"every visit\"; "
          "`cap_first_visit_only.png` compares the two rules.", ""]
    L += [f"- `{f}`" for f in FIGURES + (("e6_hidden_route.png",) if E6 else ())]
    (OUT / "README.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")


FIGURES = ("e1_eps_vs_n.png", "e2_fixed_eps.png", "e3_collusion.png", "e4_per_block.png", "e5_timing_illustrative.png",
           "cap_first_visit_only.png")


def plots(D):
    """PNG figures. matplotlib is used here only; everything else in this file is numpy."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rec = D["records"]
    old = [r for r in rec if r.get("rule", EVERY) == EVERY and r.get("K", K) == K]
    R1, R2, R3 = sel(old, experiment="E1"), sel(old, experiment="E2"), sel(old, experiment="E3")
    R4, R5 = sel(rec, experiment="E4"), sel(rec, experiment="E5")
    tok = {t["name"]: t["value"] for t in
           json.loads((HERE.parent / "brand" / "concorde-tokens.json").read_text(encoding="utf-8"))["color"]["tokens"]}
    col = {k: (v["dark"] if isinstance(v, dict) else v) for k, v in tok.items()}
    red, ink, muted = col["con-red"], col["ink"], col["muted"]
    plt.rcParams.update({"figure.facecolor": col["ground"], "axes.facecolor": col["surface"], "savefig.facecolor": col["ground"],
                         "axes.edgecolor": col["border"], "axes.labelcolor": ink, "text.color": ink,
                         "xtick.color": muted, "ytick.color": muted, "grid.color": col["border"], "font.size": 9,
                         "axes.titlesize": 10, "legend.frameon": False, "axes.grid": True, "grid.linewidth": 0.5})
    # one accent only: our setting is red, the others differ by grey level, dash and marker
    style = {"local DP": (muted, ":", "x"), "outsider": (ink, "--", "o"), "one participant": (red, "-", "o"),
             "coalition of 10": (ink, "-.", "s"), "coalition of 5%": (muted, "-", "^"), "trusted server": (ink, ":", "d"),
             "coalition of 0.1%": (ink, "--", "o"), "coalition of 1.0%": (ink, "-", "s"),
             "coalition of 5.0%": (muted, "-", "^"), "coalition of 10.0%": (muted, ":", "x")}

    def line(ax, xs, ys, name, label=None):
        c, ls, mk = style[name]
        ax.plot(xs, ys, color=c, linestyle=ls, marker=mk, markersize=3.5, linewidth=2.2 if c == red else 1.3,
                label=label or name)

    def save(fig, name, note):
        fig.text(0.01, 0.01, note, color=muted, fontsize=7, ha="left", va="bottom")
        fig.savefig(OUT / name, dpi=160)
        plt.close(fig)

    def grid4(rows, names, title, name, note):
        fig, axes = plt.subplots(2, 2, figsize=(10, 7.4), sharex=True)
        for ax, s in zip(axes.ravel(), SIGMAS):
            for a in names:
                rs = sel(rows, adversary=a, sigma=s)
                line(ax, [r["n"] for r in rs], [r["eps"] for r in rs], a)
            ax.set_xscale("log"), ax.set_yscale("log")
            ax.set_title(f"sigma = {s:g}")
        for ax in axes[1]:
            ax.set_xlabel("users (n)")
        for ax in axes[:, 0]:
            ax.set_ylabel(f"eps at delta = {DELTA:g}")
        axes[0, 0].legend(fontsize=7, ncol=2)
        fig.suptitle(title)
        fig.tight_layout(rect=(0, 0.04, 1, 1))
        save(fig, name, note)

    mc = (f"Every visit. Estimate of the bound of Theorem A from {WALKS} sampled walks, K = {K}, C = {C:g}, T = n. For small "
          "coalitions the estimate is too low at large n (see README).")
    grid4(R1, list(E1_NAMES), "E1: privacy loss against the number of users, at fixed noise", FIGURES[0], mc)
    grid4(R3, list(E3_NAMES), "E3: coalitions of a fixed share of the users", FIGURES[2],
          mc + chr(10) + "Coalitions are whole users: at small n the real share is larger.")

    fig, axes = plt.subplots(1, 3, figsize=(13, 4.4))
    for a in E2_NAMES:
        rs = sel(R2, adversary=a)
        ns = [r["n"] for r in rs]
        line(axes[0], ns, [r["sigma"] for r in rs], a)
        line(axes[1], ns, [r["agreement"] for r in rs], a)
        line(axes[2], ns, [r["relative_rmse_of_sum"] for r in rs], a)
    rs = sel(R2, adversary="one participant")
    axes[1].plot([r["n"] for r in rs], [r["chance"] for r in rs], color=muted, linewidth=0.8, label="if nothing were shown")
    for ax, t, log in zip(axes, (f"sigma needed for eps = {E2_EPS:g}", "agreement with the noise-free decisions (linear axis)",
                                 "relative RMSE of the round sum"), (True, False, True)):
        ax.set_xscale("log"), ax.set_title(t), ax.set_xlabel("users (n)")
        if log:
            ax.set_yscale("log")
    axes[1].legend(fontsize=7)
    fig.suptitle(f"E2: what eps = {E2_EPS:g} at delta = {DELTA:g} costs (every visit)")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, FIGURES[1], "Generated ratings (make_data), 60 notes, 3 noise seeds. The sigma for one participant is a Monte Carlo "
                          "estimate and is too small at large n, so its accuracy there is optimistic (see README).")

    fig, axes = plt.subplots(1, len(E4_EPS), figsize=(10, 4.4))
    for ax, e in zip(axes, E4_EPS):
        for l, (c, ls) in zip(BLOCKS, ((ink, "-"), (ink, "--"), (muted, "-."), (muted, ":"))):
            rs = sel(R4, block_length=l, eps_in=e)
            ax.plot([r["n"] for r in rs], [r["eps_block"] for r in rs], color=c, linestyle=ls, marker="o", markersize=3.5,
                    linewidth=1.5, label=f"block length {l}")
        ax.set_xscale("log"), ax.set_yscale("log"), ax.set_xlabel("users (n)"), ax.set_ylabel("eps' of the block")
        ax.set_title(f"eps = {e:g} before")
    axes[0].legend(fontsize=7)
    fig.suptitle("E4: hidden-route gain, PER BLOCK (Lemma B)")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, FIGURES[3], "Per block only, not an end-to-end result. eta = 1 - (1 - 1/n)^l, eps' = ln(1 + eta (exp(eps) - 1)). "
                          "Blocks longer than the round are left out.")

    fig, ax = plt.subplots(figsize=(7, 4.4))
    for p_on, (c, ls) in zip(P_ON, ((ink, "-"), (ink, "--"), (muted, ":"))):
        rs = sel(R5, p_on=p_on)
        ax.plot([r["n"] for r in rs], [r["median_visits"] for r in rs], color=c, linestyle=ls, marker="o", markersize=3.5,
                linewidth=1.5, label=f"online with probability {p_on:g}")
    ax.set_xscale("log"), ax.set_xlabel("users (n)"), ax.set_ylabel("median visits until one candidate is left (linear axis)")
    ax.set_ylim(bottom=0)
    ax.legend(fontsize=7)
    fig.suptitle("E5: timing attack on one mailbox. ILLUSTRATIVE, NOT A GUARANTEE")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, FIGURES[4], "An observer who sees who is online intersects the online sets over the visits to one mailbox. 20000 trials.")

    # the two rules side by side: solid = first visit only (certified), dashed = every visit (estimate)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.4))
    for a, c in (("one participant", red), ("coalition of 10", ink), ("coalition of 5%", muted)):
        for rule, ls in ((FIRST, "-"), (EVERY, "--")):
            rs = sel(rec, experiment="E1", K=K, adversary=a, sigma=4.0, rule=rule)
            axes[0].plot([r["n"] for r in rs], [r["eps"] for r in rs], color=c, linestyle=ls, marker="o", markersize=3,
                         linewidth=2.2 if c == red else 1.3, label=f"{a}, {rule}")
    for rule, ls in ((FIRST, "-"), (EVERY, "--")):
        rs = sel(rec, experiment="E2", K=K, adversary="one participant", rule=rule)
        ns = [r["n"] for r in rs]
        axes[1].plot(ns, [r["sigma"] for r in rs], color=red, linestyle=ls, marker="o", markersize=3, linewidth=2.2,
                     label=f"one participant, {rule}")
        axes[2].plot(ns, [r["agreement"] for r in rs], color=red, linestyle=ls, marker="o", markersize=3, linewidth=2.2,
                     label=f"one participant, {rule}")
        axes[2].plot(ns, [r["chance"] for r in rs], color=muted, linestyle=ls, linewidth=0.8, label=f"if nothing were shown, {rule}")
    for ax, t, log in zip(axes, ("eps at sigma = 4", f"sigma needed for eps = {E2_EPS:g}",
                                 f"agreement at eps = {E2_EPS:g} (linear axis)"), (True, True, False)):
        ax.set_xscale("log"), ax.set_title(t), ax.set_xlabel("users (n)"), ax.legend(fontsize=6.5)
        if log:
            ax.set_yscale("log")
    fig.suptitle(f"Per-round cap: first visit only (solid, certified) against every visit (dashed, estimate), K = {K}")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, FIGURES[5], "Solid: upper bound from the exact law of R. Dashed: Monte Carlo estimate, too low for small coalitions "
                          "at large n. Accuracy on generated ratings; each rule against its own noise-free run.")


NOTES = []


def main():
    if sys.argv[1:] == ["readme"]:            # rebuild README.md and the figures from results.json, running nothing
        D = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
        readme(D, NOTES)
        plots(D)
        sys.exit(print("rewrote README.md and the figures in", OUT))
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"K={K} C={C} delta={DELTA:g} T/n={T_PER_N} sigmas={SIGMAS} walks={WALKS} seed={SEED}", flush=True)
    # "every visit", K = 150: the first version of this sweep, unchanged
    R1 = [r for n in NS for r in e1_rows(n)]
    R3 = [r for n in NS for r in e3_rows(n)]
    checks = cross_check()
    R4, R5 = e4(), e5()
    R2 = [r for n in NS for r in e2_rows(n)]
    # per-round cap, K = 150
    C1 = [r for n in NS for r in e1_rows(n, cap=True)]
    C3 = [r for n in NS for r in e3_rows(n, cap=True)]
    C2 = [r for n in NS for r in e2_rows(n, cap=True)]
    # fewer rounds
    rounds = rounds_needed()
    RK = []
    for r in rounds:
        if r["K_stable"] != K:
            RK += e1_rows(r["n"], r["K_stable"], r["rule"] == FIRST) + e2_rows(r["n"], r["K_stable"], r["rule"] == FIRST)
    params = dict(K=K, C=C, delta=DELTA, T_per_n=T_PER_N, sigmas=SIGMAS, n_grid=NS, walks=WALKS, seed=SEED,
                  noise_seeds=NOISE_SEEDS, notes_in_accuracy_runs=N_NOTES, e2_target_eps=E2_EPS, fractions=FRACTIONS,
                  neighbouring="replace one user",
                  rules={EVERY: "the vector is added at every visit; fixed within a round",
                         FIRST: "per-round cap: the vector is added at the first visit of a round, later visits add noise only"},
                  status=dict(certified="upper bound from the exact law of R, rounded up, dropped mass added to delta; "
                                        "floating point; given Theorem A",
                              exact="closed form", estimate="Monte Carlo over walks; too low for small coalitions at large n"),
                  labels=dict(E1_E2_E3="bound of Theorem A", E4="per block, not end-to-end",
                              E5="illustrative, not a guarantee"))
    e6 = []                                   # written by e6_hidden_route.py: kept as they are
    if (OUT / "results.json").exists():
        before = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
        e6 = [r for r in before["records"] if str(r.get("experiment")).startswith("E6")]
        if "E6" in before["parameters"]:
            params["E6"] = before["parameters"]["E6"]
    D = dict(parameters=params, sanity_checks=sanity, accountant_cross_check=checks, rounds=rounds,
             records=R1 + R2 + R3 + R4 + R5 + C1 + C2 + C3 + RK + e6)
    (OUT / "results.json").write_text(json.dumps(D, indent=1) + "\n", encoding="utf-8", newline="\n")
    allr = D["records"]
    for name, e in (("e1_eps_vs_n.csv", "E1"), ("e2_fixed_eps.csv", "E2"), ("e3_collusion.csv", "E3"),
                    ("e4_per_block.csv", "E4"), ("e5_timing_illustrative.csv", "E5")):
        write_csv(name, sel(allr, experiment=e))
    write_csv("rounds.csv", [{k: v for k, v in r.items() if k != "accuracy_by_round"} for r in rounds])
    D = json.loads((OUT / "results.json").read_text(encoding="utf-8"))      # as the readme mode will see it
    readme(D, NOTES)
    plots(D)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
