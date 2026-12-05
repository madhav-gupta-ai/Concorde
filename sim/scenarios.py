"""Adoption scenarios: would network DP keep the decisions if Concorde were widely used? Numpy only.

    python sim/scenarios.py          writes sim/results/scenarios.json

THIS IS A SCENARIO CALCULATION, NOT A MEASUREMENT OF A BIG NETWORK. Nothing here runs with millions of users.

How it works. In one round the noise that reaches a note's score is  sigma / (p * sqrt(n)),  where n is the
number of users and p the share of them who rate a given note (derivation: the token carries noise of
standard deviation sigma * sqrt(n) per slot and is divided by n * p). So a network of n_big users with
participation p behaves like our 8000-user run with the noise multiplied by

    (p_sim * sqrt(n_sim)) / (p * sqrt(n_big)).

We run the real Polis matrices resampled to 8000 users with the noise scaled that way. The first rows check
the rescaling against a run we really did (64000 resampled users, sim/results/scale_up.json).

Assumptions, all of them optimistic or unverified:
- the scenario's users vote like the Polis participants, and every note gets the same participation p;
- sigma is the one the accountant gives for 8000 users; epsilon was NOT computed for the scenario sizes
  (for 500..8000 users the sigma needed falls with the user count, so this is probably more noise than needed);
- the token walk is one sequential walk over all users, which is not practical at these sizes, and a
  parallel version is not analysed;
- one model for all users, although the viewpoint axis differs from country to country.

User counts (monthly active users; third-party or company figures, see CREDITS.md):
  Instagram worldwide 3.0 billion (Meta, September 2025); Instagram in France 28.2 million (We Are Social /
  Meltwater, January 2026). "Adoption" is the share of them who use Concorde.
"""
import json
from pathlib import Path

import numpy as np

from concorde_sim import shown, train
from experiment import C, DELTA, K, NOISE_SEEDS, law, sigma_for
from polis import CONVERSATIONS, load
from polis_experiment import resample

HERE = Path(__file__).resolve().parent
N_SIM = 8000
EPSS = (2.0, 8.0)
ADOPTION = 0.10
PLATFORMS = (("Instagram, France", 28.2e6), ("Instagram, worldwide", 3.0e9))
PARTICIPATION = ((6e-5, "0.006% (X Community Notes today: about 72 ratings per note, 1.15 million contributors)"),
                 (1e-3, "0.1%"),
                 (1e-2, "1%"))
CHECK_N = 64000                     # a size we really ran, to check the rescaling


def run(data, N, per, sigma, base):
    U, Nn, R = data
    kept, wrong = [], []
    for s in NOISE_SEEDS:
        _, i, f = train(U, Nn, R, N_SIM, N, "per_user", sigma, C, K, noise_seed=s, anchor=None, per=per)
        kept.append(int(np.sum(shown(i, f) & base)))
        wrong.append(int(np.sum(shown(i, f) & ~base)))
    return kept, wrong


if __name__ == "__main__":
    v, p = law(N_SIM, "network")
    sigmas = {eps: sigma_for(eps, v, p) for eps in EPSS}
    rows = []
    for name in CONVERSATIONS:
        U0, Nn0, R0, n0, N = load(name)
        per = int(round(len(R0) / n0))
        data = resample(U0, Nn0, R0, n0, N_SIM)
        p_sim = float(np.median(np.bincount(data[1], minlength=N))) / N_SIM
        _, i, f = train(*data, N_SIM, N, "none", C=C, K=K, anchor=None, per=per)
        base = shown(i, f)
        print(f"{name}: {int(base.sum())}/{N} statements shown without noise; participation in the data {p_sim:.1%}",
              flush=True)
        cases = [(f"check: {CHECK_N} resampled users (really run)", CHECK_N, p_sim, "as in the data", True)]
        cases += [(f"{pl}, {ADOPTION:.0%} adoption", users * ADOPTION, part, label, False)
                  for pl, users in PLATFORMS for part, label in PARTICIPATION]
        for title, n_big, part, label, check in cases:
            mult = (p_sim * np.sqrt(N_SIM)) / (part * np.sqrt(n_big))
            for eps in EPSS:
                kept, wrong = run(data, N, per, sigmas[eps] * mult, base)
                rows.append(dict(dataset=name, scenario=title, check=check, users=int(n_big), participation=part,
                                 participation_label=label, raters_per_note=int(part * n_big),
                                 noise_multiplier=round(float(mult), 4), sigma_for_eps_at_8000_users=eps,
                                 shown_without_noise=int(base.sum()), statements=N, kept=kept, wrongly_shown=wrong))
                print(f"  {title:44s} participation {part:8.4%} raters/note {int(part * n_big):9d} noise x{mult:8.3f} "
                      f"eps-level {eps:.0f}: kept {kept} of {int(base.sum())}, wrongly shown {wrong}", flush=True)
    out = dict(settings=dict(K=K, C=C, delta=DELTA, variant="network", noise_seeds=NOISE_SEEDS, n_sim=N_SIM,
                             adoption=ADOPTION,
                             note="scenario calculation by rescaled noise on resampled Polis data; no run has millions of "
                                  "users; epsilon was not computed for the scenario sizes; see the file header of "
                                  "sim/scenarios.py for the assumptions"),
               rows=rows)
    (HERE / "results" / "scenarios.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote sim/results/scenarios.json")
