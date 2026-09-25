"""the solver's parameter vector (docs/SOLVER.md, "the parameter set"): nineteen numbers (nine until 09-24 00:10; eleven with the levator gain per leg pair; fourteen with the push side's three at 20:30; sixteen at 21:17: pushexc split by target, pushinh dropped, two coordination sets; nineteen at 23:10: the stance-timing sets), each one scalar on a named set or a named knob.

CMA-ES works in a unit cube u in [0, 1]^19; decode() maps u to the physical values:
  gains     log-uniform on [0.25, 16]: g = 2 ** (-2 + 6 u), so u = 1/3 is the file's own weight (g = 1)
  pic_g     the small tibia flexors' plateau strength G (--pic smallflex:G:3:3:50), uniform on [0, 1]; the arms of record ran 0.58
  dng100_hz DNg100's rate (--walk), uniform on [30, 150] Hz; the arms of record ran 100

a gain reaches its cells through the size path, as ledger rows 28-30 did: the candidate CSV extends the base CSV (the graded tibia flexor
thresholds, ledger 5 / 17) with size = base size / g on every cell of the set, and the stack's --size-gain 1 --size-thr 1 --size-noise 1
--size-clip 20 turn that into inputs x g, threshold / g and membrane noise x g (each clipped to [1/20, 20]). so a "gain" here is the
size path's excitability, not a pure synaptic weight; the doc says so.
"""
from __future__ import annotations
import csv, os, numpy as np

BASE_CSV = "world/flex_graded.csv"

# name, cell types, ledger row(s), what it is
GAIN_SETS = [
    ("lift",     ["IN03A004", "IN17A028", "IN21A022", "IN21A010"], "28", "the lift side's swing-locked excitors"),
    ("release",  ["IN14A008", "IN13B013", "IN13B006", "IN13B004"], "30", "the hold side's swing-locked releasers (13B / 14A)"),
    ("hold13A",  ["IN13A002", "IN13A005", "IN13A003"], "31", "the hold side's 13A premotor inhibitors"),
    ("cmdinh",   ["IN12B003", "IN19A004"], "31", "the command's own inhibitors (IN19A004 onto the levators)"),
    ("levinh",   ["IN16B016", "IN19A008"], "31", "the levators' other tonic inhibitors"),
    ("subnet",   ["IN17A001", "INXXX466", "IN16B036", "IN19A007", "IN09A002", "INXXX464"], "31", "Pugliese's rhythm subnet"),
    # v2 (09-24, ledger 33): the levator gain split by leg pair. the middle pair's levators take ten times the excitation per cell the front
    # and hind pairs' do (2,274 against 190 / 330 synapses; 117 presynaptic partners against 28 / 33), so one shared gain wakes the middle
    # legs at x3 and pins them at x5 before the others move (nate's manual tuning and the s1 loophole, the same cause). the fifth field names
    # the pair (world/legmn.npz: fl / ml / hl); an entry without one takes every cell of its types.
    ("levMN_f",  ["Tr flexor MN", "Acc. tr flexor MN"], "31/33", "the front legs' levator motor neurons", "fl"),
    ("levMN_m",  ["Tr flexor MN", "Acc. tr flexor MN"], "31/33", "the middle legs' levator motor neurons", "ml"),
    ("levMN_h",  ["Tr flexor MN", "Acc. tr flexor MN"], "31/33", "the hind legs' levator motor neurons", "hl"),
    # v3 (09-24 20:30, ledger 35): the push side had no lever. none of the top eight excitors of the tibia extensors, the depressors or the
    # remotors was in a set, and the one solver cell among their inputs (IN13B006, in "release") inhibits the depressors. three sets:
    # v4 (09-24 21:17, docs/REVIEW_SOLVER_LEVERS.md, ledger 38): pushexc split by TARGET (the lineage split does not separate them): the
    # depressors' drivers and the tibia extensors'; the extensor side saturates first. pushinh dropped (it moved nothing at any gain, x0.25-16).
    ("pushdep",  ["IN20A.22A001", "IN20A.22A028", "IN19A010", "IN17A017"], "35/38", "the depressors' excitors (19 % of their excitation, 1.5 % of the tibia extensors')"),
    ("pushext",  ["IN20A.22A007", "IN20A.22A004", "IN20A.22A005", "IN20A.22A036", "IN04B031", "IN04B027", "IN12A001"], "35/38", "the tibia extensors' excitors (21 % of their excitation)"),
    ("pushMN",   ["Ti extensor MN", "Tr extensor MN", "Sternotrochanter MN", "Pleural remotor/abductor MN", "Sternal posterior rotator MN"], "35", "the push motor neurons (tibia extensors, depressors, remotors)"),
    # the coordination sets (the same review): the cells that pass one leg's swing / stance phase to another leg's motor pools with the
    # antiphase sign, ranked through the graph against a shuffle null (p < 0.005 each). coordC: the left-right pairs the objective scores;
    # coordI: same-side neighbours (the tripod's other half; no term scores it yet).
    ("coordC",   ["IN04B018", "IN07B006", "AN19B014", "AN19B004", "IN08A010", "IN08A003", "AN06B004"], "38", "left-right antiphase carriers for the middle and front pairs"),
    ("coordI",   ["IN02A003", "IN01A007", "IN01A010", "IN01A009", "IN03A001"], "38", "same-side front-middle-hind antiphase carriers"),
    # the stance-timing sets (09-24 23:10, docs/REVIEW_STANCE_TIMING.md, ledger 39): he lifts and he swings forward but nothing ties the two;
    # the wrong pairings (levators with remotors, depressors with promotors) outweigh the right ones 45,005 to 30,839 synapses. "swing"
    # pairs lift with promotion (purity 0.83), "stancegate" is the inhibitory stance gate (0.99), "stance" pairs depressors with remotors (0.93).
    ("swing",     ["IN17A052", "IN17A061", "IN19A016", "IN08A043", "IN16B061", "IN08A036"], "39", "lift-with-promotion carriers (23 excitatory / 69 inhibitory cells)"),
    ("stancegate", ["IN12B002", "IN16B014", "IN08A012", "IN16B098", "IN16B074", "IN13B033"], "39", "the inhibitory stance gate (30 cells)"),
    ("stance",    ["IN21A017", "IN01A011", "IN01A020", "IN18B006", "INXXX032", "IN18B038", "IN12A027"], "39", "depressors-with-remotors carriers (40 excitatory cells)"),
]
def _pair_ids(pair: str) -> np.ndarray:
    """the bodyIds of one leg pair's motor neurons (world/legmn.npz indexes brain_whole.npz)."""
    lm = np.load("world/legmn.npz"); wb = np.load("brain_whole.npz", allow_pickle=True)["bodyId"].astype(np.int64)
    return np.concatenate([wb[lm[f"{pair}_{s}"]] for s in "LR"])
GAIN_LO, GAIN_HI = 0.25, 16.0
NAMES = [s[0] for s in GAIN_SETS] + ["pic_g", "dng100_hz"]
DIM = len(NAMES)
LOGGED_TYPES = [t for s in GAIN_SETS for t in s[1] if not t.endswith(" MN")]   # --log-x on the body, --log-types on the cord

# the honest stack (experiments/body_loop.py) plus --walk-ramp 1, which every row 28-30 body arm ran; the per-candidate flags are added by body_flags()
BODY_STACK = ("--adhesion contact --senses v2 --size-thr 1 --size-gain 1 --size-noise 1 --size-clip 20 --syn-rev 70:-5:-5 --syn-rev-hold each "
              "--mn-force azevedo --load-from tarsi --hind-map v2 --start-pose feet --stiffness sourced --claw-labels 50flex --no-video --walk-ramp 1").split()
# the cord alone as rows 28-30 ran it (world/cord.py): the standing floor, the pinned flexion claw of a flexed standing tibia, the same size path and shunt
CORD_STACK = ("--floor standing --drive SNpp50:40 --size-thr 1 --size-gain 1 --size-noise 1 --size-clip 20 --syn-rev 70:-5:-5 --syn-rev-hold each").split()


def u_file() -> np.ndarray:
    """the file's own vector (every gain 1, G 0.58, DNg100 100 Hz) in the unit cube: the solve's start."""
    u = np.full(DIM, 1.0 / 3.0); u[NAMES.index("pic_g")] = 0.58; u[NAMES.index("dng100_hz")] = (100.0 - 30.0) / 120.0; return u


def decode(u) -> dict:
    u = np.clip(np.asarray(u, float), 0.0, 1.0); out = {}
    for i, (n, *_r) in enumerate(GAIN_SETS): out[n] = float(2.0 ** (-2.0 + 6.0 * u[i]))
    out["pic_g"] = float(u[NAMES.index("pic_g")]); out["dng100_hz"] = float(30.0 + 120.0 * u[NAMES.index("dng100_hz")])
    return out


def encode(p: dict) -> np.ndarray:
    """a params dict back into the unit cube; names the dict lacks take the file's own value, and levMN_f/m/h take a single levMN (s1's
    records) when that is what the dict has. so a run can start from another run's best vector (--start-from), across the 09-24 split."""
    u = u_file()
    for i, n in enumerate(NAMES):
        g = p.get(n, p.get("levMN") if n.startswith("levMN_") else None)
        if g is None: continue
        if n == "pic_g": u[i] = float(g)
        elif n == "dng100_hz": u[i] = (float(g) - 30.0) / 120.0
        else: u[i] = (np.log2(float(g)) + 2.0) / 6.0
    return np.clip(u, 0.0, 1.0)


def write_csv(p: dict, path: str, tag: str, brain_types=None, brain_ids=None) -> dict:
    """the base CSV with size = base / g on each set's cells. the header carries an extra, empty column named for the solver and the run
    (size.py reads bodyId and size only). returns {set: n cells touched}."""
    if brain_types is None:
        b = np.load("brain_cord.npz", allow_pickle=True); brain_types = b["type"].astype(str); brain_ids = b["bodyId"].astype(np.int64)
    scale = {}; n = {}
    for name, types, _row, _what, *pair in GAIN_SETS:
        ids = brain_ids[np.isin(brain_types, types)]
        if pair: ids = ids[np.isin(ids, _pair_ids(pair[0]))]
        n[name] = int(len(ids))
        for b_ in ids: scale[int(b_)] = scale.get(int(b_), 1.0) / p[name]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(BASE_CSV) as f, open(path, "w") as g:
        r = csv.DictReader(f); g.write(f"bodyId,size,{tag}_not_a_result\n")
        for row in r:
            b_ = int(row["bodyId"]); s = float(row["size"]) * scale.get(b_, 1.0); g.write(f"{b_},{s:.6g}\n")
    return n


def pic_flag(p: dict) -> str:
    return f"smallflex:{p['pic_g']:.4f}:3:3:50"


def body_flags(p: dict, csv_path: str, seed: int, seconds: float, out: str) -> list:
    return BODY_STACK + ["--size-from", csv_path, "--pic", pic_flag(p), "--walk", f"{p['dng100_hz']:.3f}", "--seed", str(seed), "--seconds", f"{seconds:g}",
                         "--log-x", ",".join(LOGGED_TYPES), "--out", out]


def cord_flags(p: dict, csv_path: str, seed: int, seconds: float, out: str, log_types: list) -> list:
    return CORD_STACK + ["--size-from", csv_path, "--pic", pic_flag(p), "--walk", f"{p['dng100_hz']:.3f}", "--seed", str(seed), "--seconds", f"{seconds:g}",
                         "--log-types", ",".join(log_types), "--out", out]


def describe(p: dict) -> str:
    return " ".join(f"{n} x{p[n]:.2f}" for n, *_r in GAIN_SETS) + f" | pic G {p['pic_g']:.2f} | DNg100 {p['dng100_hz']:.0f} Hz"
