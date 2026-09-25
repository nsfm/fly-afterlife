"""review_timing_phase.py (docs/REVIEW_STANCE_TIMING.md, questions 1 and 3): is the lift rhythm phase-locked to the fore-aft swing, in the
standing vectors' motor pools, and in the cord that listens to a real fly's steps (--kin-drive). READ-ONLY, saved arrays only.

    uv run python experiments/solver/review_timing_phase.py [--json out.json]

per run, per leg, from <run>.cells.npz frames (10 ms counts, after the 2 s warm-up) and the body arrays:
  A. motor pool against motor pool: levators (lift) vs promotors (swing forward), depressors vs remotors (stance sweep), tibia flexors vs
     promotors, levators vs remotors. the cross-correlation at lags -150..+150 ms (r at 0 and the extreme), and the phase of the second
     pool's spikes in the first pool's cycle (the first pool band-passed 2-15 Hz, its analytic phase, 0 = the first pool's burst peak):
     circular mean (deg), vector strength (VS), a rolled-train null's 95th percentile. in phase: |phase| <= 60 and VS above the null;
     antiphase: |phase| >= 120 and above the null; unlocked: VS at or under the null.
  B. each pool in the leg's own step cycle (lift-off = phase 0): the body's swing (the objective's fine rule on tarsal_force) in the
     standing vectors, the imposed swing (kin_swing) in the kin-drive arms. the swing / stance rate ratio, the mean phase and VS.
     and the same pools against the foot's fore-aft motion in the thorax frame: rate while the foot moves forward / rate while it moves back.
  C. the feet: the phase of lift-off and touchdown in the foot's fore-aft cycle (foot x in the thorax frame, 2-15 Hz, 0 = the front of the
     range, +-180 = the back). the real fly lifts at the back and lands at the front.
"""
from __future__ import annotations
import os, sys, json, argparse, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from review_timing_common import *
import review_paths_feet as PF
rng = np.random.default_rng(0)

RT = "experiments/solver/runs/retest_s10/PROBE_s10_{}_s{}"
P3 = "experiments/solver/runs/probe_p3/PROBE_{}_s{}"
RUNS = [("s10 best s11", "world/body/loop/solver_best_s10_g001_c04", "body")]
RUNS += [(f"retest {v} s{s}", RT.format(v, s), "body") for v in ("g001_c04", "g000_c02", "g002_c06") for s in (13, 14, 15)]
RUNS += [(f"p3 {v} s{s}", P3.format(v, s), "body") for v in ("base", "dng100_hz_x75", "dng100_hz_x100") for s in (11, 12)]
RUNS += [("kd walk (DNg100 100)", "world/body/loop/kd_a_walk", "kd"), ("kd ex walk s11", "world/body/loop/kd_ex_walk", "kd"),
         ("kd ex walk s12", "world/body/loop/kd_ex_walk_s12", "kd"), ("kd rest", "world/body/loop/kd_b_rest", "kd"),
         ("kd deaf (control)", "world/body/loop/kd_e_walk_deaf", "kd")]
PAIRS = [("lev", "pro"), ("dep", "rem"), ("tiflex", "pro"), ("lev", "rem"), ("pro", "rem"), ("lev", "dep"), ("tiext", "rem")]
T0 = 200   # frames (2 s)

def swing_frames(prefix, kind, nfr):
    D = np.load(prefix + ".npz", allow_pickle=True)
    if kind == "kd":
        SW = D["kin_swing"].astype(float); fx = D["kin_foot"][:, :, 0].astype(float)
        sw = SW[T0 * 10:(T0 + nfr) * 10].reshape(nfr, 10, 6).mean(1) > 0.5
        x = fx[T0 * 10:(T0 + nfr) * 10].reshape(nfr, 10, 6).mean(1)
        return sw, x
    FT = D["tarsal_force"].astype(float); sm = np.stack([np.convolve(FT[:, i], np.ones(5) / 5, "same") for i in range(6)], 1); off = sm <= 0.05
    swm = np.zeros_like(off)
    for i in range(6):
        for a, b in PF.Y.runs(off[:, i]):
            if b - a >= 10: swm[a:b, i] = True
    n = min(nfr, len(swm) // 10 - T0); sw = swm[T0 * 10:(T0 + n) * 10].reshape(n, 10, 6).mean(1) > 0.5
    frames = np.arange(T0, T0 + n); fb, _ = PF.body_feet(D, frames)
    return sw, fb[:, :, 0]

def cyc_phase(sw):
    """per frame: the phase in the step cycle, 0 at lift-off (swing onset), nan outside complete cycles."""
    ph = np.full(len(sw), np.nan); on = np.flatnonzero(np.diff(sw.astype(int)) == 1) + 1
    for a, b in zip(on[:-1], on[1:]): ph[a:b] = (np.arange(b - a) + 0.5) / (b - a)
    return ph, on

def measure(prefix, kind):
    P, N = pools(prefix, T0); nfr = len(P["lf"]["lev"]); sw, fx = swing_frames(prefix, kind, nfr); nfr = min(nfr, len(sw))
    R = {}
    for i, l in enumerate(LEG6):
        L = {"rate": {p: float(P[l][p][:nfr].sum() / max(N[l][p], 1) / nfr * 100) for p in POOLS}, "ncell": N[l]}
        for a, b in PAIRS:
            x, y = P[l][a][:nfr], P[l][b][:nfr]; lags, cc = xcorr(x, y)
            if np.all(np.isnan(cc)): L[f"{a}-{b}"] = None; continue
            k = int(np.nanargmax(np.abs(cc)))
            ph, vs, nl, ns = burst_phase(y, x, rng)      # a's spikes in b's cycle
            L[f"{a}-{b}"] = dict(r0=float(cc[15]), rext=float(cc[k]), lag=int(lags[k] * 10), ph=ph, vs=vs, null=nl, n=ns)
        cp, on = cyc_phase(sw[:nfr, i]); ok = ~np.isnan(cp)
        L["steps_hz"] = len(on) / (nfr / 100); L["swing_frac"] = float(sw[:nfr, i].mean())
        vx = np.gradient(fx[:nfr, i]); fwd = vx > 0
        for p in POOLS:
            s = P[l][p][:nfr]
            if s[ok].sum() < 20: L[f"cyc_{p}"] = None; continue
            z = (s[ok] * np.exp(2j * np.pi * cp[ok])).sum() / s[ok].sum()
            null = [abs((np.roll(s, int(rng.integers(50, nfr - 50)))[ok] * np.exp(2j * np.pi * cp[ok])).sum() / max(np.roll(s, 0)[ok].sum(), 1)) for _ in range(20)]
            swr = s[sw[:nfr, i]].mean() / max(s[~sw[:nfr, i]].mean(), 1e-9)
            fr = s[fwd].mean() / max(s[~fwd].mean(), 1e-9)
            L[f"cyc_{p}"] = dict(ph=float(np.degrees(np.angle(z)) % 360), vs=float(abs(z)), null=float(np.quantile(null, 0.95)), sw_st=float(swr), fwd_back=float(fr))
        # C. the feet: lift-off and touchdown in the foot's fore-aft cycle
        fph, _ = hilbert_phase(fx[:nfr, i])
        lo = on; td = np.flatnonzero(np.diff(sw[:nfr, i].astype(int)) == -1) + 1
        circ = lambda idx: (float(np.degrees(np.angle(np.exp(1j * fph[idx]).mean()))), float(abs(np.exp(1j * fph[idx]).mean()))) if len(idx) > 3 else (np.nan, np.nan)
        L["lift_in_x"] = circ(lo); L["land_in_x"] = circ(td)
        R[l] = L
    return R

def verdict(d):
    if d is None or not np.isfinite(d["vs"]): return "silent"
    if d["vs"] <= d["null"]: return "unlocked"
    a = abs(d["ph"])
    return "in phase" if a <= 60 else ("antiphase" if a >= 120 else f"offset {d['ph']:+.0f}")

def f(x, p=2): return "-" if x is None or not np.isfinite(x) else f"{x:.{p}f}"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--json", default=""); a = ap.parse_args()
    res = {}
    for name, pre, kind in RUNS:
        if not os.path.exists(pre + ".cells.npz"): print("missing", pre, file=sys.stderr); continue
        res[name] = measure(pre, kind); print("done", name, file=sys.stderr)
    for a_, b_ in PAIRS:
        print(f"\n## {a_} vs {b_}: r at lag 0 | extreme r (lag ms, + = {b_} follows) | {a_}'s spikes in {b_}'s cycle: phase deg, VS / null95 -> verdict")
        print("| run | " + " | ".join(LEG6) + " |"); print("|---" * 7 + "|")
        for k, R in res.items():
            cells = []
            for l in LEG6:
                d = R[l][f"{a_}-{b_}"]
                cells.append("silent" if d is None else f"{d['r0']:+.2f} / {d['rext']:+.2f} ({d['lag']:+d}) / {f(d['ph'],0)} {f(d['vs'])}/{f(d['null'])} {verdict(d)}")
            print(f"| {k} | " + " | ".join(cells) + " |")
    print("\n## rates, Hz per cell (lev dep pro rem tiflex tiext)")
    for k, R in res.items():
        print(f"| {k} | " + " | ".join(" ".join(f"{R[l]['rate'][p]:.1f}" for p in ("lev", "dep", "pro", "rem", "tiflex", "tiext")) for l in LEG6) + " |")
    for p in POOLS:
        print(f"\n## {p} in the step cycle (0 = lift-off): swing/stance rate ratio, fwd/back ratio (foot moving forward vs back in the thorax frame), phase deg, VS/null")
        for k, R in res.items():
            print(f"| {k} | " + " | ".join("-" if R[l][f"cyc_{p}"] is None else f"{R[l][f'cyc_{p}']['sw_st']:.2f} {R[l][f'cyc_{p}']['fwd_back']:.2f} {R[l][f'cyc_{p}']['ph']:.0f} {R[l][f'cyc_{p}']['vs']:.2f}/{R[l][f'cyc_{p}']['null']:.2f}" for l in LEG6) + " |")
    print("\n## the feet: lift-off and touchdown phase in the foot's fore-aft cycle (0 = front, +-180 = back), deg (VS); steps/s; swing fraction")
    for k, R in res.items():
        print(f"| {k} | " + " | ".join(f"{f(R[l]['lift_in_x'][0],0)} ({f(R[l]['lift_in_x'][1])}) / {f(R[l]['land_in_x'][0],0)} ({f(R[l]['land_in_x'][1])}) {R[l]['steps_hz']:.1f} {R[l]['swing_frac']:.2f}" for l in LEG6) + " |")
    if a.json: json.dump(res, open(a.json, "w"), indent=1, default=float)

if __name__ == "__main__":
    main()
