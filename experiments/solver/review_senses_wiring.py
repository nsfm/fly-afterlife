"""review_senses_wiring.py (docs/PROPOSAL_SENSORY_PLAN.md, section 1): which leg sense classes reach which motor pools, and the listening
cord's phase-locked interneurons, in brain_cord.npz. READ-ONLY: no simulation, writes nothing but its printout.

    uv run python experiments/solver/review_senses_wiring.py

the classes are world/leg_senses.npz's (src/fly_afterlife/leg_senses.py), per leg; the pools are the body's role map
(review_levers_common.POOLS, --hind-map v2's named hind cells included), on the SAME leg as the sensory class.
  direct   = synapses from the class onto the pool's motor neurons (every sensory cell here is cholinergic, sign +1)
  one hop  = sum over interneurons I (not motor, not sensory) of  syn(class -> I) x sign(I) x syn(I -> pool) / out(I),
             out(I) = I's total output synapses in the file: the class's synapses onto I, weighted by the share of I's output that
             lands on the pool, signed by I. units: synapses ("effective synapses"). a count-and-sign argument, not a rate.
  swing push = (pro - rem) + (lev - dep) of direct + one hop: > 0 pushes the leg toward swing (lift and protract), < 0 toward stance.
"""
from __future__ import annotations
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review_levers_common as C          # chdirs to the repo root; the graph, legs and pools
sys.path.insert(0, "src")
from fly_afterlife.leg_senses import leg_cells
import scipy.sparse as sp

N, ty, sg, pre, post, w = C.N, C.ty, C.sg, C.pre, C.post, C.w
LEG6 = C.LEG6
LS = leg_cells(C.bid)
CLASSES = ["claw_50", "claw_51", "hook_39", "hook_41", "club", "co_unclassified", "hair_plate_45", "hair_plate_52", "campaniform", "untyped", "tactile"]
BODY = {"claw_50": "claw_e row, SNpp50: flexion past 90 deg (50flex)", "claw_51": "claw_f row, SNpp51: extension past 90 deg",
        "hook_39": "hook_f row: flexion velocity", "hook_41": "hook_e row: extension velocity", "club": "held at 0", "co_unclassified": "held at 0",
        "hair_plate_45": "hp row: coxa pitch off neutral", "hair_plate_52": "hp row: coxa pitch off neutral", "campaniform": "load row: tarsal force",
        "untyped": "load row: tarsal force", "tactile": "tact row: a seeded quarter on contact"}
PK = ["levators", "depressors", "promotors", "remotors", "Ti flexors", "Ti extensors"]
SHORT = dict(zip(PK, ["lev", "dep", "pro", "rem", "tifl", "tiex"]))

S = sg.astype(float)
A = sp.csr_matrix((w * S[pre], (pre, post)), shape=(N, N))          # signed by the presynaptic cell
Au = sp.csr_matrix((w, (pre, post)), shape=(N, N))                   # unsigned
out_tot = np.asarray(Au.sum(1)).ravel()
isIN = ~C.isMN & ~C.isSens
poolmask = {(l, p): C.isMN & (C.leg == LEG6.index(l)) & (C.pool == p) for l in LEG6 for p in PK}
# per interneuron and (leg, pool): signed share of its output onto that pool
share = {}
for k, m in poolmask.items():
    v = np.asarray(A[:, np.flatnonzero(m)].sum(1)).ravel(); s = np.zeros(N); s[isIN] = v[isIN] / np.maximum(out_tot[isIN], 1); share[k] = s


def reach(cells, l):
    x = np.zeros(N); x[cells] = 1.0
    toI = np.asarray(Au.T @ x).ravel()            # synapses from the class onto every cell
    d = {p: float(toI[poolmask[(l, p)]].sum()) for p in PK}
    h = {p: float((toI * share[(l, p)]).sum()) for p in PK}
    return d, h, toI


print("## 1. each sense class onto its own leg's pools: cells | output synapses | direct lev dep pro rem tifl tiex | one hop (effective) lev dep pro rem tifl tiex | swing push (direct + one hop)\n")
print("| class (body row) | leg | cells | out syn | direct lev / dep / pro / rem / tifl / tiex | one hop lev / dep / pro / rem / tifl / tiex | swing push |")
print("|---|---|---|---|---|---|---|")
TOT = {}
for c in CLASSES:
    for l in LEG6:
        cells = LS[l][c]
        if len(cells) == 0: print(f"| {c} | {l} | 0 | | | | |"); continue
        d, h, _ = reach(cells, l); o = float(out_tot[cells].sum())
        push = (d["promotors"] + h["promotors"] - d["remotors"] - h["remotors"]) + (d["levators"] + h["levators"] - d["depressors"] - h["depressors"])
        TOT.setdefault(c, []).append((l, len(cells), o, d, h, push))
        print(f"| {c} ({BODY[c]}) | {l} | {len(cells)} | {o:.0f} | " + " / ".join(f"{d[p]:.0f}" for p in PK) + " | " + " / ".join(f"{h[p]:+.0f}" for p in PK) + f" | {push:+.0f} |")

print("\n## 1b. summed over the six legs (direct | one hop), and the swing push per 1,000 output synapses\n")
print("| class | cells | out syn | direct lev / dep / pro / rem | one hop lev / dep / pro / rem | pro - rem (d + 1) | lev - dep (d + 1) | push per 1k out |")
print("|---|---|---|---|---|---|---|---|")
for c, rows in TOT.items():
    n = sum(r[1] for r in rows); o = sum(r[2] for r in rows)
    d = {p: sum(r[3][p] for r in rows) for p in PK}; h = {p: sum(r[4][p] for r in rows) for p in PK}
    pr = d["promotors"] + h["promotors"] - d["remotors"] - h["remotors"]; ld = d["levators"] + h["levators"] - d["depressors"] - h["depressors"]
    print(f"| {c} | {n} | {o:.0f} | " + " / ".join(f"{d[p]:.0f}" for p in PK[:4]) + " | " + " / ".join(f"{h[p]:+.0f}" for p in PK[:4]) + f" | {pr:+.0f} | {ld:+.0f} | {1000 * (pr + ld) / max(o, 1):+.1f} |")

# the top intermediates for the classes that matter to the fore-aft axis
print("\n## 1c. the largest one-hop routes onto the promotors and remotors, per class, pooled over legs (intermediate type: synapses in x signed share out, summed)\n")
for c in ["campaniform", "untyped", "hair_plate_45", "hair_plate_52", "claw_50", "claw_51", "hook_39", "hook_41", "tactile"]:
    for p in ("promotors", "remotors"):
        contrib = {}
        for l in LEG6:
            cells = LS[l][c]
            if len(cells) == 0: continue
            _, _, toI = reach(cells, l); v = toI * share[(l, p)]
            for i in np.flatnonzero(np.abs(v) > 0): contrib[ty[i]] = contrib.get(ty[i], 0.0) + v[i]
        top = sorted(contrib.items(), key=lambda kv: -abs(kv[1]))[:5]
        print(f"- {c} -> {p}: " + ", ".join(f"{t} {v:+.0f}" for t, v in top))

# the listening cord's locked interneurons (docs/SEAM.md 09-23 15:00-16:09, docs/REVIEW_STANCE_TIMING.md): their sensory input by class
LOCK = [("IN03A004", "swing"), ("IN17A028", "swing"), ("IN21A022", "swing"), ("IN21A010", "swing"), ("IN19B004", "swing"), ("IN01A007", "swing"),
        ("IN01A011", "stance 0.71 / swing"), ("IN01A025", "swing"), ("IN20A.22A044", "swing"), ("IN14A008", "swing"), ("IN13B013", "swing"), ("IN13B006", "swing"),
        ("IN13B009", "swing"), ("IN13B004", "swing"), ("IN17A052", "swing"), ("IN13A006", "swing"), ("IN19A008", "swing"), ("IN01A015", "swing (listening)"),
        ("IN13A002", "stance"), ("IN03A007", "stance"), ("IN03A024", "stance"), ("IN21A017", "stance"), ("IN13B010", "stance"), ("INXXX466", "stance"), ("IN17A001", "stance")]
print("\n## 2. the listening cord's locked types: their input from each sense class (synapses, all legs), and the sensory share of their excitatory input\n")
print("| type | lock | cells | E input syn | sensory share of E | " + " | ".join(CLASSES) + " |")
print("|---|---|---|---|---|" + "---|" * len(CLASSES))
exc_in = np.bincount(post, weights=w * (S[pre] > 0), minlength=N)
for t, lk in LOCK:
    m = ty == t
    if not m.any(): print(f"| {t} | {lk} | 0 |"); continue
    cols = []; senstot = 0.0
    for c in CLASSES:
        cells = np.concatenate([LS[l][c] for l in LEG6]); x = np.zeros(N); x[cells] = 1.0
        v = float(np.asarray(Au.T @ x).ravel()[m].sum()); cols.append(v)
    sens_all = float(Au[np.flatnonzero(C.isSens)][:, np.flatnonzero(m)].sum())
    e = float(exc_in[m].sum())
    print(f"| {t} | {lk} | {int(m.sum())} | {e:.0f} | {sens_all / max(e, 1):.2f} | " + " | ".join(f"{v:.0f}" for v in cols) + " |")

# the hind promotors: every sensory route (the pool the listening cord locks early in swing through the senses)
print("\n## 3. the promotor pools per leg: sensory input by class, direct and one hop (the pools the listening cord locks through its senses)\n")
print("| leg | pro cells | " + " | ".join(CLASSES) + " |")
print("|---|---|" + "---|" * len(CLASSES))
for l in LEG6:
    cols = []
    for c in CLASSES:
        cells = LS[l][c]
        if len(cells) == 0: cols.append("-"); continue
        d, h, _ = reach(cells, l); cols.append(f"{d['promotors']:.0f} / {h['promotors']:+.0f}")
    print(f"| {l} | {int(poolmask[(l, 'promotors')].sum())} | " + " | ".join(cols) + " |")
