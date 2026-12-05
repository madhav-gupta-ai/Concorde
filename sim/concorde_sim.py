"""Pieces 2-3: the bridging model trained through a simulated token walk (numpy only).

mode = "none"      no noise
mode = "central"   one noise term per round, on the sum (standard deviation `sigma`)
mode = "per_user"  everyone adds noise: network DP with a small sigma, local DP with a large one

The token walk is the `visits` array. The sum of T independent noise terms is replaced by one
noise term of standard deviation sqrt(T) * sigma, which is the same thing for the sum.

Privacy unit: neighbouring datasets replace one user's whole data. A contribution is clipped to
L2 norm C, so replacing a user moves one contribution by at most 2C. `accountant.py` uses the same.

Fair comparison: the walk and the initial values come from `seed`, the noise from `noise_seed`.
Runs with the same `seed` and the same C differ only by the noise.

Sign: the model is symmetric under flipping all f_u and f_n. X fixes the sign from the rater
factors, which are private here. We use a public anchor instead: a reference note of known side.
"""
import numpy as np


def make_data(n=2000, N=60, per=15, seed=0, pol=1.0, campaign=0):
    """Simulated ratings. Returns U, Nn, R (one entry per rating) and the note kinds.

    Kinds: 0 helpful to both camps, 1 framed for camp A, 2 framed for camp B, 3 unhelpful.
    Note 0 is always kind 0 (the campaign target) and note 2 is always kind 2 (the sign anchor).
    Density is per / N: raise N to make the data sparser.
    campaign: the last `campaign` users are coordinated. Each rates note 0 as not helpful and
    otherwise behaves like an ordinary rater.
    """
    r = np.random.default_rng(seed)
    f_u = np.where(r.random(n) < 0.5, -1.0, 1.0) * pol + 0.3 * r.normal(size=n)   # two camps
    i_u = 0.1 * r.normal(size=n)
    kind = r.integers(0, 4, size=N)
    kind[:4] = [0, 1, 2, 3]
    i_n = np.select([kind == 0, kind == 1, kind == 2, kind == 3], [0.45, 0.0, 0.0, -0.3])
    f_n = np.select([kind == 0, kind == 1, kind == 2, kind == 3], [0.0, -0.45, 0.45, 0.0])
    U = np.repeat(np.arange(n), per)
    rated = np.stack([r.choice(N, per, replace=False) for _ in range(n)])
    forced = np.zeros((n, per), dtype=bool)
    for u in range(n - campaign, n):
        hit = np.flatnonzero(rated[u] == 0)
        j = hit[0] if len(hit) else 0
        rated[u, j] = 0
        forced[u, j] = True
    Nn = rated.ravel()
    p = np.clip(0.5 + i_u[U] + i_n[Nn] + f_u[U] * f_n[Nn], 0, 1)
    R = (r.random(len(U)) < p).astype(float)
    R[forced.ravel()] = 0.0
    return U, Nn, R, kind


ANCHOR = 2      # public reference note, framed for camp B: its f_n is defined to be positive
TARGET = 0      # the helpful note the simulated campaign tries to suppress


def train(U, Nn, R, n, N, mode="none", sigma=0.0, C=3.0, K=150, lr=0.5, seed=1, noise_seed=0,
          li=0.15, lf=0.03, anchor=ANCHOR, bound=2.0, per=15, norms=None, sums=None, cap=False, trace=None):
    """`per` is a fixed public constant (expected ratings per user) used only to scale the update.
    It must not be computed from the data: the public update may depend on the data only through the token.
    `norms`: pass a list to collect each round's contribution norms before clipping (diagnostics only;
    a real deployment could not see them).
    `sums`: pass a list to collect the L2 norm of each round's exact sum, before any noise (diagnostics only).
    `cap`: per-round cap. A user's vector enters the token only at its first visit of the round; later visits
    add noise only. The update is then scaled by the expected number of users visited, a public constant.
    `trace`: pass a list to collect (i_n, f_n) after every round (diagnostics only)."""
    r = np.random.default_rng(seed)                         # initial values and the walk
    rz = np.random.default_rng([seed, noise_seed, 7])       # the noise, independent of the walk
    mu, i_u, f_u = 0.0, np.zeros(n), 0.1 * r.normal(size=n)
    i_n, f_n = np.zeros(N), 0.1 * r.normal(size=N)
    cnt_u = np.bincount(U, minlength=n)
    D = 2 * N + 1
    for _ in range(K):
        for _ in range(2):                                  # local steps, never leave the device
            e = R - (mu + i_u[U] + i_n[Nn] + f_u[U] * f_n[Nn])
            i_u += lr * (np.bincount(U, e, n) / cnt_u - li * i_u)
            f_u += lr * (np.bincount(U, e * f_n[Nn], n) / cnt_u - lf * f_u)
            i_u, f_u = np.clip(i_u, -bound, bound), np.clip(f_u, -bound, bound)
        e = R - (mu + i_u[U] + i_n[Nn] + f_u[U] * f_n[Nn])
        G = np.zeros((n, D))                                # one contribution vector per rater
        G[:, :N] = np.bincount(U * N + Nn, e, n * N).reshape(n, N)
        G[:, N:2 * N] = np.bincount(U * N + Nn, e * f_u[U], n * N).reshape(n, N)
        G[:, 2 * N] = np.bincount(U, e, n)
        norm = np.linalg.norm(G, axis=1, keepdims=True)
        if norms is not None:
            norms.append(norm[:, 0].copy())
        G *= np.minimum(1.0, C / np.maximum(norm, 1e-12))   # clipping: bounded influence per rater
        T = n
        visits = r.integers(0, n, size=T)                   # the token's random walk
        counts = np.bincount(visits, minlength=n)
        if cap:
            counts = np.minimum(counts, 1)
        token = counts @ G
        if sums is not None:
            sums.append(float(np.linalg.norm(token)))
        if mode == "per_user":                              # local DP and network DP: everyone adds noise
            token += rz.normal(scale=sigma * np.sqrt(T), size=D)
        elif mode == "central":                             # trusted curator: one noise term per round
            token += rz.normal(scale=sigma, size=D)
        added = n * (1.0 - (1.0 - 1.0 / n) ** T) if cap else T   # expected contributions in the token
        scale = added * per / N                             # expected ratings per note in the token
        i_n += lr * (token[:N] / scale - li * i_n)
        f_n += lr * (token[N:2 * N] / scale - lf * f_n)
        mu += lr * (token[2 * N] / (added * per) - li * mu)
        i_n, f_n = np.clip(i_n, -bound, bound), np.clip(f_n, -bound, bound)
        if trace is not None:
            trace.append((i_n.copy(), f_n.copy()))
    if anchor is not None and f_n[anchor] < 0:              # public sign convention; devices flip their f_u too
        f_n = -f_n
    return mu, i_n, f_n


def shown(i_n, f_n):                                        # the publication rule
    return (i_n >= 0.40) & (np.abs(f_n) < 0.5)


if __name__ == "__main__":
    n, N = 2000, 60
    U, Nn, R, kind = make_data(n, N)
    _, i0, f0 = train(U, Nn, R, n, N, mode="none")
    base = shown(i0, f0)
    print("noise-free vs ground truth:", np.mean(base == (kind == 0)))
    for sigma in (1, 2, 4, 8):
        _, i1, f1 = train(U, Nn, R, n, N, mode="per_user", sigma=sigma)
        print(sigma, np.mean(shown(i1, f1) == base))
