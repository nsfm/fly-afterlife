"""review_timing_summary.py <phase.json> (docs/REVIEW_STANCE_TIMING.md): the group medians of review_timing_phase.py --json (standing = s10 best + re-test,
the p3 DNg100 arms, the listening arms). READ-ONLY."""
import json, numpy as np, collections, sys
sys.path.insert(0, "experiments/solver")
from review_timing_phase import verdict
R = json.load(open(sys.argv[1])); LEG6 = ["lf", "lm", "lh", "rf", "rm", "rh"]
G = collections.OrderedDict([("standing (s10 x10)", [k for k in R if k.startswith("s10") or k.startswith("retest")]),
    ("p3 base 49 Hz", [k for k in R if k.startswith("p3 base")]), ("p3 DNg100 75", [k for k in R if "x75" in k]), ("p3 DNg100 100", [k for k in R if "x100" in k]),
    ("kd walk (a)", ["kd walk (DNg100 100)"]), ("kd ex walk s11/s12", ["kd ex walk s11", "kd ex walk s12"]), ("kd rest", ["kd rest"]), ("kd deaf", ["kd deaf (control)"])])
def cm(v):
    v = [x for x in v if x is not None and np.isfinite(x)]
    return np.degrees(np.angle(np.mean(np.exp(1j * np.radians(v))))) if v else np.nan
for pair in ["lev-pro", "dep-rem", "tiflex-pro", "lev-rem", "pro-rem", "lev-dep", "tiext-rem"]:
    print(f"\n## {pair}: median r0 | circ-mean phase | verdicts")
    for g, ks in G.items():
        cells = []
        for l in LEG6:
            ds = [R[k][l][pair] for k in ks]; dd = [d for d in ds if d]
            if not dd: cells.append("silent"); continue
            vc = collections.Counter(verdict(d) if not verdict(d).startswith("offset") else "offset" for d in ds)
            cells.append(f"{np.median([d['r0'] for d in dd]):+.2f} | {cm([d['ph'] for d in dd]):+.0f} | " + ",".join(f"{k[:4]}{v}" for k, v in vc.items()))
        print(f"| {g} | " + " | ".join(cells) + " |")
print("\n## rates Hz/cell lev dep pro rem tiflex tiext (median over group)")
for g, ks in G.items():
    print(f"| {g} | " + " | ".join(" ".join(f"{np.median([R[k][l]['rate'][p] for k in ks]):.1f}" for p in ("lev","dep","pro","rem","tiflex","tiext")) for l in LEG6) + " |")
for p in ["lev", "pro", "dep", "rem", "tiflex"]:
    print(f"\n## {p} in step cycle: median sw/st ratio, fwd/back ratio, phase, VS (locked n/N)")
    for g, ks in G.items():
        cells = []
        for l in LEG6:
            dd = [R[k][l][f"cyc_{p}"] for k in ks if R[k][l][f"cyc_{p}"]]
            if not dd: cells.append("-"); continue
            cells.append(f"{np.median([d['sw_st'] for d in dd]):.2f} {np.median([d['fwd_back'] for d in dd]):.2f} {cm([d['ph'] for d in dd]) % 360:.0f} {np.median([d['vs'] for d in dd]):.2f} ({sum(d['vs'] > d['null'] for d in dd)}/{len(ks)})")
        print(f"| {g} | " + " | ".join(cells) + " |")
print("\n## feet lift / land phase in fore-aft cycle (0 front, 180 back), steps/s, swing frac")
for g, ks in G.items():
    print(f"| {g} | " + " | ".join(f"{cm([R[k][l]['lift_in_x'][0] for k in ks]):+.0f} / {cm([R[k][l]['land_in_x'][0] for k in ks]):+.0f} ({np.nanmedian([R[k][l]['lift_in_x'][1] for k in ks]):.2f}/{np.nanmedian([R[k][l]['land_in_x'][1] for k in ks]):.2f}) {np.median([R[k][l]['steps_hz'] for k in ks]):.1f} {np.median([R[k][l]['swing_frac'] for k in ks]):.2f}" for l in LEG6) + " |")
