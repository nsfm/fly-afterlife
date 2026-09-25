"""review_yardstick.py (docs/REVIEW_SOLVER_OBJECTIVE.md, section A): every quantity the objective scores or could score, read from saved arrays
only (no simulation), for the kinematic replay and the solver bests, side by side. READ-ONLY: writes nothing but its printout (and, with
--json, a json of the table).

    uv run python experiments/solver/review_yardstick.py [--json out.json]

the window: the replay (kin_replay.npz, 12 s) holds the clip's first frame, static, from 0.5 to 2.0 s (pitch -5.5, roll -3.3, zero speed:
the warm-up), and walks from 2.0 s. we start at 2.5 s (the first 0.5 s of replay is the jump out of the held pose) and take five whole
loops of the clip (1.873 s each: the loop cut at frame 618 of 660) = 2.5-11.865 s, so every phase of the recording is counted equally.
the solver runs: the objective's own window (2.1 s to the end, 20 s).

the lift rule is the objective's 'fine' rule (5 ms boxcar, <= 0.05 uN = off; a lift is an off run >= 10 ms). 'down' = not off.

balance, by forward kinematics of the saved joint angles (joints, deg, every 10 ms) on the same NeuroMechFly model (PITCH_ROLL_YAW, LEGS_ONLY),
placed by the saved thorax position and quaternion: the feet (tarsus5 origin) and the whole-body centre of mass in the world; the support
polygon = the convex hull of the down feet; the static margin = the signed distance from the COM's ground projection to the polygon's
nearest edge (positive inside, mm); fewer than three feet down counts as outside (margin = -distance to the segment / point).
"""
from __future__ import annotations
import os, sys, json, argparse, warnings, numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.chdir(ROOT); sys.path.insert(0, os.path.join(ROOT, "experiments")); sys.path.insert(0, os.path.join(ROOT, "experiments", "solver"))
import objective as OBJ

LEG6 = ["lf", "lm", "lh", "rf", "rm", "rh"]
TRI_A = ("lf", "rm", "lh"); TRI_B = ("rf", "lm", "rh")
LOOP_MS = 1873
REPLAY_WIN = (2500, 2500 + 5 * LOOP_MS)
SOLVER_WIN = (2100, None)
EV = "experiments/solver/runs/{r}/evals/{t}/SOLVER_{r}_{t}_body_s{s}"
RUNS = [
    ("replay", "world/body/loop/kin_replay", REPLAY_WIN),
    ("s1 g133_c02 s11", EV.format(r="s1", t="g133_c02", s=11), SOLVER_WIN),
    ("s1 g133_c02 s12", EV.format(r="s1", t="g133_c02", s=12), SOLVER_WIN),
    ("s3 g079_c00 s11", EV.format(r="s3", t="g079_c00", s=11), SOLVER_WIN),
    ("s3 g079_c00 s12", EV.format(r="s3", t="g079_c00", s=12), SOLVER_WIN),
    ("s6 g035_c05 s11", EV.format(r="s6", t="g035_c05", s=11), SOLVER_WIN),
    ("s6 g035_c05 s12", EV.format(r="s6", t="g035_c05", s=12), SOLVER_WIN),
]
REFS = [   # the pre-solver arms, for context (seed 11)
    ("puppet 5 Hz 50/25", "world/body/loop/puppet_5_sw50", SOLVER_WIN),
    ("lift x5 (row 28)", "world/body/loop/gain_free_x5", SOLVER_WIN),
    ("lift x3 + release x5 (row 30)", "world/body/loop/comp_free_l3_r5", SOLVER_WIN),
    ("connectome DNg100 (i7_x1_s11)", "world/body/loop/i7_x1_s11", SOLVER_WIN),
]


def runs(mask):
    d = np.diff(np.concatenate([[0], mask.astype(np.int8), [0]])); return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def euler(Q):
    w, x, y, z = Q.T
    yaw = np.unwrap(np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))
    pitch = np.degrees(np.arcsin(np.clip(2 * (w * y - z * x), -1, 1))); roll = np.degrees(np.arctan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y)))
    return yaw, pitch, roll


def qmat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


_FK = None
def fk_model():
    global _FK
    if _FK is None:
        warnings.filterwarnings("ignore")
        import mujoco as mj
        from flygym.compose import NeuroMechFly, KinematicPosePreset
        from flygym.anatomy import JointPreset, Skeleton, AxisOrder
        f = NeuroMechFly(); f.add_joints(Skeleton(axis_order=AxisOrder.PITCH_ROLL_YAW, joint_preset=JointPreset.LEGS_ONLY), KinematicPosePreset.NEUTRAL); m, d = f.compile()
        jadr = {mj.mj_id2name(m, mj.mjtObj.mjOBJ_JOINT, i).replace("-", "|"): int(m.jnt_qposadr[i]) for i in range(m.njnt)}
        bid = lambda n: mj.mj_name2id(m, mj.mjtObj.mjOBJ_BODY, n)
        _FK = (mj, m, d, jadr, bid("c_thorax"), [bid(f"{l}_tarsus5") for l in LEG6])
    return _FK


def feet_and_com(D, frames):
    """world xyz of the six feet and the COM at the given 10 ms frames."""
    mj, m, d, jadr, th, tar = fk_model()
    names = [str(n) for n in D["joint_names"]]; J = np.radians(D["joints"].astype(float)); P = D["thorax"].astype(float); Q = D["quat"].astype(float)
    cols = []
    for n in names:   # 'c_thorax->lf_coxa:pitch' -> 'c_thorax|lf_coxa|pitch'
        a, rest = n.split("->"); b, ax = rest.split(":"); cols.append(jadr[f"{a}|{b}|{ax}"])
    cols = np.array(cols); mass = m.body_mass; M = mass.sum()
    feet = np.zeros((len(frames), 6, 3)); com = np.zeros((len(frames), 3))
    for i, f in enumerate(frames):
        d.qpos[:] = 0; d.qpos[cols] = J[f]; mj.mj_kinematics(m, d)
        R0 = d.xmat[th].reshape(3, 3); p0 = d.xpos[th].copy(); Rw = qmat(Q[f * 10]) @ R0.T; pw = P[f * 10]
        feet[i] = (Rw @ (d.xpos[tar] - p0).T).T + pw
        c = (mass[:, None] * d.xipos).sum(0) / M; com[i] = Rw @ (c - p0) + pw
    return feet, com


def cross2(a, b):
    return float(a[0] * b[1] - a[1] * b[0])


def hull(pts):
    pts = sorted(map(tuple, pts))
    if len(pts) < 3: return np.array(pts)
    def half(ps):
        h = []
        for p in ps:
            while len(h) >= 2 and cross2(np.subtract(h[-1], h[-2]), np.subtract(p, h[-2])) <= 0: h.pop()
            h.append(p)
        return h
    lo = half(pts); up = half(pts[::-1]); return np.array(lo[:-1] + up[:-1])


def seg_dist(p, a, b):
    ab = b - a; t = np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-12), 0, 1); return float(np.linalg.norm(p - (a + t * ab)))


def margin(p, pts):
    if len(pts) == 0: return np.nan
    if len(pts) == 1: return -float(np.linalg.norm(p - pts[0]))
    if len(pts) == 2: return -seg_dist(p, pts[0], pts[1])
    H = hull(pts)
    if len(H) < 3: return -min(seg_dist(p, H[i], H[(i + 1) % len(H)]) for i in range(len(H)))
    inside = all(cross2(H[(i + 1) % len(H)] - H[i], p - H[i]) >= 0 for i in range(len(H)))
    dmin = min(seg_dist(p, H[i], H[(i + 1) % len(H)]) for i in range(len(H)))
    return dmin if inside else -dmin


def phase_stats(onA, onB, maxgap=400):
    """B's onsets in A's cycles (consecutive A onsets <= maxgap ms apart): circular mean phase (0-1), vector strength R, n."""
    ph = []
    for i in range(len(onA) - 1):
        a0, a1 = onA[i], onA[i + 1]
        if a1 - a0 > maxgap: continue
        for b in onB[(onB >= a0) & (onB < a1)]: ph.append((b - a0) / (a1 - a0))
    if len(ph) < 5: return dict(phase=np.nan, R=np.nan, n=len(ph))
    z = np.exp(2j * np.pi * np.array(ph)).mean(); return dict(phase=float((np.angle(z) / (2 * np.pi)) % 1.0), R=float(abs(z)), n=len(ph))


def measure(prefix, win):
    D = np.load(prefix + ".npz", allow_pickle=True); n = len(D["tarsal_force"]); t0, t1 = win[0], (win[1] or n)
    FT = D["tarsal_force"].astype(float); sm = np.stack([np.convolve(FT[:, i], np.ones(5) / 5, "same") for i in range(6)], 1)
    off = sm <= 0.05; down = ~off; secs = (t1 - t0) / 1000.0
    R = dict(window_s=[t0 / 1000, t1 / 1000])
    on = {}; sw = {}
    for i, l in enumerate(LEG6):
        rr = [(a, b) for a, b in runs(off[:, i]) if b - a >= 10 and t0 <= a < t1]; on[l] = np.array([a for a, b in rr]); sw[l] = [b - a for a, b in rr]
    R["off_frac"] = {l: float(off[t0:t1, i].mean()) for i, l in enumerate(LEG6)}
    R["lift_hz"] = {l: len(on[l]) / secs for l in LEG6}
    R["swing_ms"] = {l: float(np.median(sw[l])) if sw[l] else np.nan for l in LEG6}
    # phases: contralateral, ipsilateral, within-tripod
    pairs = [("lf", "rf"), ("lm", "rm"), ("lh", "rh"), ("lf", "lm"), ("lm", "lh"), ("rf", "rm"), ("rm", "rh"), ("lf", "rm"), ("rm", "lh"), ("rf", "lm"), ("lm", "rh")]
    R["phase"] = {}
    for a, b in pairs:
        ps = phase_stats(on[a], on[b]); ia, ib = LEG6.index(a), LEG6.index(b); oa, ob = off[t0:t1, ia], off[t0:t1, ib]
        ind = oa.mean() * ob.mean(); ps["both_off_ratio"] = float((oa & ob).mean() / ind) if ind > 0 else np.nan; R["phase"][f"{a}-{b}"] = ps
    nd = down[t0:t1].sum(1); R["feet_down_mean"] = float(nd.mean()); R["feet_down_hist"] = [float((nd == k).mean()) for k in range(7)]
    R["frac_lt3_down"] = float((nd < 3).mean())
    tA = down[t0:t1][:, [LEG6.index(l) for l in TRI_A]].all(1); tB = down[t0:t1][:, [LEG6.index(l) for l in TRI_B]].all(1)
    R["frac_a_tripod_down"] = float((tA | tB).mean())
    exA = tA & off[t0:t1][:, [LEG6.index(l) for l in TRI_B]].all(1); exB = tB & off[t0:t1][:, [LEG6.index(l) for l in TRI_A]].all(1)
    R["frac_exact_tripod"] = float((exA | exB).mean())
    # the body
    P = D["thorax"].astype(float); yaw, pitch, roll = euler(D["quat"].astype(float))
    dP = np.diff(P[t0:t1, :2], axis=0) * 1000; h = np.stack([np.cos(yaw[t0 + 1:t1]), np.sin(yaw[t0 + 1:t1])], 1)
    R["speed_fwd"] = float((dP * h).sum(1).mean()); R["speed_abs"] = float(np.linalg.norm(dP, axis=1).mean())
    path = np.linalg.norm(np.diff(P[t0:t1:10, :2], axis=0), axis=1).sum(); R["straightness"] = float(np.linalg.norm(P[t1 - 1, :2] - P[t0, :2]) / max(path, 1e-9))
    R["yaw_rate_mean"] = float(np.degrees(yaw[t1 - 1] - yaw[t0]) / secs)
    R["z_mean"] = float(P[t0:t1, 2].mean()); R["z_sd"] = float(P[t0:t1, 2].std()); R["z_p5"] = float(np.percentile(P[t0:t1, 2], 5))
    R["pitch_mean"] = float(pitch[t0:t1].mean()); R["pitch_sd"] = float(pitch[t0:t1].std()); R["roll_mean"] = float(roll[t0:t1].mean()); R["roll_sd"] = float(roll[t0:t1].std())
    # loads
    W = 10.05; tot = FT[t0:t1].sum(1)
    R["feet_frac"] = float(tot.mean() / W); R["other_frac"] = float(np.nanmean(D["other_leg_force"][t0:t1].sum(1)) / W); R["body_frac"] = float(np.nanmean(D["body_force"][t0:t1]) / W)
    share = FT[t0:t1].mean(0) / max(tot.mean(), 1e-9); R["load_share"] = {l: float(share[i]) for i, l in enumerate(LEG6)}
    # load-share variability: per 100 ms window, each leg's share; the sd across windows, and the max share over windows
    nb = (t1 - t0) // 100; blk = FT[t0:t0 + nb * 100].reshape(nb, 100, 6).mean(1); bs = blk / np.maximum(blk.sum(1, keepdims=True), 1e-9)
    R["load_share_sd100"] = {l: float(bs[:, i].std()) for i, l in enumerate(LEG6)}
    R["load_max_leg_p95"] = float(np.percentile(bs.max(1), 95))
    R["load_left"] = float(share[:3].sum()); R["load_front_mid_hind"] = [float(share[[0, 3]].sum()), float(share[[1, 4]].sum()), float(share[[2, 5]].sum())]
    # joints
    names = [str(x) for x in D["joint_names"]]; J = D["joints"].astype(float)[t0 // 10:t1 // 10]
    rng = lambda c: float(np.percentile(J[:, names.index(c)], 95) - np.percentile(J[:, names.index(c)], 5))
    R["joint_range"] = {l: dict(coxa_pitch=rng(f"c_thorax->{l}_coxa:pitch"), coxa_roll=rng(f"c_thorax->{l}_coxa:roll"), femur=rng(f"{l}_coxa->{l}_trochanterfemur:pitch"),
                                tibia=rng(f"{l}_trochanterfemur->{l}_tibia:pitch")) for l in LEG6}
    # balance by forward kinematics
    frames = np.arange(t0 // 10, t1 // 10)
    frames = frames[frames * 10 < n]
    feet, com = feet_and_com(D, frames); mg = []; fz_dn, fz_up = [], []
    for i, f in enumerate(frames):
        dn = down[f * 10]; mg.append(margin(com[i, :2], feet[i, dn, :2]))
        fz_dn += list(feet[i, dn, 2]); fz_up += list(feet[i, ~dn, 2])
    mg = np.array(mg)
    R["com_inside"] = float(np.nanmean(mg > 0)); R["margin_med"] = float(np.nanmedian(mg)); R["margin_p10"] = float(np.nanpercentile(mg, 10))
    R["com_height"] = float(com[:, 2].mean()); R["fk_foot_z_down"] = float(np.median(fz_dn)) if fz_dn else np.nan; R["fk_foot_z_up"] = float(np.median(fz_up)) if fz_up else np.nan
    # the COM ahead of / behind the feet's centroid (body frame x), a pitch-balance read
    yw = yaw[frames * 10]; cen = feet[:, :, :2].mean(1); dx = com[:, :2] - cen
    R["com_ahead_of_feet_mm"] = float(np.mean(dx[:, 0] * np.cos(yw) + dx[:, 1] * np.sin(yw)))
    R["com_left_of_feet_mm"] = float(np.mean(-dx[:, 0] * np.sin(yw) + dx[:, 1] * np.cos(yw)))
    return R


def objective_rows(prefix):
    try: r = OBJ.read_body(prefix, "fine")
    except Exception as e: return {"error": str(e)}
    out = {}
    for v in ("v1", "v2", "v3"):
        s = OBJ.score(r, v); out[v] = {k: (round(x, 3) if isinstance(x, float) else x) for k, x in s.items()}
    return out


def fmt(x, p=2):
    return "nan" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{p}f}"


def kept():
    """every kept candidate (both seeds) of s1, s3, s6: the balance reads against each other and against the objective's terms."""
    import glob
    rows = []
    for f in sorted(glob.glob("experiments/solver/runs/s[136]/evals/*/SOLVER_*_body_s1[12].npz")):
        pre = f[:-4]; R = measure(pre, SOLVER_WIN); r = OBJ.read_body(pre, "fine")
        rows.append(dict(name=os.path.basename(pre), lt3=R["frac_lt3_down"], inside=R["com_inside"], m10=R["margin_p10"], wob=max(R["pitch_sd"], R["roll_sd"]), other=R["other_frac"],
                         z=R["z_mean"], v=R["speed_fwd"], tib=float(np.mean([R["joint_range"][l]["tibia"] for l in LEG6])), step=OBJ.score(r, "v1")["step"]))
    keys = ["lt3", "inside", "m10", "wob", "other", "z", "v", "tib", "step"]
    A = np.array([[r[k] for k in keys] for r in rows])
    rk = np.argsort(np.argsort(A, 0), 0).astype(float); C = np.corrcoef(rk.T)
    print(f"{len(rows)} kept runs; spearman among the reads:"); print("        " + " ".join(f"{k:>7s}" for k in keys))
    for i, k in enumerate(keys): print(f"{k:>7s} " + " ".join(f"{C[i, j]:+7.2f}" for j in range(len(keys))))
    for run in ("s1", "s3", "s6"):
        sub = A[[r["name"].startswith(f"SOLVER_{run}_") for r in rows]]
        print(f"{run}: median " + " ".join(f"{k} {np.median(sub[:, i]):.3f}" for i, k in enumerate(keys)) + "; range lt3 " + f"{sub[:, 0].min():.3f}-{sub[:, 0].max():.3f}, inside {sub[:, 1].min():.2f}-{sub[:, 1].max():.2f}, tibia {sub[:, 7].min():.0f}-{sub[:, 7].max():.0f}")
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--json", default=""); ap.add_argument("--refs", action="store_true"); ap.add_argument("--kept", action="store_true"); a = ap.parse_args()
    if a.kept: kept(); return
    todo = RUNS + (REFS if a.refs else [])
    res = {}
    for name, pre, win in todo:
        if not os.path.exists(pre + ".npz"): print("missing", pre); continue
        R = measure(pre, win); R["objective"] = objective_rows(pre); res[name] = R
    names = list(res)
    col = lambda f: " | ".join(f(res[k]) for k in names)
    print("| read | " + " | ".join(names) + " |"); print("|---" * (len(names) + 1) + "|")
    row = lambda lab, f: print(f"| {lab} | " + col(f) + " |")
    row("window, s", lambda R: f"{R['window_s'][0]:.1f}-{R['window_s'][1]:.2f}")
    for l in LEG6: row(f"off frac {l}", lambda R, l=l: fmt(R["off_frac"][l]))
    for l in LEG6: row(f"lift Hz {l}", lambda R, l=l: fmt(R["lift_hz"][l], 1))
    for l in LEG6: row(f"swing ms {l}", lambda R, l=l: fmt(R["swing_ms"][l], 0))
    for pk in res[names[0]]["phase"]:
        row(f"phase {pk} (mean / R / both-off ratio)", lambda R, pk=pk: f"{fmt(R['phase'][pk]['phase'])} / {fmt(R['phase'][pk]['R'])} / {fmt(R['phase'][pk]['both_off_ratio'])}")
    row("feet down, mean", lambda R: fmt(R["feet_down_mean"])); row("time with < 3 feet down", lambda R: fmt(R["frac_lt3_down"], 3))
    row("feet-down histogram 0..6", lambda R: " ".join(f"{x:.2f}" for x in R["feet_down_hist"]))
    row("time with a full tripod down", lambda R: fmt(R["frac_a_tripod_down"])); row("time in an exact tripod", lambda R: fmt(R["frac_exact_tripod"]))
    for k in ("speed_fwd", "speed_abs", "straightness", "yaw_rate_mean", "z_mean", "z_sd", "z_p5", "pitch_mean", "pitch_sd", "roll_mean", "roll_sd", "feet_frac", "other_frac", "body_frac",
              "load_left", "load_max_leg_p95", "com_inside", "margin_med", "margin_p10", "com_height", "com_ahead_of_feet_mm", "com_left_of_feet_mm", "fk_foot_z_down", "fk_foot_z_up"):
        row(k, lambda R, k=k: fmt(R[k], 3))
    row("load front / mid / hind", lambda R: " / ".join(fmt(x) for x in R["load_front_mid_hind"]))
    for l in LEG6: row(f"load share {l} (sd over 100 ms)", lambda R, l=l: f"{fmt(R['load_share'][l])} ({fmt(R['load_share_sd100'][l])})")
    for j in ("coxa_pitch", "coxa_roll", "femur", "tibia"):
        row(f"{j} p5-p95 range, deg (lf lm lh rf rm rh)", lambda R, j=j: " ".join(f"{R['joint_range'][l][j]:.0f}" for l in LEG6))
    for v in ("v1", "v2", "v3"):
        row(f"objective {v} total (stand/step/stance/coord/prog; pens mn/wob/body)", lambda R, v=v: (lambda s: f"{s['total']:.3f} ({s['stand']:.2f}/{s['step']:.2f}/{s['stance']:.2f}/{s['coord']:.2f}/{s['prog']:.2f}; {s['pen_mn']:.2f}/{s['pen_wobble']:.2f}/{s['pen_body']:.2f})")(R["objective"][v]) if v in R["objective"] else "err")
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1, default=float); print("wrote", a.json)


if __name__ == "__main__":
    main()
