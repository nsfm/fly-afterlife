"""review_levers.py (docs/REVIEW_SOLVER_OBJECTIVE.md, section D): what each of the fourteen gain sets reaches in the file, by direct synapse
count (brain_cord.npz: pre, post, w, and the presynaptic cell's sign). READ-ONLY. no rates: a synapse count is the wiring's share, not the
drive (the drive needs the presynaptic rate; the logged rates of the bests are quoted in the review where they exist).

    uv run python experiments/solver/review_levers.py

per set: its sign mix; its signed synapses per target cell onto each motor pool per leg pair; its share of each pool's excitatory and
inhibitory input; and its synapses onto the other sets' cells. then: each pool's input coverage by all sets together, the pools' top
excitors outside every set, and the left-right coupling pathway (ledger 26) against the sets.
"""
from __future__ import annotations
import os, sys, numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.chdir(ROOT); sys.path.insert(0, os.path.join(ROOT, "experiments", "solver"))
import params as PR

b = np.load("brain_cord.npz", allow_pickle=True)
ty = b["type"].astype(str); sg = b["sign"].astype(int); bid = b["bodyId"].astype(np.int64); pre = b["pre"]; post = b["post"]; w = b["w"].astype(float)
lm = np.load("world/legmn.npz"); wb = np.load("brain_whole.npz", allow_pickle=True)["bodyId"].astype(np.int64)
pair_of = {}
for g, P in (("fl", "f"), ("ml", "m"), ("hl", "h")):
    for s in "LR":
        for i in lm[f"{g}_{s}"]: pair_of[int(wb[i])] = P
pair = np.array([pair_of.get(int(x), "") for x in bid])
POOLS = {
    "levators": ["Tr flexor MN", "Acc. tr flexor MN"],
    "depressors": ["Tr extensor MN", "Sternotrochanter MN"],
    "Ti extensor": ["Ti extensor MN"],
    "Ti flexors": ["Ti flexor MN", "Acc. ti flexor MN"],
    "promotors": ["Tergopleural/Pleural promotor MN", "Sternal anterior rotator MN"],
    "remotors": ["Pleural remotor/abductor MN", "Sternal posterior rotator MN"],
}
# the hind legs' motor neurons under --hind-map v2 carry MNhl names for some roles; count them by the body_loop map if it is importable
try:
    sys.path.insert(0, os.path.join(ROOT, "experiments"))
    HIND = {"promotors": ["MNhl62"], "remotors": ["MNhl29"]}
except Exception:
    HIND = {}


def pool_mask(name, P):
    T = POOLS[name] + (HIND.get(name, []) if P == "h" else [])
    return np.isin(ty, T) & (pair == P)


def set_mask(entry):
    name, types, _row, _what, *pp = entry
    m = np.isin(ty, types)
    if pp: m &= pair == {"fl": "f", "ml": "m", "hl": "h"}[pp[0]]
    return m


SETS = {e[0]: set_mask(e) for e in PR.GAIN_SETS}
in_any = np.zeros(len(ty), bool)
for m in SETS.values(): in_any |= m

print("per set: sign mix (cells E / I); then per pool and leg pair: signed synapses per target cell from the set (E - I), and the set's share of the pool's E and I input\n")
pools_hdr = [f"{p}-{P}" for p in POOLS for P in "fmh"]
tot_E = {}; tot_I = {}
for p in POOLS:
    for P in "fmh":
        tm = pool_mask(p, P); e = np.isin(post, np.flatnonzero(tm)); s = sg[pre[e]]
        tot_E[(p, P)] = w[e][s > 0].sum(); tot_I[(p, P)] = w[e][s < 0].sum()
for name, m in SETS.items():
    nE = int((m & (sg > 0)).sum()); nI = int((m & (sg < 0)).sum())
    print(f"== {name}: {m.sum()} cells ({nE} E / {nI} I)")
    src = np.isin(pre, np.flatnonzero(m))
    for p in POOLS:
        row = []
        for P in "fmh":
            tm = pool_mask(p, P); nt = max(1, int(tm.sum())); e = src & np.isin(post, np.flatnonzero(tm)); s = sg[pre[e]]
            E = w[e][s > 0].sum(); I = w[e][s < 0].sum()
            if E + I == 0: row.append(f"{P}: -"); continue
            row.append(f"{P}: {(E - I) / nt:+.0f}/cell (E {E / max(tot_E[(p, P)], 1) * 100:.0f}% I {I / max(tot_I[(p, P)], 1) * 100:.0f}%)")
        print(f"   {p:12s} " + " | ".join(row))
    others = []
    for n2, m2 in SETS.items():
        if n2 == name: continue
        e = src & np.isin(post, np.flatnonzero(m2)); s = sg[pre[e]]; E = w[e][s > 0].sum(); I = w[e][s < 0].sum()
        if E + I >= 200: others.append(f"{n2} {'+' if E >= I else '-'}{max(E, I):.0f}" + (f" (mixed: E {E:.0f} I {I:.0f})" if min(E, I) > 0.2 * max(E, I) else ""))
    if others: print("   onto other sets (>= 200 synapses): " + "; ".join(others))

print("\ncoverage: each pool's excitatory / inhibitory input carried by ANY set's cells (not counting the MN sets themselves), and its top 5 excitors outside every set")
for p in POOLS:
    for P in "fmh":
        tm = pool_mask(p, P); e = np.isin(post, np.flatnonzero(tm)); s = sg[pre[e]]; ins = in_any[pre[e]]
        E_in = w[e][(s > 0) & ins].sum(); I_in = w[e][(s < 0) & ins].sum()
        te = {}
        for pp, ww, ss, ii in zip(pre[e], w[e], s, ins):
            if ss > 0 and not ii: te[ty[pp]] = te.get(ty[pp], 0) + ww
        top = sorted(te.items(), key=lambda x: -x[1])[:5]
        print(f"  {p:12s} {P}: {int(tm.sum())} MNs, E {tot_E[(p, P)]:.0f} ({E_in / max(tot_E[(p, P)], 1) * 100:.0f}% from sets), I {tot_I[(p, P)]:.0f} ({I_in / max(tot_I[(p, P)], 1) * 100:.0f}% from sets); outside: "
              + ", ".join(f"{t} {v:.0f}" for t, v in top))

print("\nthe left-right coupling pathway (ledger 26, Sapkal 2026) and the intersegmental 07B cells, against the sets")
for t in ["AN19B009", "IN19B005", "IN19A011", "IN19A012", "IN19A001", "IN19A016", "IN19B003", "IN07B001", "IN07B002", "IN19B012"]:
    m = ty == t; ins = [n for n, mm in SETS.items() if (mm & m).any()]
    src = np.isin(pre, np.flatnonzero(m)); onto = {}
    for n, mm in SETS.items():
        e = src & np.isin(post, np.flatnonzero(mm)); v = w[e].sum()
        if v >= 100: onto[n] = int(v)
    print(f"  {t}: {m.sum()} cells, sign {set(sg[m].tolist())}, in a set: {ins or 'no'}; synapses onto set cells: {onto or 'none >= 100'}")
