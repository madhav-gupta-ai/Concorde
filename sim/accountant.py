"""Privacy accountant for the token-walk summation ("Theorem 3b", aggregation-only version). Numpy only.

Setting: n users, K rounds of T steps. Each step the token is at a uniformly random user, who adds a
vector clipped to L2 norm C plus fresh N(0, sigma^2 I) noise. The sum is released after every round.
Neighbouring datasets replace one user's data, so one contribution moves by at most 2C.

An adversary made of m users (m = 0: an outsider who only sees the released sums) cuts each round into
blocks of consecutive steps held by non-members. Let a = visits of the protected user u in a block and
l = the block length, and R = sum over all blocks of all rounds of a^2 / l. Conditional on the walk the
adversary's whole view is a Gaussian mechanism with mu = (2C / sigma) * sqrt(R), so

    delta(eps) = E_walk[ Delta(eps; (2C / sigma) * sqrt(R)) ].

This file computes the law of R deterministically (no Monte Carlo) and turns it into eps for a target delta.

Limits, do not hide:
- The bound does NOT use that the walk is hidden. Hiding it helps on short blocks; that part is not accounted.
- Atoms of R are placed on a grid by mean-preserving interpolation. The result is accurate but not
  interval-certified. Use round_law(..., interpolate=False) for a rounded-up (conservative) grid.
- Honest-but-curious users only; no noise reuse; contributions fixed within a round; walk independent of data.

Per-round cap (capped_block_law, capped_law): a user's vector enters only at its first visit of a round, later
visits add noise only, so a counts 0 or 1 and one block per round matters. The law of that block's length is
computed in closed form, the K-round law is rounded UP on its grid and every dropped probability is added to
delta. Numbers from it are upper bounds given the theorem, in floating point (no interval arithmetic).
"""
import math
import numpy as np

H = 2.5e-4          # grid step for R
N1 = 32768          # per-round grid size (covers R up to N1 * H = 8.19)
XCAP = 4.0          # a single block with a^2 / l above this is dropped (its mass is added to delta)
AMAX = 30           # largest number of visits of u in one block that is tracked


def _log_binom_pmf(T, p, amax):
    """log P(Bin(l, p) = a) for l = 0..T, a = 0..amax (-inf where a > l)."""
    lf = np.concatenate([[0.0], np.cumsum(np.log(np.arange(1, T + 1)))])
    l = np.arange(T + 1)[:, None]
    a = np.arange(amax + 1)[None, :]
    ok = a <= l
    la = np.where(ok, a, 0)
    out = lf[l] - lf[la] - lf[l - la] + la * math.log(p) + (l - la) * math.log1p(-p)
    return np.where(ok, out, -np.inf)


def _log_binom_row(N, p, amax):
    """log P(Bin(N, p) = a) for a = 0..amax, for one N (no table)."""
    a = np.arange(min(amax, N) + 1)
    lg = np.frompyfunc(math.lgamma, 1, 1)
    logc = math.lgamma(N + 1) - lg(a + 1.0).astype(float) - lg(N - a + 1.0).astype(float)
    return logc + a * math.log(p) + (N - a) * math.log1p(-p)


def round_law(n, T, m=1, interpolate=True, chunk=256):
    """pmf of one round's R on the grid k * H, k = 0..N1-1. May sum to slightly less than 1 (dropped mass)."""
    q = m / n                                    # a step is held by the adversary
    p = 1.0 / (n - m)                            # a non-adversary step is held by u
    amax = min(AMAX, T)
    P = np.exp(_log_binom_pmf(T, p, amax))       # (T+1, amax+1)
    l = np.arange(T + 1)[:, None].astype(float)
    a = np.arange(amax + 1)[None, :].astype(float)
    x = np.where(l > 0, a * a / np.maximum(l, 1), 0.0)
    P = np.where(x <= XCAP, P, 0.0)              # dropped mass is accounted for through the missing total
    pos = x / H
    k0 = np.floor(pos).astype(np.int64) if interpolate else np.ceil(pos - 1e-12).astype(np.int64)
    f = (pos - k0) if interpolate else np.zeros_like(pos)
    k0 = np.minimum(k0, N1 - 2)
    w = P * ((1 - q) ** np.arange(T + 1))[:, None]          # weight of "block of length l with a visits"

    # number of adversary visits per round that we expand over
    J = 0
    if m > 0:
        mean = T * q                             # visits beyond J have probability far below 1e-15
        J = min(T, int(mean + 10 * math.sqrt(mean) + 20))

    Z = 1 << int(math.ceil(math.log2(2 * T + 2)))
    E = np.exp(-2j * np.pi * np.arange(N1) / N1)
    nf = N1 // 2 + 1
    phi = np.empty(nf, dtype=complex)
    for s0 in range(0, nf, chunk):
        s = np.arange(s0, min(s0 + chunk, nf), dtype=np.int64)[:, None]
        A = np.zeros((s.shape[0], T + 1), dtype=complex)    # A[s, l] = (1-q)^l * E[exp(i s R_block) | length l]
        for ai in range(amax + 1):
            if w[:, ai].max() < 1e-18:           # negligible everywhere; the mass goes to delta
                continue
            A += (w[:, ai] * (1 - f[:, ai]))[None, :] * E[(s * k0[None, :, ai]) % N1]
            if interpolate and ai > 0:
                A += (w[:, ai] * f[:, ai])[None, :] * E[(s * (k0[None, :, ai] + 1)) % N1]
        # round = block, adversary step, block, ..., block  ->  sum_j q^j [z^(T-j)] A(z)^(j+1)
        Pj = A
        res = Pj[:, T].copy()
        if J > 0:
            FA = q * np.fft.fft(A, Z, axis=1)                # q folded in, so coefficients stay probabilities
            for j in range(1, J + 1):
                Pj = np.fft.ifft(np.fft.fft(Pj, Z, axis=1) * FA, axis=1)[:, :T + 1]
                res += Pj[:, T - j]
        phi[s[:, 0]] = res
    return np.maximum(np.fft.irfft(phi, N1), 0.0)


def total_law(pmf_round, K, keep=16384):
    """pmf of R over K independent rounds, on the same grid. Mass lost to truncation stays lost (-> delta)."""
    r = pmf_round[:keep]
    M = 1 << int(math.ceil(math.log2(K * keep)))
    return np.maximum(np.fft.irfft(np.fft.rfft(r, M) ** K, M), 0.0)


def local_law(n, T, K):
    """Local DP composition: R = number of visits of u, Bin(K*T, 1/n). Returns (values, probabilities)."""
    N = K * T
    lp = _log_binom_row(N, 1.0 / n, 2000)
    return np.arange(len(lp), dtype=float), np.exp(lp)


def capped_block_law(n, T, m):
    """Per-round cap. pmf[l], l = 0..T: u is visited in the round and the block that holds its first visit has
    length l. The missing probability, (1 - 1/n)^T, is "u not visited".

    Steps before the first visit are the adversary's with probability m / (n - 1), steps after it with m / n.
    The four cases (block cut by the round's start or by the adversary, on each side) are geometric sums."""
    lrho = math.log1p(-1.0 / n)
    pm = np.zeros(T + 1)
    if m == 0:
        pm[T] = -math.expm1(T * lrho)
        return pm
    qL, qR = m / (n - 1.0), m / float(n)
    lsL, lsR = math.log1p(-qL), math.log1p(-qR)
    la = math.log1p(-(m + 1.0) / n)              # alpha = (1 - 1/n) * sL
    lb = lsR - lrho                              # beta = sR / (1 - 1/n)
    l = np.arange(1, T, dtype=float)
    dR = -np.exp(l * lsR) * np.expm1(l * (la - lsR))        # sR^l - alpha^l
    dB = -np.exp(l * lb) * np.expm1(l * (lsL - lb))         # beta^l - sL^l
    t = np.arange(T, dtype=float)
    pm[T] = np.sum(np.exp(t * (lrho + lsL) + (T - 1 - t) * lsR)) / n          # no adversary step at all
    pm[1:T] += qR * dR                                                        # starts the round, cut on the right
    pm[1:T] += qL * np.exp((T - l) * lrho) * dR                               # cut on the left, ends the round
    both = qL * qR * (math.exp(lrho) * n * dR - math.exp((T - 1) * lrho) * (n - 1.0) * dB)
    both[l > T - 2] = 0.0
    pm[1:T] += np.maximum(both, 0.0)                                          # cut on both sides
    return pm


def _conv_power(a, K):
    """K-fold convolution of a pmf with itself, truncated to len(a) bins (lost mass stays lost -> delta)."""
    L = len(a)
    M = 2 * L

    def mul(x, y):
        return np.maximum(np.fft.irfft(np.fft.rfft(x, M) * np.fft.rfft(y, M), M)[:L], 0.0)

    res, base = None, a
    while K:
        if K & 1:
            res = base if res is None else mul(res, base)
        K >>= 1
        if K:
            base = mul(base, base)
    return res


def capped_law(n, T, K, m, inflation=0.005, max_bins=1 << 24, rel=2e-3):
    """Law of R over K rounds under the per-round cap, rounded up. Returns (values, probabilities, info).

    Probabilities may sum to less than 1: delta() counts the rest fully. info: grid step, bins, the missing
    mass, and a bound on how much the rounding raises the mean of R."""
    pv = -math.expm1(T * math.log1p(-1.0 / n))               # u is visited in a round
    if m == 0:                                               # one block, the whole round: R = Bin(K, pv) / T
        return np.arange(K + 1) / float(T), np.exp(_log_binom_row(K, pv, K)), dict(step=0.0, bins=0, lost=0.0, inflation=0.0)
    p = capped_block_law(n, T, m)[1:]
    x = 1.0 / np.arange(1, T + 1)
    m1 = float((x * p).sum())
    mean, sd = K * m1, math.sqrt(K * max(float((x * x * p).sum()) - m1 * m1, 0.0))
    r = min(float(K), mean + 10 * sd + 2.2)                  # 2.2: room for two blocks of length 1
    while True:
        want = r / (inflation * mean / (K * pv))             # rounding adds at most one step per visited round
        bins = int(min(max_bins, max(1 << 16, 1 << int(math.ceil(math.log2(want))))))
        h = r / bins
        idx = np.ceil(x / h - 1e-9).astype(np.int64)
        a = np.zeros(bins)
        a[0] = 1.0 - pv
        ok = idx < bins
        np.add.at(a, idx[ok], p[ok])
        tot = _conv_power(a, K)
        tot[tot < 1e-20] = 0.0                               # numerical dust; what it removes counts as lost
        lost = max(0.0, 1.0 - float(tot.sum()))
        if lost <= 1e-9 or r >= K:
            break
        r = min(float(K), 1.5 * r)
    k = np.arange(1, bins)                                   # merge bins within a factor 1 + rel, at the upper value
    g = np.floor(np.log(k) / math.log1p(rel))
    starts = np.flatnonzero(np.diff(g, prepend=-1.0))
    ends = np.append(starts[1:], len(k))
    values = np.concatenate([[0.0], k[ends - 1] * h])
    probs = np.concatenate([[tot[0]], np.add.reduceat(tot[1:], starts)])
    return values, probs, dict(step=h, bins=bins, lost=lost, inflation=K * pv * h / mean)


def capped_local_law(n, T, K):
    """Local DP under the per-round cap: R = number of rounds in which u is visited, Bin(K, 1 - (1 - 1/n)^T)."""
    pv = -math.expm1(T * math.log1p(-1.0 / n))
    return np.arange(K + 1, dtype=float), np.exp(_log_binom_row(K, pv, K))


def _log_phi(x):
    """log of the standard normal cdf, stable for very negative x."""
    x = np.asarray(x, dtype=float)
    out = np.empty_like(x)
    far = x < -30
    erfc = np.frompyfunc(math.erfc, 1, 1)
    out[~far] = np.log(np.maximum(0.5 * erfc(-x[~far] / math.sqrt(2)).astype(float), 1e-320))
    out[far] = -0.5 * x[far] ** 2 - np.log(-x[far] * math.sqrt(2 * math.pi))
    return out


def gaussian_delta(eps, mu):
    """Delta(eps; mu) = Phi(-eps/mu + mu/2) - e^eps * Phi(-eps/mu - mu/2), with Delta(eps; 0) = 0."""
    mu = np.asarray(mu, dtype=float)
    out = np.zeros_like(mu)
    pos = mu > 0
    m = mu[pos]
    out[pos] = np.exp(_log_phi(-eps / m + m / 2)) - np.exp(eps + _log_phi(-eps / m - m / 2))
    return np.clip(out, 0.0, 1.0)


def delta(eps, sigma, C, values, probs):
    """delta(eps) for a law of R given as (values, probabilities). Missing probability counts fully."""
    keep = probs > 1e-18
    d = float(np.sum(probs[keep] * gaussian_delta(eps, 2 * C / sigma * np.sqrt(values[keep]))))
    return d + max(0.0, 1.0 - float(probs.sum()))


def epsilon(target_delta, sigma, C, values, probs, hi=1e5):
    """Smallest eps with delta(eps) <= target_delta (bisection). Returns inf if not reachable below `hi`."""
    if delta(hi, sigma, C, values, probs) > target_delta:
        return math.inf
    lo = 0.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if delta(mid, sigma, C, values, probs) > target_delta:
            lo = mid
        else:
            hi = mid
    return hi


def laws(n, T, K, coalition=(0, 1)):
    """Laws of R for each adversary: 'local', 'central_fixed', and one entry per coalition size m."""
    out = {"local": local_law(n, T, K),
           "central_fixed": (np.array([K * T / n ** 2]), np.array([1.0]))}   # every user exactly T/n times a round
    for m in coalition:
        tot = total_law(round_law(n, T, m), K)
        out[f"m={m}"] = (np.arange(len(tot)) * H, tot)
    return out


if __name__ == "__main__":
    n, K, C, target = 2000, 150, 3.0, 1e-6
    T = n
    L = laws(n, T, K, coalition=(0, 1, 10))
    names = {"local": "local DP (every message seen)", "central_fixed": "central, fixed participation",
             "m=0": "outsider (released sums)", "m=1": "one participant", "m=10": "coalition of 10"}
    print(f"n={n} T={T} K={K} C={C} delta={target:g}  (eps per sigma)")
    print(f"{'adversary':32s} {'E[R]':>8s} {'lost':>8s} " + " ".join(f"s={s:<5d}" for s in (1, 2, 4, 8)))
    for key, (v, pr) in L.items():
        row = " ".join(f"{epsilon(target, s, C, v, pr):7.2f}" for s in (1, 2, 4, 8))
        print(f"{names[key]:32s} {float((v * pr).sum()):8.4f} {max(0.0, 1 - pr.sum()):8.1e} {row}")
