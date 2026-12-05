"""What would many more users give? Network DP on the Polis matrices, resampled far beyond their real size.

    python sim/scale_up.py          writes sim/results/scale_up.json (rewritten after every size)

Read this before quoting a number from it:

- These are NOT bigger real datasets. Real participants are drawn with replacement, so each real person
  appears many times. The statements stay the same, so votes per statement grow with the user count.
  On a real platform more users also bring more notes, and votes per note may not grow at all.
- The accountant is too slow beyond a few thousand users, so the noise is NOT computed for each size.
  Every size uses the sigma the accountant gives for 8000 users. For 500..8000 users the sigma needed for a
  fixed epsilon falls as users are added (sim/results/experiment.json), so if that trend continues this is
  more noise than needed and the results are pessimistic. That the trend continues is an assumption:
  epsilon was not computed for these sizes.

Metric as in tune_k_c.py, against the noise-free run on the same resampled data:
  kept           statements shown without noise that the noisy run still shows
  wrongly_shown  statements the noisy run shows and the noise-free run does not
"""
import json
from pathlib import Path

import numpy as np

from concorde_sim import shown, train
from experiment import C, DELTA, K, NOISE_SEEDS, law, sigma_for
from polis import load
from polis_experiment import resample

HERE = Path(__file__).resolve().parent
SIGMA_FROM_N = 8000
EPSS = (2.0, 8.0)
RUNS = (("vtaiwan.uberx", (16000, 32000, 64000, 128000)),
        ("american-assembly.bowling-green", (16000, 32000, 64000)))


if __name__ == "__main__":
    v, p = law(SIGMA_FROM_N, "network")
    sigmas = {eps: sigma_for(eps, v, p) for eps in EPSS}
    rows = []
    for name, sizes in RUNS:
        U0, Nn0, R0, n0, N = load(name)
        per = int(round(len(R0) / n0))
        for n in sizes:
            U, Nn, R = resample(U0, Nn0, R0, n0, n)
            _, i, f = train(U, Nn, R, n, N, "none", C=C, K=K, anchor=None, per=per)
            base = shown(i, f)
            for eps in EPSS:
                kept, wrong = [], []
                for s in NOISE_SEEDS:
                    _, i, f = train(U, Nn, R, n, N, "per_user", sigmas[eps], C, K, noise_seed=s, anchor=None, per=per)
                    kept.append(int(np.sum(shown(i, f) & base)))
                    wrong.append(int(np.sum(shown(i, f) & ~base)))
                rows.append(dict(dataset=name, resampled=True, n=n, real_participants=n0, statements=N,
                                 votes_per_statement=int(np.median(np.bincount(Nn, minlength=N))),
                                 eps_at_8000_users=eps, sigma=round(sigmas[eps], 3),
                                 shown_without_noise=int(base.sum()), kept=kept, wrongly_shown=wrong))
                print(f"{name:32s} n={n:6d} sigma for eps={eps:.0f} at 8000 users: shown without noise "
                      f"{int(base.sum())}/{N}, kept {kept}, wrongly shown {wrong}", flush=True)
            out = dict(settings=dict(K=K, C=C, delta=DELTA, variant="network", noise_seeds=NOISE_SEEDS,
                                     sigma_from_n=SIGMA_FROM_N,
                                     source="Polis openData, CC BY 4.0, https://github.com/compdemocracy/openData",
                                     note="resampled real participants, not bigger real data; epsilon was NOT computed "
                                          "for these sizes: sigma is the one for 8000 users, assumed to be more than needed"),
                       rows=rows)
            (HERE / "results" / "scale_up.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8",
                                                           newline="\n")
    print("wrote sim/results/scale_up.json")
