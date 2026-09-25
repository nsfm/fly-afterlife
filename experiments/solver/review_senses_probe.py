"""review_senses_probe.py (docs/PROPOSAL_SENSORY_PLAN.md, section 3b): the phase reads for a probe directory, beside its v5 scores.
READ-ONLY: saved arrays only, no simulation; writes nothing but its printout.

    uv run python experiments/solver/review_senses_probe.py probe_timing          # any experiments/solver/runs/<name>/ made by probe.py
    uv run python experiments/solver/review_senses_probe.py probe_senses --legs    # the per-leg table as well

per candidate (mean over its seeds):
  v5, fwd                 from the probe's probe.json (probe.py's own read)
  pro / rem phase         the promotor (remotor) pool's spike phase in the leg's own lift cycle (0 = lift-off, the objective's fine rule on
                          tarsal_force), rate-weighted circular mean, deg; the listening cord's hind promotors sit at 21-33 deg, the
                          standing vectors' at 193-223 (docs/REVIEW_STANCE_TIMING.md; review_senses_phase.py section B)
  lift / land pct         the percentile of the leg's thorax-frame fore-aft range at lift-off / touchdown (review_paths_feet.py; replay
                          lift 0.09-0.27, land 0.61-0.94)
  useful, sweep           the useful share of the foot's fore-aft path, the backward sweep while loaded (mm/s per leg; replay 0.67 path-
                          weighted, sweep mean 4.30)
  prog6                   the proposed progress term: 0.5 s + 0.5 min(w, 2 s), s = clip(fwd / 8), w = mean over legs of clip(sweep / the
                          replay's pair mean (front 6.04, middle 4.14, hind 2.74 mm/s), -1, 1)
"""
from __future__ import annotations
import os, sys, re, json, argparse, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import review_paths_feet as PF, review_yardstick as Y          # chdirs to the repo root
from review_timing_common import LEG6, pools

SWEEP_REF = {"f": (6.15 + 5.93) / 2, "m": (5.30 + 2.97) / 2, "h": (2.88 + 2.60) / 2}   # the replay's sweep per leg, docs/REVIEW_STANCE_PATHS.md section 2
T0 = 2000


def lift_cycle_phase(prefix):
    D = np.load(prefix + ".npz", allow_pickle=True); FT = D["tarsal_force"].astype(float)
    sm = np.stack([np.convolve(FT[:, i], np.ones(5) / 5, "same") for i in range(6)], 1); off = sm <= 0.05
    P, _ = pools(prefix, T0 // 10); out = {}
    for i, l in enumerate(LEG6):
        sw = np.zeros(len(off), bool)
        for a, b in Y.runs(off[:, i]):
            if b - a >= 10: sw[a:b] = True
        sw = sw[T0:]; on = np.flatnonzero(np.diff(sw.astype(int)) == 1) + 1; ph = np.full(len(sw), np.nan)
        for a, b in zip(on[:-1], on[1:]): ph[a:b] = (np.arange(b - a) + 0.5) / (b - a)
        out[l] = {"steps_hz": len(on) / (len(sw) / 1000.0)}
        for p in ("pro", "rem", "lev"):
            y = np.repeat(P[l][p], 10)[: len(ph)]; q = ph[: len(y)]; ok = ~np.isnan(q)
            out[l][p] = float(np.degrees(np.angle((y[ok] * np.exp(2j * np.pi * q[ok])).sum())) % 360) if y[ok].sum() >= 20 else np.nan
    return out


def circ(v):
    v = [x for x in v if np.isfinite(x)]; return float(np.degrees(np.angle(np.exp(1j * np.radians(v)).mean())) % 360) if v else np.nan


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("--legs", action="store_true"); a = ap.parse_args()
    RUN = os.path.join(HERE, "runs", a.name); pj = json.load(open(os.path.join(RUN, "probe.json"))) if os.path.exists(os.path.join(RUN, "probe.json")) else {}
    runs = {}
    for f in sorted(os.listdir(RUN)):
        m = re.match(r"PROBE_(.+)_s(\d+)\.npz$", f)
        if m and os.path.exists(os.path.join(RUN, f.replace(".npz", ".cells.npz"))): runs.setdefault(m.group(1), []).append(int(m.group(2)))
    rows = {}
    for tag, seeds in runs.items():
        R = []
        for sd in seeds:
            pre = os.path.join(RUN, f"PROBE_{tag}_s{sd}")
            try: F = PF.measure(pre, Y.SOLVER_WIN); L = F["legs"]; C = lift_cycle_phase(pre)
            except Exception as e: print("unreadable (a fall?)", tag, sd, repr(e)[:60], file=sys.stderr); continue
            s = float(np.clip(F["speed_fwd"] / 8.0, 0, 1)); w = float(np.mean([np.clip(L[l]["sweep_rate"] / SWEEP_REF[l[1]], -1, 1) for l in LEG6]))
            R.append(dict(v5=pj.get(f"{tag}_s{sd}", {}).get("total", np.nan), fwd=F["speed_fwd"], prog5=s, prog6=0.5 * s + 0.5 * min(w, 2 * s), w=w,
                          legs={l: dict(lift=L[l].get("lift_pct", np.nan), land=L[l].get("land_pct", np.nan), useful=L[l]["useful"], sweep=L[l]["sweep_rate"],
                                        pro=C[l]["pro"], rem=C[l]["rem"], lev=C[l]["lev"], steps=C[l]["steps_hz"]) for l in LEG6}))
            print("read", tag, sd, file=sys.stderr)
        rows[tag] = R
    mn = lambda R, k: float(np.nanmean([r[k] for r in R]))
    lm = lambda R, l, k: float(np.nanmean([r["legs"][l][k] for r in R]))
    print(f"PROBE {a.name}: the phase reads (NOT A RESULT); means over seeds\n")
    print("| candidate | v5 | fwd mm/s | prog5 / prog6 | sweep w | pro phase lf lm lh rf rm rh (deg) | lift pct (mean of 6) | land pct | useful | sweep mm/s |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for tag, R in rows.items():
        print(f"| {tag} | {mn(R, 'v5'):.3f} | {mn(R, 'fwd'):.2f} | {mn(R, 'prog5'):.3f} / {mn(R, 'prog6'):.3f} | {mn(R, 'w'):.3f} | "
              + " ".join(f"{circ([r['legs'][l]['pro'] for r in R]):.0f}" for l in LEG6)
              + f" | {np.mean([lm(R, l, 'lift') for l in LEG6]):.2f} | {np.mean([lm(R, l, 'land') for l in LEG6]):.2f} | {np.mean([lm(R, l, 'useful') for l in LEG6]):.2f} | {np.mean([lm(R, l, 'sweep') for l in LEG6]):.2f} |")
    if a.legs:
        for tag, R in rows.items():
            print(f"\n{tag}: per leg lf lm lh rf rm rh")
            for k in ("lift", "land", "useful", "sweep", "steps"):
                print(f"  {k:7s} " + " ".join(f"{lm(R, l, k):6.2f}" for l in LEG6))
            for k in ("pro", "rem", "lev"):
                print(f"  {k:7s} " + " ".join(f"{circ([r['legs'][l][k] for r in R]):6.0f}" for l in LEG6))


if __name__ == "__main__":
    main()
