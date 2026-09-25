"""review_timing_common.py (docs/REVIEW_STANCE_TIMING.md): the shared reads for the review_timing_* scripts. READ-ONLY.
the leg motor pools per leg from a <run>.cells.npz (frames: per-cell spike counts per 10 ms), the leg of each MN from world/legmn.npz,
the pools as the body's role map has them (experiments/solver/review_levers_common.POOLS, --hind-map v2 names included)."""
from __future__ import annotations
import os, sys, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.chdir(ROOT)
LEG6 = ["lf", "lm", "lh", "rf", "rm", "rh"]
POOLS = {
    "lev": ["Tr flexor MN", "Acc. tr flexor MN"],
    "dep": ["Tr extensor MN", "Sternotrochanter MN", "MNhl01", "MNhl02"],
    "tiext": ["Ti extensor MN"],
    "tiflex": ["Ti flexor MN", "Acc. ti flexor MN"],
    "pro": ["Tergopleural/Pleural promotor MN", "Sternal anterior rotator MN", "MNhl62"],
    "rem": ["Pleural remotor/abductor MN", "Sternal posterior rotator MN", "MNhl29"],
}
_lm = np.load("world/legmn.npz"); _wb = np.load("brain_whole.npz", allow_pickle=True)["bodyId"].astype(np.int64)
LEGOF = {}
for g, L in (("fl", "f"), ("ml", "m"), ("hl", "h")):
    for s in "LR":
        for i in _lm[f"{g}_{s}"]: LEGOF[int(_wb[i])] = s.lower() + L

def pools(prefix, t0_frame=200):
    """{leg: {pool: summed count per 10 ms frame}} plus the per-pool cell counts; frames from t0_frame (2 s warm-up) on."""
    C = np.load(prefix + ".cells.npz", allow_pickle=True); ty = C["type"].astype(str); X = C["frames"].astype(float)[t0_frame:]
    leg = np.array([LEGOF.get(int(b), "") for b in C["bodyId"]])
    out, ncell = {}, {}
    for l in LEG6:
        out[l] = {}; ncell[l] = {}
        for p, T in POOLS.items():
            m = (leg == l) & np.isin(ty, T); out[l][p] = X[:, m].sum(1); ncell[l][p] = int(m.sum())
    return out, ncell

def xcorr(a, b, maxlag=15):
    """corr(a[t], b[t + lag]) for lag in frames (10 ms): lag > 0 means b follows a."""
    n = len(a); ya = a - a.mean(); yb = b - b.mean()
    if ya.std() == 0 or yb.std() == 0: return np.arange(-maxlag, maxlag + 1), np.full(2 * maxlag + 1, np.nan)
    lags = np.arange(-maxlag, maxlag + 1)
    cc = np.array([np.corrcoef(ya[max(0, -L):n - max(0, L)], yb[max(0, L):n - max(0, -L)])[0, 1] for L in lags])
    return lags, cc

def hilbert_phase(x, lo=2.0, hi=15.0, dt=0.01):
    """the phase of x band-passed lo-hi Hz (FFT mask, then the analytic signal): 0 = the peak of the pool's burst."""
    y = x - x.mean(); n = len(y); F = np.fft.fft(y); f = np.fft.fftfreq(n, dt)
    H = np.zeros(n); H[(f >= lo) & (f <= hi)] = 2.0          # positive band doubled, negatives zeroed: the analytic signal
    z = np.fft.ifft(F * H); return np.angle(z), np.abs(z)

def burst_phase(ref, other, rng, draws=20):
    """the phase of `other`'s spikes in `ref`'s cycle (0 = ref's burst peak): circular mean in deg, vector strength, the rolled null's 95th
    percentile of the vector strength, and the number of spikes weighted."""
    ph, _ = hilbert_phase(ref); wgt = other
    if wgt.sum() < 20 or ref.std() == 0: return np.nan, np.nan, np.nan, wgt.sum()
    z = (wgt * np.exp(1j * ph)).sum() / wgt.sum()
    null = [abs((np.roll(wgt, int(rng.integers(50, len(wgt) - 50))) * np.exp(1j * ph)).sum() / wgt.sum()) for _ in range(draws)]
    return float(np.degrees(np.angle(z))), float(abs(z)), float(np.quantile(null, 0.95)), float(wgt.sum())
