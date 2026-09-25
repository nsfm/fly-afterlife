"""the solver's objective (docs/SOLVER.md, "the objective"): read a body run's saved arrays with the readers' own rules and score them.
every rule below is the reader's (experiments/leg_pairs.py for lifts and pairs, the puppet reader for speed, body_loop.py's standing
line); the targets are the kinematic replay's and the puppet's numbers; the weights are ours and stated here and in the doc.

score = (W_STAND stand + W_STEP step + W_COORD coord + W_PROG prog) x (1 - min(0.9, P_BODY [body on the floor] + P_MN x fraction + P_TYPE x n)),
or x FALL_FACTOR instead if he falls. in [0, 1], higher is better; the prefilter's rejects score below 0 (run.py).
"""
from __future__ import annotations
import os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))   # experiments/, for leg_pairs
import leg_pairs as LP

# ---- weights and targets (the doc copies this block)
W_STAND, W_STEP, W_COORD, W_PROG = 0.20, 0.25, 0.30, 0.25   # sum 1
STAND_FULL = 10.05          # uN: his weight, all of it on the tarsi = 1
BODY_TOUCH = 1.0            # uN of mean body (thorax / abdomen / head) floor reaction after the warm-up: above it, P_BODY
P_BODY = 0.50               # the hard penalty for the body on the floor (a factor: half the score gone)
BODY_FALL = 3.0             # uN: above it he has fallen; the whole score x FALL_FACTOR
FALL_FACTOR = 0.02
LIFT_BAND = (5.0, 11.0)     # Hz per leg: the puppet's 5 Hz to the replay's 11 Hz; full credit inside
LIFT_SOFT, LIFT_ZERO = 15.0, 20.0   # 11-15 Hz ramps 1 -> 0.5, 15-20 ramps 0.5 -> 0; below 5 Hz credit is rate / 5 (0 lifts = 0)
BOTH_OFF_GOOD, BOTH_OFF_ZERO = 0.5, 1.0   # both-off / independence: <= 0.5 full, >= 1 (independence) none, linear between
ANTI_GOOD, ANTI_ZERO = 0.75, 0.5          # antiphase share: >= 0.75 full, <= 0.5 (chance) none; x min(1, n / ANTI_N)
ANTI_N = 20
PAIR_LIFTS = 40             # a pair's two credits x min(1, the pair's fewer lifts / 40): rare lifts make both-off and phase noise (40 in 17.9 s ~ 2.2 Hz)
SPEED_CAP = 2.0             # mm/s along heading: credit speed / 2, capped at 1 (the puppet walks 1.6, the replay 10.4)
MN_RANGE = (0.5, 60.0)      # Hz per leg motor neuron, mean after the warm-up
P_MN = 0.20                 # x the fraction of leg MNs outside MN_RANGE
TYPE_MAX = 200.0            # Hz per cell, any logged type (the leg MN types and the gained interneuron types)
P_TYPE, P_TYPE_CAP = 0.10, 0.30   # per type above TYPE_MAX, capped
PAIRS = (("lm-rm", 1, 4), ("lf-rf", 0, 3))
# the lift rule. 'standard' = leg_pairs.py's (smoothed 21 ms, <= 0.05 uN for >= 50 ms), the brief's and the default. 'fine' = the replay reader's
# (kin_read.py: 5 ms, >= 10 ms), which sees an 11 Hz swing of ~40 ms; the standard rule does not (the replay scores 0-2 lifts/s under it).
LIFT_RULES = {"standard": (21, 50), "fine": (5, 10)}
LEG6 = LP.LEG6; W = 2000; T0 = LP.T0


def _yaw(Q):
    w, x, y, z = Q.T; return np.arctan2(2 * (w * z + x * y), 1 - 2 * (y ** 2 + z ** 2))


def lifts(ft, rule="standard"):
    """leg_pairs.lifts with the rule's smoothing and minimum run; 'standard' is leg_pairs.lifts exactly."""
    if rule == "standard": return LP.lifts(ft)
    w, mn = LIFT_RULES[rule]; sm = np.convolve(ft, np.ones(w) / w, "same"); off = sm <= 0.05
    return np.array([a for a, b in LP.runs(off) if b - a >= mn and a >= T0], np.int64), off


def read_body(prefix: str, rule: str = "standard") -> dict:
    """every read the score uses, from <prefix>.npz and <prefix>.cells.npz (body_loop.py's saved arrays)."""
    D = np.load(prefix + ".npz", allow_pickle=True); C = np.load(prefix + ".cells.npz", allow_pickle=True)
    FT = D["tarsal_force"].astype(float); n = len(FT); secs = (n - T0) / 1000.0
    R = dict(lift_rule=rule, feet=float(FT[W:].sum(1).mean()), other=float(np.nanmean(D["other_leg_force"][W:].sum(1))), body=float(np.nanmean(D["body_force"][W:])))
    R["body_p95"] = float(np.nanpercentile(D["body_force"][W:], 95))
    on, off = {}, {}
    for i, l in enumerate(LEG6): on[l], off[l] = lifts(FT[:, i], rule)
    R["lifts"] = {l: int(len(on[l])) for l in LEG6}; R["lift_hz"] = {l: len(on[l]) / secs for l in LEG6}
    R["off_frac"] = {l: float(off[l][T0:].mean()) for l in LEG6}
    for name, a, b in PAIRS:
        la, lb = LEG6[a], LEG6[b]; p = LP.pair(on[la], on[lb], off[la], off[lb], n)
        R[name] = dict(both=p["both"], ind=p["ind"], ratio=p["ratio"], anti=p["anti"], n=p["n"], few=bool(p["few"]))
    P = D["thorax"].astype(float); ya = _yaw(D["quat"].astype(float)); dP = np.diff(P[W:, :2], axis=0) * 1000; h = np.stack([np.cos(ya[W + 1:]), np.sin(ya[W + 1:])], 1)
    R["speed_fwd"] = float((dP * h).sum(1).mean()); R["speed_abs"] = float(np.linalg.norm(dP, axis=1).mean()); R["thorax_z"] = float(P[W:, 2].mean())
    qw, qx, qy, qz = D["quat"].astype(float)[W:].T   # v2: the thorax's rocking. pitch / roll sd after the warm-up (the replay's real steps: 2.2 / 2.5 deg; the hop: 6 / 33; the s1 plateau: 15 / 22)
    R["pitch_mean"] = float(np.degrees(np.arcsin(np.clip(2 * (qw * qy - qz * qx), -1, 1))).mean()); R["roll_mean"] = float(np.degrees(np.arctan2(2 * (qw * qx + qy * qz), 1 - 2 * (qx ** 2 + qy ** 2))).mean())   # v5: the lean (the replay -0.6 / -0.3; the push probe +37 in pitch)
    R["pitch_sd"] = float(np.degrees(np.arcsin(np.clip(2 * (qw * qy - qz * qx), -1, 1))).std()); R["roll_sd"] = float(np.degrees(np.arctan2(2 * (qw * qx + qy * qz), 1 - 2 * (qx ** 2 + qy ** 2))).std())
    hz = C["frames"].astype(float)[W // 10:].mean(0) * 100.0; ty = C["type"].astype(str)
    R["mn_mean_hz"] = float(hz.mean()); R["mn_out_frac"] = float(((hz < MN_RANGE[0]) | (hz > MN_RANGE[1])).mean())
    R["mn_below"] = int((hz < MN_RANGE[0]).sum()); R["mn_above"] = int((hz > MN_RANGE[1]).sum()); R["mn_n"] = int(len(hz))
    R["mn_above_frac"] = float((hz > MN_RANGE[1]).mean()) if len(hz) else float("nan")   # v4: the runaway half of the MN penalty only
    R["feet_share"] = R["feet"] / max(R["feet"] + R["other"] + R["body"], 1e-9)   # v4 (the review of 09-24): the weight on the tarsi as a share of the whole ground reaction; the replay 0.99, the solver bests 0.59-0.68 (kneeling on femora and tibiae)
    types = {t: float(hz[ty == t].mean()) for t in sorted(set(ty))}
    if "x_ms" in C.files and C["x_ms"].size:
        xh = C["x_ms"].astype(float)[W:].mean(0) * 1000.0; xt = C["x_type"].astype(str)
        for t in sorted(set(xt)): types[t] = float(xh[xt == t].mean())
    R["type_hz"] = types; R["types_over"] = sorted(t for t, v in types.items() if v > TYPE_MAX)
    return R


def _ramp(x, zero, full):   # 0 at zero, 1 at full, linear, clipped; works for either direction
    if not np.isfinite(x): return 0.0
    return float(np.clip((x - zero) / (full - zero), 0.0, 1.0))


def lift_credit(r: float) -> float:
    if r < LIFT_BAND[0]: return r / LIFT_BAND[0]
    if r <= LIFT_BAND[1]: return 1.0
    if r <= LIFT_SOFT: return 1.0 - 0.5 * (r - LIFT_BAND[1]) / (LIFT_SOFT - LIFT_BAND[1])
    return max(0.0, 0.5 - 0.5 * (r - LIFT_SOFT) / (LIFT_ZERO - LIFT_SOFT))


# v2 (09-23, nate on the 0.57 clip: "the middle legs are pinned up in the air"): a per-leg STANCE term. a stepping leg is off the ground
# 20-45 % of the time (the kinematic replay's swing fractions 0.32-0.42); a planted leg (off < 5 %) and a pinned one (off > 70 %) both
# earn nothing, so holding a leg in the air stops being free. v2 weights: stand 0.10, step 0.20, coord 0.30, prog 0.20, stance 0.20.
STANCE_ZERO_LO, STANCE_FULL_LO, STANCE_FULL_HI, STANCE_ZERO_HI = 0.05, 0.20, 0.45, 0.70
W2 = dict(stand=0.10, step=0.20, coord=0.30, prog=0.20, stance=0.20)
WOBBLE_FREE, WOBBLE_FULL, P_WOBBLE = 7.0, 25.0, 0.30
# v4 (09-24 20:50, docs/REVIEW_SOLVER_OBJECTIVE.md): support as a multiplier on every positive term (an additive support term is won by
# standing still; a multiplier pays for support only in proportion to what the legs do); the stance band from the replay's own read
# (its legs are off the ground 0.09-0.49 of the time); wobble tightened (free to 5 deg, full at 15); the MN penalty's silent half dropped
# (69-84 % of leg MNs are silent everywhere, the file's weights included); stand merged into M.
SUPPORT_LO, SUPPORT_HI, M_FLOOR = 0.50, 0.95, 0.5
STANCE4 = (0.03, 0.10, 0.55, 0.75)
WOBBLE4_FREE, WOBBLE4_FULL = 5.0, 15.0
W4 = dict(step=0.25, stance=0.25, coord=0.20, prog=0.30)
LEAN_FREE, LEAN_FULL, P_LEAN = 10.0, 30.0, 0.30   # v5 (09-24 21:05, nate on the probe's clip: leaning forward heavily): a penalty on max(|pitch mean|, |roll mean|); v4 scored the rocking and not the lean, and pushexc x4 stands at +37 deg for free
def stance_credit4(off_frac: float) -> float:
    z0, f0, f1, z1 = STANCE4
    if off_frac <= z0 or off_frac >= z1: return 0.0
    if off_frac < f0: return (off_frac - z0) / (f0 - z0)
    if off_frac > f1: return (z1 - off_frac) / (z1 - f1)
    return 1.0
SPEED_CAP_V3 = 8.0            # v3 (09-24, nate's read of the s3 clip: the knee locked, no push): progress = speed / 8 mm/s, so the push has to be earned; v1/v2 cap at 2, where the replay's 10.4 and a 2 mm/s paddle earn the same   # v2 (nate: the thorax should stay steady): a penalty on max(pitch sd, roll sd): free to 7 deg (3x the replay), P_WOBBLE at 25
def stance_credit(off_frac: float) -> float:
    if off_frac <= STANCE_ZERO_LO or off_frac >= STANCE_ZERO_HI: return 0.0
    if off_frac < STANCE_FULL_LO: return (off_frac - STANCE_ZERO_LO) / (STANCE_FULL_LO - STANCE_ZERO_LO)
    if off_frac > STANCE_FULL_HI: return (STANCE_ZERO_HI - off_frac) / (STANCE_ZERO_HI - STANCE_FULL_HI)
    return 1.0

def score(R: dict, version: str = "v1") -> dict:
    stand = float(np.clip(R["feet"] / STAND_FULL, 0.0, 1.0))
    step = float(np.mean([lift_credit(R["lift_hz"][l]) for l in LEG6]))
    cc = []
    for name, a, b in PAIRS:
        p = R[name]
        if p["few"]: cc += [0.0, 0.0]; continue
        gate = min(1.0, min(R["lifts"][LEG6[a]], R["lifts"][LEG6[b]]) / PAIR_LIFTS)
        cc += [gate * _ramp(p["ratio"], BOTH_OFF_ZERO, BOTH_OFF_GOOD), gate * _ramp(p["anti"], ANTI_ZERO, ANTI_GOOD) * min(1.0, p["n"] / ANTI_N)]
    coord = float(np.mean(cc)); prog = float(np.clip(R["speed_fwd"] / (SPEED_CAP_V3 if version in ("v3", "v4", "v5") else SPEED_CAP), 0.0, 1.0))
    pen_body = P_BODY if R["body"] > BODY_TOUCH else 0.0
    wob = max(R.get("pitch_sd", 0.0), R.get("roll_sd", 0.0)); pen_wobble = P_WOBBLE * float(np.clip((wob - WOBBLE4_FREE) / (WOBBLE4_FULL - WOBBLE4_FREE), 0.0, 1.0)) if version in ("v4", "v5") else P_WOBBLE * float(np.clip((wob - WOBBLE_FREE) / (WOBBLE_FULL - WOBBLE_FREE), 0.0, 1.0)) if version in ("v2", "v3") else 0.0
    mnf = R.get("mn_above_frac", float("nan")) if version in ("v4", "v5") else R["mn_out_frac"]
    lean = max(abs(R.get("pitch_mean", 0.0)), abs(R.get("roll_mean", 0.0))); pen_lean = P_LEAN * float(np.clip((lean - LEAN_FREE) / (LEAN_FULL - LEAN_FREE), 0.0, 1.0)) if version == "v5" else 0.0
    pen_mn = P_MN * mnf if np.isfinite(mnf) else 0.0;   # (a run with no MN log, the replay: no penalty, not the cap)
    pen_type = min(P_TYPE_CAP, P_TYPE * len(R["types_over"]))
    stance = float(np.mean([(stance_credit4 if version in ("v4", "v5") else stance_credit)(R["off_frac"][l]) for l in LEG6]))
    support = float(np.clip((R.get("feet_share", 0.0) - SUPPORT_LO) / (SUPPORT_HI - SUPPORT_LO), 0.0, 1.0)); M = M_FLOOR + (1.0 - M_FLOOR) * support
    if version in ("v4", "v5"): pos = M * (W4["step"] * step + W4["stance"] * stance + W4["coord"] * coord + W4["prog"] * prog)
    elif version in ("v2", "v3"): pos = W2["stand"] * stand + W2["step"] * step + W2["coord"] * coord + W2["prog"] * prog + W2["stance"] * stance
    else: pos = W_STAND * stand + W_STEP * step + W_COORD * coord + W_PROG * prog
    fell = R["body"] > BODY_FALL
    total = FALL_FACTOR * pos if fell else pos * (1.0 - min(0.9, pen_body + pen_mn + pen_type + pen_wobble + pen_lean))
    return dict(total=float(total), raw=float(pos), version=version, support=support, M=M, feet_share=float(R.get("feet_share", float("nan"))), stand=stand, step=step, stance=stance, coord=coord, prog=prog, pen_body=pen_body, pen_wobble=pen_wobble, pen_lean=pen_lean, lean=lean, pen_mn=pen_mn, pen_type=pen_type, fell=bool(fell))


def read_cord(prefix: str, warmup: float = 2.0, legmn_types=None) -> dict:
    """the prefilter's reads from world/cord.py's <prefix>.cells.npz (frames at 10 ms, cord_hz = every spike in the cord per frame)."""
    C = np.load(prefix + ".cells.npz", allow_pickle=True); fr = C["frames"].astype(float)[int(warmup * 100):] * 100.0; ty = C["type"].astype(str)
    mn = np.isin(ty, legmn_types) if legmn_types is not None else np.char.endswith(ty, " MN") | np.char.startswith(ty, "MN")
    hz = fr.mean(0); n_cells = int(np.load("brain_cord.npz", allow_pickle=True)["type"].shape[0])
    types = {t: float(hz[ty == t].mean()) for t in sorted(set(ty))}
    return dict(mn_mean_hz=float(hz[mn].mean()), cord_hz=float(C["cord_hz"][int(warmup * 100):].mean() * 100.0 / n_cells), type_hz=types,
                types_over=sorted(t for t, v in types.items() if v > TYPE_MAX))


def cord_verdict(R: dict, cord_runaway_hz: float) -> str:
    """'' = pass; else the reason. the brief's rule: the leg MNs' mean rate (per cell, pooled) inside MN_RANGE, and no runaway."""
    if R["mn_mean_hz"] < MN_RANGE[0]: return f"leg MN mean {R['mn_mean_hz']:.2f} Hz < {MN_RANGE[0]}"
    if R["mn_mean_hz"] > MN_RANGE[1]: return f"leg MN mean {R['mn_mean_hz']:.1f} Hz > {MN_RANGE[1]}"
    if R["cord_hz"] > cord_runaway_hz: return f"cord runaway: {R['cord_hz']:.1f} Hz/cell > {cord_runaway_hz}"
    return ""
