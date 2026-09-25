"""review_levers_runaway.py (docs/REVIEW_SOLVER_LEVERS.md, question 3): why pushexc x8 runs away where x4 stands. READ-ONLY: the graph and
the push probe's saved arrays (experiments/solver/runs/probe_push), nothing run.

    uv run python experiments/solver/review_levers_runaway.py

1. the wiring: pushexc's recurrence (onto itself, and two-step loops through the push pools' other excitors), its share of each push
   pool's E input, and the pools' E / I synapse balance with pushexc's outgoing weights x1 / x2 / x4 / x8 (a count proxy; the size path
   scales the cells' inputs, threshold and noise, not their output, so the proxy is an upper bound on the output side)
2. the sub-sets: 20A/22A, 04B, and 12A001 / 19A010 / 17A017, by target pool
3. the rates: per logged type and per MN pool, mean Hz after the warm-up at each probe gain; and for x4 / x8 / x16 the first time a type's
   200 ms mean crosses 60 and 100 Hz; and when the body force first exceeds the fall line
"""
from review_levers_common import *

PX = SETS["pushexc"]; PI = SETS["pushinh"]
SUB = {"20A/22A": ["IN20A.22A001", "IN20A.22A007", "IN20A.22A004", "IN20A.22A005", "IN20A.22A036", "IN20A.22A028"], "04B": ["IN04B031", "IN04B027"],
       "12A/19A/17A": ["IN12A001", "IN19A010", "IN17A017"]}
PUSHPOOLS = ["depressors", "Ti extensors", "remotors"]
exc = sg > 0
def E_I_onto(mask_post, src=None, g=1.0):
    e = mask_post[post]; s = sg[pre[e]]; ww = w[e].copy()
    if src is not None: ww[src[pre[e]]] *= g
    return ww[s > 0].sum(), ww[s < 0].sum()
print("== 1a. pushexc's recurrence")
e = PX[pre] & PX[post]; print(f"  pushexc -> pushexc: {w[e].sum():.0f} synapses ({(pre[e] != post[e]).sum()} edges); share of pushexc's own E input: {w[e].sum() / E_I_onto(PX)[0]:.3f}")
for t in [x for v in SUB.values() for x in v]:
    m = PX & (ty == t); ee = PX[pre] & m[post]; tot = E_I_onto(m)
    print(f"    onto {t:14s} ({m.sum():2d} cells): from pushexc {w[ee].sum():6.0f} of E {tot[0]:6.0f} ({w[ee].sum() / max(tot[0], 1):.3f}); I in {tot[1]:6.0f}; E/I {tot[0] / max(tot[1], 1):.2f}")
# the push pools' other excitatory premotor cells (>= 50 synapses onto the push pools), and the loops pushexc -> X -> pushexc / -> push pools
pp = isMN & np.isin(pool, PUSHPOOLS)
toPP = np.bincount(pre[pp[post]], weights=w[pp[post]], minlength=N)
X = (toPP >= 50) & exc & ~PX & ~isMN
fromPX = np.bincount(post[PX[pre]], weights=w[PX[pre]], minlength=N); toPXw = np.bincount(pre[PX[post]], weights=w[PX[post]], minlength=N)
print(f"\n  the push pools' other excitors (E, >= 50 synapses onto depressors / Ti extensors / remotors, not pushexc): {X.sum()} cells, {toPP[X].sum():.0f} synapses onto the pools (pushexc: {toPP[PX].sum():.0f})")
print(f"  pushexc -> those cells: {fromPX[X].sum():.0f} synapses; those cells -> pushexc: {toPXw[X].sum():.0f}; two-step loops pushexc -> X -> pushexc through {((fromPX > 0) & (toPXw > 0) & X).sum()} cells, loop weight sum(min(in, out)) {np.minimum(fromPX, toPXw)[X].sum():.0f}")
rank = sorted(np.flatnonzero(X), key=lambda i: -fromPX[i])[:12]
tt = {}
for i in np.flatnonzero(X):
    d = tt.setdefault(ty[i], [0, 0.0, 0.0, 0.0, 0.0]); d[0] += 1; d[1] += fromPX[i]; d[2] += toPXw[i]; d[3] += toPP[i]; d[4] += E_I_onto(np.eye(1, N, i, dtype=bool)[0])[0] if False else 0
print(f"  {'type':16s} {'n':>2s} {'from pushexc':>12s} {'to pushexc':>10s} {'to push pools':>13s} {'pushexc share of its E in':>25s}")
EIN = np.bincount(post, weights=w * exc[pre], minlength=N)
for t, d in sorted(tt.items(), key=lambda kv: -kv[1][1])[:12]:
    m = X & (ty == t); print(f"  {t:16s} {d[0]:2d} {d[1]:12.0f} {d[2]:10.0f} {d[3]:13.0f} {d[1] / max(EIN[m].sum(), 1):25.3f}")
# the pushinh brake: does pushexc drive the push inhibitors (a negative loop), and how much?
print(f"\n  pushexc -> pushinh: {w[PX[pre] & PI[post]].sum():.0f} synapses ({w[PX[pre] & PI[post]].sum() / max(E_I_onto(PI)[0], 1):.3f} of pushinh's E input); pushinh -> pushexc: {w[PI[pre] & PX[post]].sum():.0f} ({w[PI[pre] & PX[post]].sum() / max(E_I_onto(PX)[1], 1):.3f} of pushexc's I input)")
print(f"  pushexc's own input: E {E_I_onto(PX)[0]:.0f}, I {E_I_onto(PX)[1]:.0f} (E/I {E_I_onto(PX)[0] / E_I_onto(PX)[1]:.2f})")

print("\n== 1b. the push pools' E / I input (synapses) with pushexc's outgoing weights scaled (a count proxy), per leg pair")
print(f"  {'pool':12s} {'pair':4s} {'pushexc share of E':>18s} " + " ".join(f"{'E/I x' + str(g):>9s}" for g in (1, 2, 4, 8)))
for p in PUSHPOOLS + ["levators", "promotors", "Ti flexors"]:
    for P in "fmh":
        m = isMN & (pool == p) & np.isin(leg, [LEG6.index("l" + P), LEG6.index("r" + P)])
        E1, I1 = E_I_onto(m); ee = m[post] & PX[pre]; sh = w[ee].sum() / max(E1, 1)
        print(f"  {p:12s} {P:4s} {sh:18.3f} " + " ".join(f"{E_I_onto(m, PX, g)[0] / max(I1, 1):9.2f}" for g in (1, 2, 4, 8)))

print("\n== 2. the sub-sets: synapses per target MN onto each pool (both sides, all pairs), E only; and each sub-set's share of the pool's E")
print(f"  {'sub-set':12s} {'cells':>5s} " + " ".join(f"{p[:11]:>14s}" for p in POOLS))
for nm, T in SUB.items():
    m = np.isin(ty, T) & ~isMN; row = []
    for p in POOLS:
        tm = isMN & (pool == p); ee = m[pre] & tm[post]; E1 = E_I_onto(tm)[0]
        row.append(f"{w[ee].sum() / tm.sum():6.0f} ({w[ee].sum() / E1 * 100:4.1f}%)")
    print(f"  {nm:12s} {m.sum():5d} " + " ".join(f"{x:>14s}" for x in row))
print("  per type (synapses per target MN: depressors / Ti extensors / remotors / levators; share of the depressors' and extensors' E)")
for nm, T in SUB.items():
    for t in T:
        m = (ty == t); v = []
        for p in ["depressors", "Ti extensors", "remotors", "levators"]:
            tm = isMN & (pool == p); v.append(w[m[pre] & tm[post]].sum() / tm.sum())
        dE = w[m[pre] & (isMN & (pool == 'depressors'))[post]].sum() / E_I_onto(isMN & (pool == 'depressors'))[0]
        xE = w[m[pre] & (isMN & (pool == 'Ti extensors'))[post]].sum() / E_I_onto(isMN & (pool == 'Ti extensors'))[0]
        print(f"    {nm:12s} {t:14s} n {m.sum():2d}: " + " / ".join(f"{x:5.0f}" for x in v) + f"   dep {dE * 100:4.1f}%  ext {xE * 100:4.1f}%;  onto levinh {w[m[pre] & SETS['levinh'][post]].sum():5.0f}, onto pushinh {w[m[pre] & PI[post]].sum():5.0f}, onto pushexc {w[m[pre] & PX[post]].sum():5.0f}")

# ---- 3. the rates
RD = "experiments/solver/runs/probe_push"
GAINS = ["base", "pushexc_x2", "pushexc_x4", "pushexc_x8", "pushexc_x16", "pushMN_x2", "pushMN_x4"]
print("\n== 3a. mean rate after the warm-up (Hz per cell), per type / pool, per probe arm (s11 / s12 averaged)")
res = {}
for gname in GAINS:
    acc = {}
    for sd in ("s11", "s12"):
        C = np.load(f"{RD}/PROBE_{gname}_{sd}.cells.npz", allow_pickle=True)
        xh = C["x_ms"].astype(float)[2000:].mean(0) * 1000.0; xt = C["x_type"].astype(str)
        hz = C["frames"].astype(float)[200:].mean(0) * 100.0; ci = np.array([pos[int(x)] for x in C["bodyId"]])
        for t in sorted(set(xt)): acc.setdefault(t, []).append(xh[xt == t].mean())
        for p in POOLS: acc.setdefault("MN " + p, []).append(hz[pool[ci] == p].mean())
    res[gname] = {k: np.mean(v) for k, v in acc.items()}
keys = [t for T in SUB.values() for t in T] + PR.GAIN_SETS[[e[0] for e in PR.GAIN_SETS].index("pushinh")][1] + ["IN16B016", "IN19A008", "IN19A004", "IN13B006", "IN17A001", "IN19A007", "INXXX464"] + ["MN " + p for p in POOLS]
print(f"  {'type':16s} " + " ".join(f"{g.replace('pushexc_', 'pe ').replace('pushMN_', 'MN '):>8s}" for g in GAINS))
for k in keys: print(f"  {k:16s} " + " ".join(f"{res[g].get(k, float('nan')):8.1f}" for g in GAINS))

print("\n== 3b. the first crossing: the earliest time (s) a type's 200 ms mean rate exceeds 60 and 100 Hz; and the fall (body force > 3 uN, 200 ms mean)")
for gname in ["pushexc_x2", "pushexc_x4", "pushexc_x8", "pushexc_x16"]:
    for sd in ("s11", "s12"):
        C = np.load(f"{RD}/PROBE_{gname}_{sd}.cells.npz", allow_pickle=True); D = np.load(f"{RD}/PROBE_{gname}_{sd}.npz", allow_pickle=True)
        X_ = C["x_ms"].astype(float); xt = C["x_type"].astype(str); n = len(X_); K = 200
        fr = C["frames"].astype(float) * 100.0; ci = np.array([pos[int(x)] for x in C["bodyId"]])
        bf = D["body_force"].astype(float); bfw = np.array([np.nanmean(bf[a:a + K]) for a in range(0, n - K + 1, K)]); fall = np.flatnonzero(bfw > 3.0)
        cross = []
        for t in sorted(set(xt)):
            col = X_[:, xt == t].mean(1); r = np.array([col[a:a + K].mean() * 1000 for a in range(0, n - K + 1, K)])
            c60 = np.flatnonzero(r > 60); c100 = np.flatnonzero(r > 100)
            if len(c60): cross.append((c60[0] * K / 1000, c100[0] * K / 1000 if len(c100) else None, t, r.max()))
        for p in POOLS:
            m = pool[ci] == p; r = np.array([fr[a // 10:(a + K) // 10, m].mean() for a in range(0, n - K + 1, K)])
            c60 = np.flatnonzero(r > 60); c100 = np.flatnonzero(r > 100)
            if len(c60): cross.append((c60[0] * K / 1000, c100[0] * K / 1000 if len(c100) else None, "MN " + p, r.max()))
        cross.sort(key=lambda x: (x[0], x[1] if x[1] is not None else 99))
        print(f"  {gname} {sd}: fall at {fall[0] * K / 1000 if len(fall) else '-'} s; " + "; ".join(f"{t} 60@{a:.1f}" + (f"/100@{b:.1f}" if b is not None else "") + f" (max {mx:.0f})" for a, b, t, mx in cross[:14]))

# ---- 3c. intrinsic or network? the pushexc cells' rate in the first 100 ms (the DNg100 ramp has barely started, nothing upstream is up yet)
# against their mean after the warm-up; and the rate-weighted input onto the push pools from the logged sets (synapses x presynaptic Hz)
print("\n== 3c. pushexc's rate in the first 100 ms vs after the warm-up (Hz per cell, s11 / s12 mean), per sub-set")
for gname in ["base", "pushexc_x2", "pushexc_x4", "pushexc_x8", "pushexc_x16"]:
    row = []
    for nm, T in SUB.items():
        early, late = [], []
        for sd in ("s11", "s12"):
            C = np.load(f"{RD}/PROBE_{gname}_{sd}.cells.npz", allow_pickle=True); X_ = C["x_ms"].astype(float); xt = C["x_type"].astype(str); m = np.isin(xt, T)
            early.append(X_[:100, m].mean() * 1000); late.append(X_[2000:, m].mean() * 1000)
        row.append(f"{nm} {np.mean(early):6.1f} -> {np.mean(late):6.1f}")
    print(f"  {gname:12s} " + " | ".join(row))
print("\n== 3d. rate-weighted input onto the push pools (synapses x presynaptic Hz / 1000, per target MN), from the logged sets only; s11 / s12 mean")
LOGSETS = {k: SETS[k] for k in ["pushexc", "pushinh", "levinh", "release", "hold13A", "cmdinh", "subnet", "lift"]}
for p in ["depressors", "Ti extensors"]:
    tm = isMN & (pool == p); print(f"  {p}:")
    for gname in ["base", "pushexc_x2", "pushexc_x4", "pushexc_x8", "pushexc_x16"]:
        acc = {}
        for sd in ("s11", "s12"):
            C = np.load(f"{RD}/PROBE_{gname}_{sd}.cells.npz", allow_pickle=True); xh = C["x_ms"].astype(float)[2000:].mean(0) * 1000.0; xb = C["x_bodyId"].astype(np.int64)
            rate = np.zeros(N); rate[[pos[int(x)] for x in xb]] = xh
            for k, m in LOGSETS.items():
                ee = m[pre] & tm[post]; acc.setdefault(k, []).append((w[ee] * sg[pre[ee]] * rate[pre[ee]]).sum() / tm.sum() / 1000)
        print(f"    {gname:12s} " + " ".join(f"{k} {np.mean(v):+6.2f}" for k, v in acc.items()))
