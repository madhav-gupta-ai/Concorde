"""FFT accountant for ideal iid routing. Requires NumPy and SciPy.
Run: OPENBLAS_NUM_THREADS=1 python fft_walk.py --jobs 2
Each JSON record estimates one endpoint of the exact-arithmetic enclosure.
Command line: fixed T=2000, K=50, C=1, delta=1e-6. Bounds exclude floating-point error.

Written by another language model for the team. Changed afterwards (with an AI coding assistant) so that
sim/e6_hidden_route.py can call run() with the repository's parameters:
- run() takes T, K, C and the lattice period (defaults: the original values and the original period table);
- the time-FFT size follows T (8192 for T = 2000, as before);
- the block profiles are Fourier-transformed row by row, so the (T+1) x bins table is never held in memory.
With the defaults the numbers are the same as before the change.

View "A": route known (the adversary knows which blocks hold the target's visits; the team's Theorem A).
View "B": route hidden: each block is amplified by subsampling (the team's Lemma B) and the blocks are then
composed. That composition is the team's claim; it is not proved or checked here.
"""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import numpy as np
from scipy import fft
from scipy.optimize import brentq
from scipy.special import ndtr
from scipy.stats import binom

T, K, DELTA = 2000, 50, 1e-6


def minorant(values, x, step):
    """Convex lower hull in alpha=exp(x), with symmetric extension at one."""
    alpha = np.exp(x)
    values = np.maximum(values, 0)
    values[-1] = 0
    values[0] = min(values[0], np.min((2*values[1:]+np.expm1(x[1:])) /
                                      (1+alpha[1:])))
    idx = np.arange(len(x))
    slopes = np.diff(values)/(alpha[:-1]*step)
    if np.all(slopes[1:] >= slopes[:-1]):
        return values
    # Pool adjacent slope violations. Most curves are already convex.
    hull = []
    for j in idx:
        while len(hull)>=2:
            a,b = hull[-2:]
            if (values[b]-values[a])*(alpha[j]-alpha[b]) <= (
                    values[j]-values[b])*(alpha[b]-alpha[a]):
                break
            hull.pop()
        hull.append(j)
    return np.interp(alpha, alpha[hull], values[hull])


def block_rows(n, m, sigma, size, view, side, T=T, C=1.0, period=None, weights=None):
    """Grid chords of block hockey-stick profiles; store short tails at zero.

    Returns the Fourier transform of every block row, the grid step, the truncation errors, the rows
    projected on `weights` (for the Chernoff bounds) and the smallest lattice mass."""
    p = 1/(n-m)
    if period is None:
        period = (160 if n == 200 else 96 if view == "A" else 36 if n == 2000 else 20)/sigma
    h = period/size
    cap = int(np.floor(0.43*size))
    freq = np.empty((T+1, size//2+1), complex)
    freq[0] = 1
    if weights is None:
        weights = np.zeros((0, size))
    proj = np.zeros((T+1, len(weights)))
    proj[0] = weights[:, 0]
    min_mass = 0.0
    row = np.zeros(size)
    error = np.zeros(T+1)
    for ell in range(1, T+1):
        eta = -np.expm1(ell*np.log1p(-p))
        # PMF cutoff chosen using an unconditional binomial tail.
        amax = min(ell, int(binom.isf(1e-15, ell, p))+1)
        a = np.arange(1, amax+1)
        prob = binom.pmf(a, ell, p)
        d = 2*C*a/(sigma*np.sqrt(ell))
        # Beyond this point the positive Gaussian component tail is < Phi(-9).
        cutoff = d[-1]**2/2+9*d[-1]
        if view == 'B':
            cutoff = np.log1p(eta*np.expm1(cutoff))
        last = min(cap, int(np.ceil(cutoff/h))+1)
        x = np.arange(last+2)*h
        points = x if side == 'upper' else (np.arange(last+2)+0.5)*h
        v = np.log1p(np.expm1(points)/eta) if view == 'B' else points
        z = d[:, None]/2-v/d[:, None]
        qtail = ndtr(z-d[:, None])
        curve = prob @ (ndtr(z)-np.exp(v)*qtail)
        if side == 'lower':
            deriv = -(prob @ qtail)/(eta if view == 'B' else 1)
            scaled = np.exp(points)*deriv
            left = curve+scaled*np.expm1(-h/2)
            right = curve+scaled*np.expm1(h/2)
            # If a tangent crosses zero, use the zero minorant on that
            # whole interval before connecting adjacent endpoint values.
            usable = (left >= 0) & (right >= 0)
            left[~usable] = 0
            right[~usable] = 0
            left[1:] = np.minimum(left[1:], right[:-1])
            curve = minorant(left, x, np.expm1(h))
        # Positive lattice masses from the jumps in the chord slopes;
        # use a first-difference form to reduce cancellation.
        slope = np.diff(curve)/np.expm1(h)
        pos = slope[1:]-np.exp(h)*slope[:-1]
        pos = np.maximum(pos, 0)
        neg = np.exp(-x[1:last+1])*pos
        row[:] = 0
        row[1:last+1] = pos
        row[-last:] = neg[::-1]
        row[0] = 1-pos.sum()-neg.sum()
        freq[ell] = fft.rfft(row)
        proj[ell] = weights @ row
        min_mass = min(min_mass, float(row.min()))
        tail = binom.sf(amax, ell, p)
        # At or beyond last*h before rounding, P(|L| > last*h) bounds
        # the probability of a rounded index strictly beyond last.
        j = last
        upper, lower = ndtr(z[:, j]), ndtr(z[:, j]-d)
        if view == 'B':
            tail = tail/eta + prob @ (upper + (2/eta-1)*lower)
        else:
            tail += prob @ (upper+lower)
        error[ell] = tail if side == "upper" else 0.
    return freq, h, error, proj, min_mass


def renewal_mgf(f, q):
    """Positive-coefficient renewal recurrence, including the terminal run."""
    T = len(f)-1
    a = (1-q)**np.arange(T+1)*f
    g = np.ones(T+1)
    for t in range(1, T+1):
        g[t] = a[t] + q*(a[:t] @ g[t-1::-1])
        if not np.isfinite(g[t]):
            return np.inf
    return g[-1]


def time_size(T):
    return 1 << int(np.ceil(np.log2(4*T)))


def compose(freq, q, size, K=K):
    """Extract the length-T coefficient at every loss Fourier frequency. freq[ell] = rfft of block row ell."""
    T = freq.shape[0]-1
    TIME_SIZE, RADIUS = time_size(T), np.exp(-7.0/T)
    nf = freq.shape[1]
    result = np.empty(nf, complex)
    u = np.arange(T+1)
    factors = ((1-q)*RADIUS)**u
    angle = np.exp(-2j*np.pi*np.arange(TIME_SIZE)/TIME_SIZE)
    extract = np.conj(angle[(np.arange(TIME_SIZE)*T)%TIME_SIZE])/(TIME_SIZE*RADIUS**T)
    for j in range(0, nf, 32):
        a = fft.fft(freq[:, j:j+32].T*factors, n=TIME_SIZE, axis=1)
        g = a/(1-q*RADIUS*angle*a)
        result[j:j+len(a)] = g @ extract
    # Zero frequency has coefficient exactly one; include no aliases there.
    result[0] = 1
    return fft.irfft(result**K, n=size)


def run(case, bins, T=T, K=K, C=1.0, period=None):
    n, m, sigma, view, side = case
    if bins is None:
        bins = 65536 if n == 20000 and view == "B" else 16384
    q = m/n
    RADIUS, TIME_SIZE = np.exp(-7.0/T), time_size(T)
    if period is None:
        period = (160 if n == 200 else 96 if view == "A" else 36 if n == 2000 else 20)/sigma
    h = period/bins
    x = np.rint(np.fft.fftfreq(bins)*bins)*h
    rates = np.array([.20,.35,.5,.7,1.,1.4,2.,3.])*sigma/C
    with np.errstate(over="ignore"):
        weights = np.array([np.exp(sign*rate*x) for sign in [-1,1] for rate in rates])
    freq, h, local_errors, proj, min_mass = block_rows(n,m,sigma,bins,view,side,T,C,period,weights)
    ell = np.arange(1,T)
    expected = np.zeros(T+1)
    expected[1:T] = (1-q)**ell*(2*q+(T-ell-1)*q*q)
    expected[T] = (1-q)**T
    dropped = K*(expected @ local_errors)
    # Chernoff bounds are applied to the actually retained lattice law.
    tails = []
    for i in range(2):
        bounds = []
        for k, rate in enumerate(rates):
            f = proj[:, i*len(rates)+k]
            with np.errstate(over="ignore", invalid="ignore"):
                v = renewal_mgf(f, q)
            if np.isfinite(v) and v>0:
                bounds.append(K*np.log(v)-rate*(bins*h/2))
        tails.append(np.exp(min(0, min(bounds))) if bounds else 1.0)
    wrap = sum(tails)
    # Correcting DC changes the one-round measure by <= alias_one in L1
    # in addition to the positive aliases themselves.
    alias = np.expm1(K*np.log1p(2*RADIUS**TIME_SIZE/(1-RADIUS**TIME_SIZE)))
    pmf = compose(freq,q,bins,K)
    def delta(e):
        active = x>e
        return pmf[active] @ (-np.expm1(e-x[active]))
    error = dropped+wrap+alias
    if error >= DELTA:
        raise ArithmeticError("Truncation budget exceeds target; increase the period.")
    target = DELTA-error if side == "upper" else DELTA+error
    endpoint = brentq(lambda e: delta(e)-target, 0, max(x), xtol=1e-11)
    return dict(n=n, m=m, sigma=sigma, view=view, side=side, T=T, K=K, C=C, period=period,
                bins=bins, h=h, epsilon=endpoint,
                status="floating-point estimate of enclosure endpoint",
                trunc=dropped, wrap=wrap, alias=alias,
                min_block_mass=min_mass,
                negative_fft_mass=-np.minimum(pmf,0).sum())


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--bins', type=int, default=None)
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--case', nargs=4,metavar=('N','M','SIGMA','VIEW'))
    parser.add_argument("--side",choices=["both","upper","lower"],default="both")
    args=parser.parse_args()
    cases=[(n,m,s,v) for n,m in [(2000,1),(2000,10),(2000,50),(200,1),
                                   (200,2),(2000,20),(20000,1),(20000,200)]
           for s in (1,2,4,8) for v in ('B','A')]
    if args.case:
        n, m, s, v = args.case
        case = (int(n), int(m), int(s), v)
        if case not in cases:
            parser.error("--case must be one of the parameter combinations in the tables")
        cases = [case]
    cases = [(*case,side) for case in cases for side in (("upper","lower") if args.side=="both" else (args.side,))]
    if args.bins is not None and (args.bins < 16 or args.bins % 2):
        parser.error("--bins must be an even integer of at least 16")
    with ProcessPoolExecutor(args.jobs) as pool:
        for record in pool.map(partial(run,bins=args.bins),cases):
            print(json.dumps(record),flush=True)
