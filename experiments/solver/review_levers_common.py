"""review_levers_common.py (docs/REVIEW_SOLVER_LEVERS.md): the shared reads for the three review_levers_* scripts. READ-ONLY.
the graph (brain_cord.npz), the leg motor neurons by leg and pool (world/legmn.npz, the body's own role map incl. --hind-map v2's named hind
cells), the leg-local premotor cells (the interleg census's rule: >= 10 synapses onto leg MNs, >= 80 % of them on one leg), and each
premotor cell's phase: its signed drive onto its leg's swing pools (levators + promotors) minus its stance pools (depressors + remotors),
as a share of its leg-MN output."""
from __future__ import annotations
import os, sys, csv, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.chdir(ROOT); sys.path.insert(0, os.path.join(ROOT, "experiments", "solver"))
import params as PR

LEG6 = ["lf", "lm", "lh", "rf", "rm", "rh"]
b = np.load("brain_cord.npz", allow_pickle=True)
N = len(b["bodyId"]); bid = b["bodyId"].astype(np.int64); ty = b["type"].astype(str); sc = b["sc"].astype(str); side = b["side"].astype(str)
sg = b["sign"].astype(int); pre = b["pre"].astype(np.int64); post = b["post"].astype(np.int64); w = b["w"].astype(float)
pos = {int(x): i for i, x in enumerate(bid)}
wb = np.load("brain_whole.npz", allow_pickle=True)["bodyId"].astype(np.int64); lmz = np.load("world/legmn.npz")
leg = np.full(N, -1)
for g, L in (("fl", "f"), ("ml", "m"), ("hl", "h")):
    for s in "LR":
        for i in lmz[f"{g}_{s}"]: leg[pos[int(wb[i])]] = LEG6.index(s.lower() + L)
isMN = leg >= 0
POOLS = {   # the body's ROLE map (experiments/body_loop.py), --hind-map v2 names included
    "levators": ["Tr flexor MN", "Acc. tr flexor MN"],
    "depressors": ["Tr extensor MN", "Sternotrochanter MN", "MNhl01", "MNhl02"],
    "Ti extensors": ["Ti extensor MN"],
    "Ti flexors": ["Ti flexor MN", "Acc. ti flexor MN"],
    "promotors": ["Tergopleural/Pleural promotor MN", "Sternal anterior rotator MN", "MNhl62"],
    "remotors": ["Pleural remotor/abductor MN", "Sternal posterior rotator MN", "MNhl29"],
}
pool = np.array([""] * N, dtype=object)
for p, T in POOLS.items(): pool[isMN & np.isin(ty, T)] = p
SWING = isMN & np.isin(pool, ["levators", "promotors"]); STANCE = isMN & np.isin(pool, ["depressors", "remotors"])
isSens = np.char.find(sc, "sensory") >= 0

# per cell: synapses onto each leg's MNs (all), swing MNs, stance MNs
def leg_mat(mask):
    A = np.zeros((N, 6)); m = mask[post]; np.add.at(A, pre[m], w[m, None] * np.eye(6)[leg[post[m]]]); return A
toMN = leg_mat(isMN); toSW = leg_mat(SWING); toST = leg_mat(STANCE)
pm = (toMN.sum(1) >= 10) & ~isMN & ~isSens
share = np.zeros((N, 6)); share[pm] = toMN[pm] / toMN[pm].sum(1, keepdims=True)
local = pm & (share.max(1) >= 0.8); pleg = np.where(local, share.argmax(1), -1)
# a premotor cell's phase effect per leg (signed, per unit of its activity): sign x (swing - stance synapses) / its leg-MN synapses
sP = np.zeros((N, 6)); sP[pm] = sg[pm, None] * (toSW[pm] - toST[pm]) / toMN[pm].sum(1, keepdims=True)

def set_mask(entry):
    name, types, _row, _what, *pp = entry
    m = np.isin(ty, types)
    if pp:
        P = {"fl": "f", "ml": "m", "hl": "h"}[pp[0]]; m &= isMN & np.isin(leg, [LEG6.index("l" + P), LEG6.index("r" + P)])
    return m
SETS = {e[0]: set_mask(e) for e in PR.GAIN_SETS}
in_set = {}
for n, m in SETS.items():
    for i in np.flatnonzero(m): in_set.setdefault(i, []).append(n)
