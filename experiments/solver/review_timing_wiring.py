"""review_timing_wiring.py (docs/REVIEW_STANCE_TIMING.md, question 2): which cord cells tie a leg's lift axis (levators / depressors) to its
fore-aft axis (promotors / remotors), with which sign. READ-ONLY, the graph and saved arrays only.

    uv run python experiments/solver/review_timing_wiring.py

per cell X (vnc_intrinsic or ascending, not a MN, not sensory) and leg:
  direct synapses onto the leg's four pools (lev, dep, pro, rem; the body's role map, review_levers_common.POOLS) and onto Ti flexors.
  the classes a cell's own sign allows (sign is per presynaptic cell, so no single cell can excite one pool and inhibit another):
    swingco   + onto lev and pro       (co-drive lift and swing forward: the right coupling)
    stanceco  + onto dep and rem       (co-drive press and sweep back: the right coupling)
    swinggate - onto lev and pro       (hold both swing pools down: a stance gate by inhibition)
    stancegate- onto dep and rem       (release both stance pools: a swing gate by inhibition)
    wrong+    + onto lev and rem, or + onto dep and pro (lift with the backward sweep: the wrong coupling)
    wrong-    - onto lev and rem, or - onto dep and pro
  score per class = min(synapses onto the two pools), summed over the cell's legs.
  and one step through the leg-local premotor layer: the within-leg transfer K = pin_lift x pout_fa (lift phase arriving at X, times X's
  signed push toward promotion over remotion), > 0 = lift -> promote (right), < 0 = lift -> remote (wrong); and the reverse transfer.
then, per candidate type: its activity where it is logged: the standing vectors (s10 best + the re-test, x_ms at 1 ms, the body's own
swing) and the listening cord (kd_ex_walk / kd_rel_walk against their deaf controls, the imposed swing), rate and the swing/stance ratio.
"""
from review_levers_common import *
import scipy.sparse as sp
rng = np.random.default_rng(0)
P4 = {"lev": "levators", "dep": "depressors", "pro": "promotors", "rem": "remotors", "tfl": "Ti flexors", "tex": "Ti extensors"}
def leg_pool_mat(pn):
    m = isMN & (pool == pn); A = np.zeros((N, 6)); e = m[post]; np.add.at(A, pre[e], w[e, None] * np.eye(6)[leg[post[e]]]); return A
S = {k: leg_pool_mat(v) for k, v in P4.items()}
cand = ((sc == "vnc_intrinsic") | (sc == "ascending_neuron")) & ~isMN & ~isSens
pos_ = sg > 0
cls = {
    "swingco":    np.where(pos_[:, None], np.minimum(S["lev"], S["pro"]), 0),
    "stanceco":   np.where(pos_[:, None], np.minimum(S["dep"], S["rem"]), 0),
    "swinggate":  np.where(~pos_[:, None], np.minimum(S["lev"], S["pro"]), 0),
    "stancegate": np.where(~pos_[:, None], np.minimum(S["dep"], S["rem"]), 0),
    "wrong+":     np.where(pos_[:, None], np.minimum(S["lev"], S["rem"]) + np.minimum(S["dep"], S["pro"]), 0),
    "wrong-":     np.where(~pos_[:, None], np.minimum(S["lev"], S["rem"]) + np.minimum(S["dep"], S["pro"]), 0),
}
# the within-leg transfer through the leg-local premotor layer
W = sp.csr_matrix((w, (pre, post)), shape=(N, N))
tot = toMN.sum(1, keepdims=True) + 1e-9
sLift = np.zeros((N, 6)); sFA = np.zeros((N, 6))
sLift[pm] = sg[pm, None] * (S["lev"][pm] - S["dep"][pm]) / tot[pm]      # a premotor cell's signed lift push per unit activity
sFA[pm] = sg[pm, None] * (S["pro"][pm] - S["rem"][pm]) / tot[pm]        # its signed promote push
tin = np.asarray(W.sum(0)).ravel()
pin_lift = (W.T @ sLift) / np.maximum(tin, 1)[:, None]; pin_fa = (W.T @ sFA) / np.maximum(tin, 1)[:, None]
pout_fa = sg[:, None] * ((S["pro"] - S["rem"]) + W @ (sFA * (sg[:, None] if False else 1)))
pout_lift = sg[:, None] * ((S["lev"] - S["dep"]) + W @ sLift)
# (W @ sFA already carries each premotor's own sign inside sFA; X's sign multiplies the whole)
K_lf = pin_lift * pout_fa; K_fl = pin_fa * pout_lift
# a null for K_lf: the premotor rows (sLift, sFA together) shuffled among premotor cells of the same leg, 100 draws
groups = [np.flatnonzero(local & (pleg == j)) for j in range(6)] + [np.flatnonzero(pm & ~local)]

types = sorted(set(ty[cand]))
rows = []
for t in types:
    m = np.flatnonzero(cand & (ty == t))
    if toMN[m].sum() + 0 < 30 and abs(K_lf[m]).sum() < 5: continue
    r = dict(t=t, n=len(m), sign="/".join(sorted({"+" if s > 0 else "-" for s in sg[m]})), L=int((side[m] == "L").sum()), R=int((side[m] == "R").sum()),
             legs={l: int(toMN[m, j].sum()) for j, l in enumerate(LEG6)}, sets=sorted({s for i in m for s in in_set.get(i, [])}),
             **{c: float(v[m].sum()) for c, v in cls.items()}, **{p: float(S[p][m].sum()) for p in P4},
             Klf=float(K_lf[m].sum()), Kfl=float(K_fl[m].sum()), Klf_leg=K_lf[m].sum(0), perleg={c: v[m].sum(0) for c, v in cls.items()})
    rows.append(r)
def show(title, key, k=15, rev=False, extra=None):
    print(f"\n== {title}")
    print(f"{'type':16s} {'n':>3s} {'sg':>3s} {'L/R':>5s} {'lev':>5s} {'dep':>5s} {'pro':>5s} {'rem':>5s} {'tfl':>5s} {'score':>6s} {'per leg lf lm lh rf rm rh':>32s} {'K lift->fa':>10s} {'K fa->lift':>10s}  sets")
    for r in sorted(rows, key=lambda r: r[key] if rev else -r[key])[:k]:
        if (r[key] <= 0 and not rev) or (rev and r[key] >= 0): continue
        pl = r["perleg"][key] if key in cls else r["Klf_leg"]
        print(f"{r['t']:16s} {r['n']:3d} {r['sign']:>3s} {r['L']:2d}/{r['R']:<2d} {r['lev']:5.0f} {r['dep']:5.0f} {r['pro']:5.0f} {r['rem']:5.0f} {r['tfl']:5.0f} {r[key]:6.0f} " + " ".join(f"{x:4.0f}" for x in pl) + f" {r['Klf']:10.1f} {r['Kfl']:10.1f}  {','.join(r['sets'])}")
for c in cls: show(f"class {c}: min(synapses onto its two pools), summed over legs", c)
show("within-leg transfer, lift -> promote (right coupling, K > 0)", "Klf")
show("within-leg transfer, lift -> remote (wrong coupling, K < 0)", "Klf", rev=True)
tots = {c: float(v[cand].sum()) for c, v in cls.items()}
print("\nwhole file, candidate cells:", {c: round(v) for c, v in tots.items()}, f"K lift->fa net {K_lf[cand].sum():.0f} (+ {K_lf[cand][K_lf[cand] > 0].sum():.0f} / - {K_lf[cand][K_lf[cand] < 0].sum():.0f})")
print("the solver's sets on these axes:")
for nm, mm in SETS.items():
    mm = mm & cand
    if mm.any(): print(f"  {nm:8s} " + " ".join(f"{c} {cls[c][mm].sum():.0f}" for c in cls) + f"  K lift->fa {K_lf[mm].sum():+.1f}")
# the MN pools' input: what share of each pool's excitation comes from each class's top types (for the sets)
np.savez("/tmp/claude-1000/-home-nate-code-fly-afterlife/3b9ae0bc-b084-4552-908f-32720c832286/scratchpad/wiring.npz", **{c: v for c, v in cls.items()}, K_lf=K_lf, K_fl=K_lf)

# ---- per type: the right and wrong couplings together, regardless of sign (sign sets the direction: + drives the pair, - holds it down)
print("\n== per type: right = min(lev,pro) + min(dep,rem), wrong = min(lev,rem) + min(dep,pro), purity = right / (right + wrong)")
right = np.minimum(S["lev"], S["pro"]) + np.minimum(S["dep"], S["rem"]); wrong = np.minimum(S["lev"], S["rem"]) + np.minimum(S["dep"], S["pro"])
RW = {}
for t in types:
    m = np.flatnonzero(cand & (ty == t)); r_, w_ = right[m].sum(), wrong[m].sum()
    RW[t] = (r_, w_)
top = sorted(RW, key=lambda t: -(RW[t][0] - RW[t][1]))[:30]
print(f"{'type':16s} {'n':>3s} {'sg':>3s} {'L/R':>5s} {'right':>6s} {'wrong':>6s} {'purity':>6s} {'lev':>5s} {'dep':>5s} {'pro':>5s} {'rem':>5s} {'K l->fa':>8s}  right per leg (lf lm lh rf rm rh)")
for t in top:
    m = np.flatnonzero(cand & (ty == t)); r_, w_ = RW[t]
    print(f"{t:16s} {len(m):3d} {'+' if sg[m[0]] > 0 else '-':>3s} {(side[m]=='L').sum():2d}/{(side[m]=='R').sum():<2d} {r_:6.0f} {w_:6.0f} {r_/(r_+w_):6.2f} {S['lev'][m].sum():5.0f} {S['dep'][m].sum():5.0f} {S['pro'][m].sum():5.0f} {S['rem'][m].sum():5.0f} {K_lf[m].sum():8.1f}  " + " ".join(f"{x:4.0f}" for x in right[m].sum(0)))
print(f"\nwhole file (candidate cells): right {right[cand].sum():.0f}, wrong {wrong[cand].sum():.0f}; excitatory right {right[cand & pos_].sum():.0f} wrong {wrong[cand & pos_].sum():.0f}; inhibitory right {right[cand & ~pos_].sum():.0f} wrong {wrong[cand & ~pos_].sum():.0f}")
# each MN pool's excitation: what share comes from 'right' partners (excitatory cells whose own co-target is the right pool) vs wrong
for p, (good, bad) in {"pro": ("lev", "dep"), "rem": ("dep", "lev"), "lev": ("pro", "rem"), "dep": ("rem", "pro")}.items():
    e = cand & pos_; tot_in = S[p][e].sum()
    g = S[p][e][(S[good][e] > S[bad][e])].sum(); b_ = S[p][e][(S[bad][e] > S[good][e])].sum()
    print(f"  {p}: excitation from interneurons {tot_in:.0f}; from cells that also excite {good} more than {bad}: {g:.0f} ({g/tot_in:.0%}); the reverse: {b_:.0f} ({b_/tot_in:.0%})")
for nm, mm in SETS.items():
    mm = mm & cand
    if mm.any(): print(f"  set {nm:8s} right {right[mm].sum():6.0f} wrong {wrong[mm].sum():6.0f} purity {right[mm].sum()/max(right[mm].sum()+wrong[mm].sum(),1):.2f}")

# ---- the proposed sets: counts, sides, legs, the share of each pool's interneuron input they carry, DNg100's input to them
PROPOSED = {
    "swing":      ["IN17A052", "IN17A061", "IN19A016", "IN08A043", "IN16B061", "IN08A036"],
    "stancegate": ["IN12B002", "IN16B014", "IN08A012", "IN16B098", "IN16B074", "IN13B033"],
    "stance":     ["IN21A017", "IN01A011", "IN01A020", "IN18B006", "INXXX032", "IN18B038", "IN12A027"],
}
dn = np.flatnonzero(ty == "DNg100"); Wd = np.zeros(N); e = np.isin(pre, dn); np.add.at(Wd, post[e], w[e])
pin_tot = {p: S[p][cand].sum() for p in P4}
print("\n== the proposed sets")
for nm, T in PROPOSED.items():
    m = cand & np.isin(ty, T); ii = np.flatnonzero(m)
    print(f"\n{nm}: {len(T)} types, {m.sum()} cells ({(sg[m] > 0).sum()} E / {(sg[m] < 0).sum()} I), soma L {(side[m]=='L').sum()} / R {(side[m]=='R').sum()} / M {(side[m]=='M').sum()};"
          f" right {right[m].sum():.0f}, wrong {wrong[m].sum():.0f} (purity {right[m].sum()/(right[m].sum()+wrong[m].sum()):.2f}); K lift->fa {K_lf[m].sum():+.1f}; from DNg100 {Wd[m].sum():.0f} syn;"
          f" already in a set: {sorted({s for i in ii for s in in_set.get(i, [])}) or 'none'}")
    print("   share of each pool's interneuron input (all legs): " + ", ".join(f"{p} {S[p][m].sum()/pin_tot[p]:.1%}" for p in P4))
    print("   right synapses per leg (lf lm lh rf rm rh): " + " ".join(f"{x:.0f}" for x in right[m].sum(0)))
    for t in T:
        mm = cand & (ty == t)
        print(f"   {t:12s} {mm.sum():2d} cells {'+' if sg[mm][0] > 0 else '-'}  L/R {(side[mm]=='L').sum()}/{(side[mm]=='R').sum()}  lev {S['lev'][mm].sum():5.0f} dep {S['dep'][mm].sum():5.0f} pro {S['pro'][mm].sum():5.0f} rem {S['rem'][mm].sum():5.0f} tfl {S['tfl'][mm].sum():5.0f}"
              f"  right {right[mm].sum():5.0f} wrong {wrong[mm].sum():4.0f}  K l->fa {K_lf[mm].sum():+6.1f}  per-leg right " + " ".join(f"{x:.0f}" for x in right[mm].sum(0)) + f"  DNg100 {Wd[mm].sum():.0f}")
for t in ["IN16B016", "IN19A008", "IN19A007", "IN09A002", "IN21A001", "INXXX464", "INXXX466"]:
    mm = cand & (ty == t)
    print(f"   (context) {t:10s} {mm.sum():2d} {'+' if sg[mm][0] > 0 else '-'} lev {S['lev'][mm].sum():5.0f} dep {S['dep'][mm].sum():5.0f} pro {S['pro'][mm].sum():5.0f} rem {S['rem'][mm].sum():5.0f} tfl {S['tfl'][mm].sum():5.0f} right {right[mm].sum():5.0f} wrong {wrong[mm].sum():5.0f} DNg100 {Wd[mm].sum():.0f}")
