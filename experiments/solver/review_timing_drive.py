"""review_timing_drive.py (docs/REVIEW_STANCE_TIMING.md): in the standing vectors, what the logged interneurons' drive onto each leg pool is
made of: rate (Hz, from x_ms after 3 s) x synapses x sign, per logged type, split by the type's coupling class (right: its own co-targets are
lev & pro or dep & rem; wrong: lev & rem or dep & pro). READ-ONLY. the logged types are the solver's gained sets only; the unlogged
inputs (most of every pool's input) are not in this sum.
    uv run python experiments/solver/review_timing_drive.py"""
from review_levers_common import *
P4 = {"lev": "levators", "dep": "depressors", "pro": "promotors", "rem": "remotors"}
def onto(pn):
    m = isMN & (pool == pn); A = np.zeros((N, 6)); ee = m[post]; np.add.at(A, pre[ee], w[ee, None] * np.eye(6)[leg[post[ee]]]); return A
S = {k: onto(v) for k, v in P4.items()}
right = np.minimum(S["lev"], S["pro"]) + np.minimum(S["dep"], S["rem"]); wrong = np.minimum(S["lev"], S["rem"]) + np.minimum(S["dep"], S["pro"])
RT = "experiments/solver/runs/retest_s10/PROBE_s10_{}_s{}"
runs = ["world/body/loop/solver_best_s10_g001_c04"] + [RT.format(v, s) for v in ("g001_c04", "g000_c02", "g002_c06") for s in (13, 14, 15)]
acc = {p: {"right": [], "wrong": [], "neither": []} for p in P4}; bytype = {}
for r in runs:
    C = np.load(r + ".cells.npz", allow_pickle=True); X = C["x_ms"][3000:]; xb = C["x_bodyId"].astype(np.int64); hz = X.sum(0) / (len(X) / 1000)
    tot = {p: {"right": 0.0, "wrong": 0.0, "neither": 0.0} for p in P4}
    for k, b_ in enumerate(xb):
        i = pos.get(int(b_))
        if i is None: continue
        c = "right" if right[i].sum() > wrong[i].sum() and right[i].sum() >= 20 else ("wrong" if wrong[i].sum() > right[i].sum() and wrong[i].sum() >= 20 else "neither")
        for p in P4:
            d = hz[k] * S[p][i].sum() * sg[i]; tot[p][c] += d
            bytype.setdefault((ty[i], p), []).append(d / len(runs))
    for p in P4:
        for c in tot[p]: acc[p][c].append(tot[p][c])
print("| pool | from right couplers | from wrong couplers | from the rest | (Hz x synapses x sign, summed over legs; median of 10 runs) |")
for p in P4: print(f"| {p} | {np.median(acc[p]['right']):+.0f} | {np.median(acc[p]['wrong']):+.0f} | {np.median(acc[p]['neither']):+.0f} | |")
print("\ntop logged types per pool (mean over runs):")
for p in P4:
    tt = sorted({t for (t, q) in bytype if q == p}, key=lambda t: -abs(sum(bytype[(t, p)])))[:6]
    print(f"  {p}: " + ", ".join(f"{t} {sum(bytype[(t, p)]):+.0f}" for t in tt))
