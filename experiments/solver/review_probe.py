"""review_probe.py (docs/REVIEW_SOLVER_SEQUENCE.md): where the push probe's motion goes, and whether its turn is the sets' or the body's.
READ-ONLY, saved arrays only (runs/probe_push/PROBE_<tag>_s{11,12}, the replay, s6's best).

    uv run python experiments/solver/review_probe.py            # the motion, the strokes, the pools by leg
    uv run python experiments/solver/review_probe.py --sides    # the fourteen sets' cells and their motor-pool synapses by side

reads, all after 2.1 s (the replay: 2.5-11.865 s, review_yardstick's window):
- the thorax's velocity in its own frame, smoothed over 50 ms: mean forward, mean lateral (+ = left), and the sd of each (the oscillation);
  forward over |v| at 50 ms; mean yaw rate and the net turn.
- per leg, from forward kinematics of the joints (every 10 ms): the foot's fore-aft velocity in the thorax's frame while the foot is down
  (mm/s; negative = the foot sweeps back = thrust), the stroke (the foot's fore-aft range while down, p5-p95, mm), and the foot's mean
  fore-aft and lateral position (the stance's placement).
- per leg, the motor pools' mean rate per cell (the cells' frames, 10 ms): levators, depressors, Ti extensors, Ti flexors, promotors,
  remotors (the hind promotor / remotor include MNhl62 / MNhl29, as leg_pairs.py maps them).
"""
from __future__ import annotations
import os, sys, argparse, numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.chdir(ROOT); sys.path.insert(0, os.path.join(ROOT, "experiments")); sys.path.insert(0, os.path.join(ROOT, "experiments", "solver"))
import review_yardstick as RY

LEG6 = RY.LEG6
PR = "experiments/solver/runs/probe_push/PROBE_{t}_s{s}"
RUNS = [("replay", "world/body/loop/kin_replay", RY.REPLAY_WIN)]
for t in ("base", "pushexc_x2", "pushexc_x4", "pushMN_x2", "pushinh_x0.25"):
    for s in (11, 12): RUNS.append((f"{t} s{s}", PR.format(t=t, s=s), RY.SOLVER_WIN))
POOLS = {"lev": ["Tr flexor MN", "Acc. tr flexor MN"], "dep": ["Tr extensor MN", "Sternotrochanter MN"], "tiext": ["Ti extensor MN"],
         "tiflex": ["Ti flexor MN", "Acc. ti flexor MN"], "pro": ["Tergopleural/Pleural promotor MN", "Sternal anterior rotator MN"],
         "rem": ["Pleural remotor/abductor MN", "Sternal posterior rotator MN"]}
HIND_EXTRA = {"pro": ["MNhl62"], "rem": ["MNhl29"]}


def leg_of_cells(bid):
    lm = np.load("world/legmn.npz"); wb = np.load("brain_whole.npz", allow_pickle=True)["bodyId"].astype(np.int64); out = {}
    for g, L in (("fl", "f"), ("ml", "m"), ("hl", "h")):
        for s in "LR":
            for i in lm[f"{g}_{s}"]: out[int(wb[i])] = s.lower() + L
    return np.array([out.get(int(b), "") for b in bid])


def body_frame_feet(D, frames):
    mj, m, d, jadr, th, tar = RY.fk_model()
    names = [str(n) for n in D["joint_names"]]; J = np.radians(D["joints"].astype(float))
    cols = np.array([jadr["{}|{}|{}".format(n.split("->")[0], n.split("->")[1].split(":")[0], n.split(":")[1])] for n in names])
    out = np.zeros((len(frames), 6, 3))
    for i, f in enumerate(frames):
        d.qpos[:] = 0; d.qpos[cols] = J[f]; mj.mj_kinematics(m, d)
        R0 = d.xmat[th].reshape(3, 3); out[i] = (R0.T @ (d.xpos[tar] - d.xpos[th]).T).T   # thorax frame: +x forward, +y left
    return out


def motion(pre, win):
    D = np.load(pre + ".npz", allow_pickle=True); n = len(D["tarsal_force"]); t0, t1 = win[0], (win[1] or n)
    P = D["thorax"].astype(float); yaw, pitch, roll = RY.euler(D["quat"].astype(float))
    k = 50; Ps = np.stack([np.convolve(P[:, i], np.ones(k) / k, "same") for i in range(2)], 1)
    te = min(t1, n - k)   # the boxcar's 'same' edge would fake a velocity in the last k ms
    v = np.gradient(Ps, axis=0)[t0:te] * 1000; c, s = np.cos(yaw[t0:te]), np.sin(yaw[t0:te])
    vf = v[:, 0] * c + v[:, 1] * s; vl = -v[:, 0] * s + v[:, 1] * c
    R = dict(fwd=vf.mean(), lat=vl.mean(), fwd_sd=vf.std(), lat_sd=vl.std(), eff=vf.mean() / np.linalg.norm(v, axis=1).mean(),
             yaw_rate=np.degrees(yaw[t1 - 1] - yaw[t0]) / ((t1 - t0) / 1000), turn=np.degrees(yaw[t1 - 1] - yaw[t0]), roll_mean=roll[t0:t1].mean())
    FT = D["tarsal_force"].astype(float); sm = np.stack([np.convolve(FT[:, i], np.ones(5) / 5, "same") for i in range(6)], 1); down = sm > 0.05
    frames = np.arange(t0 // 10, t1 // 10); frames = frames[frames * 10 < n]
    F = body_frame_feet(D, frames); dn = down[frames * 10]
    fx = F[:, :, 0]; vx = np.gradient(fx, axis=0) * 100.0   # mm/s, 10 ms frames
    R["stance_vx"] = {l: float(vx[dn[:, i], i].mean()) if dn[:, i].any() else np.nan for i, l in enumerate(LEG6)}
    R["stroke"] = {l: float(np.percentile(fx[dn[:, i], i], 95) - np.percentile(fx[dn[:, i], i], 5)) if dn[:, i].sum() > 10 else np.nan for i, l in enumerate(LEG6)}
    R["foot_x"] = {l: float(fx[dn[:, i], i].mean()) if dn[:, i].any() else np.nan for i, l in enumerate(LEG6)}
    R["foot_y"] = {l: float(np.abs(F[dn[:, i], i, 1]).mean()) if dn[:, i].any() else np.nan for i, l in enumerate(LEG6)}
    R["load"] = {l: float(FT[t0:t1, i].mean()) for i, l in enumerate(LEG6)}
    C = np.load(pre + ".cells.npz", allow_pickle=True); R["pools"] = {}
    if C["frames"].shape[1]:
        ty = C["type"].astype(str); lg = leg_of_cells(C["bodyId"].astype(np.int64)); hz = C["frames"].astype(float)[t0 // 10:t1 // 10].mean(0) * 100
        for p, T in POOLS.items():
            R["pools"][p] = {l: float(hz[(lg == l) & np.isin(ty, T + (HIND_EXTRA.get(p, []) if l[1] == "h" else []))].mean()) if ((lg == l) & np.isin(ty, T + (HIND_EXTRA.get(p, []) if l[1] == "h" else []))).any() else np.nan for l in LEG6}
    return R


def f(x, p=2): return "nan" if not np.isfinite(x) else f"{x:.{p}f}"


def main_motion():
    res = [(name, motion(pre, win)) for name, pre, win in RUNS if os.path.exists(pre + ".npz")]
    print("| run | fwd mm/s | lateral (+ left) | fwd sd | lat sd | fwd / abs (50 ms) | yaw rate deg/s | net turn | roll mean |"); print("|---" * 10 + "|")
    for name, R in res: print(f"| {name} | {f(R['fwd'])} | {f(R['lat'])} | {f(R['fwd_sd'])} | {f(R['lat_sd'])} | {f(R['eff'])} | {f(R['yaw_rate'], 1)} | {f(R['turn'], 0)} | {f(R['roll_mean'], 1)} |")
    for key, lab, p in (("stance_vx", "foot fore-aft velocity in stance, mm/s (- = thrust)", 1), ("stroke", "stroke in stance, mm", 2), ("foot_x", "stance foot x, mm", 2), ("foot_y", "stance foot |y|, mm", 2), ("load", "tarsal load, uN", 2)):
        print(f"\n{lab} | " + " ".join(LEG6) + " | left sum - right sum")
        for name, R in res:
            a = R[key]; L = sum(a[l] for l in ("lf", "lm", "lh")); Rr = sum(a[l] for l in ("rf", "rm", "rh"))
            print(f"  {name:22s} " + " ".join(f"{f(a[l], p):>6s}" for l in LEG6) + f"   {f(L - Rr, p)}")
    print("\nmotor pools, Hz per cell, lf lm lh | rf rm rh")
    for name, R in res:
        if not R["pools"]: continue
        print(f"  {name}: " + "; ".join(f"{p} " + " ".join(f(R['pools'][p][l], 1) for l in ('lf', 'lm', 'lh')) + " | " + " ".join(f(R['pools'][p][l], 1) for l in ('rf', 'rm', 'rh')) for p in POOLS))


def main_sides():
    import params as PRM
    b = np.load("brain_cord.npz", allow_pickle=True); ty = b["type"].astype(str); side = b["side"].astype(str); sg = b["sign"].astype(int)
    pre, post, w = b["pre"], b["post"], b["w"].astype(float); bid = b["bodyId"].astype(np.int64); lg = leg_of_cells(bid)
    mnL = np.isin(lg, ["lf", "lm", "lh"]); mnR = np.isin(lg, ["rf", "rm", "rh"])
    print("| set | cells L / R / M | signed synapses onto left leg MNs / right leg MNs | L / R |"); print("|---|---|---|---|")
    for e in PRM.GAIN_SETS:
        name, types, *_r = e; m = np.isin(ty, types)
        if len(e) > 4: m &= np.isin(lg, [s + {"fl": "f", "ml": "m", "hl": "h"}[e[4]] for s in "lr"])
        src = np.isin(pre, np.flatnonzero(m)); eL = src & mnL[post]; eR = src & mnR[post]
        sL = (w[eL] * sg[pre[eL]]).sum(); sR = (w[eR] * sg[pre[eR]]).sum()
        print(f"| {name} | {(m & (side == 'L')).sum()} / {(m & (side == 'R')).sum()} / {(m & (side == 'M')).sum()} | {sL:+.0f} / {sR:+.0f} | {sL / sR if sR else float('nan'):.2f} |")
    for nm, msk in (("all leg MNs", lg != ""),):
        print(f"\nleg MNs: left {int(mnL.sum())}, right {int(mnR.sum())}; per pool and leg: " + "; ".join(
            f"{p} " + "/".join(str(int((np.isin(ty, T + (HIND_EXTRA.get(p, []) if l[1] == 'h' else [])) & (lg == l)).sum())) for l in LEG6) for p, T in POOLS.items()))


def main_lean():
    """the lean: every probe arm (both seeds), the thorax's mean pitch against the front / hind share of the tarsal load, the hind feet's
    placement and the pools that differ (hind promotors, hind and middle extensors / depressors)."""
    import glob
    rows = []
    for fn in sorted(glob.glob("experiments/solver/runs/probe_push/PROBE_*_s1[12].npz")) + ["world/body/loop/kin_replay.npz"]:
        pre = fn[:-4]; win = RY.REPLAY_WIN if "kin_replay" in pre else RY.SOLVER_WIN
        D = np.load(fn, allow_pickle=True); n = len(D["tarsal_force"]); t0, t1 = win[0], (win[1] or n)
        if D["body_force"][t0:t1].mean() > 3: continue   # fallen arms carry no stance to read
        _, pitch, roll = RY.euler(D["quat"].astype(float)); FT = D["tarsal_force"].astype(float)[t0:t1].mean(0); sh = FT / FT.sum()
        M = motion(pre, win); pl = M["pools"]
        g = lambda p, legs: float(np.nanmean([pl[p][l] for l in legs])) if pl else np.nan
        rows.append((os.path.basename(pre).replace("PROBE_", ""), float(pitch[t0:t1].mean()), float(roll[t0:t1].mean()), sh[[0, 3]].sum(), sh[[2, 5]].sum(),
                     np.mean([M["foot_x"]["lh"], M["foot_x"]["rh"]]), g("pro", ["lh", "rh"]), g("rem", ["lh", "rh"]), g("tiext", ["lm", "rm"]), g("dep", ["lh", "rh"]), g("tiext", ["lh", "rh"]), g("dep", ["lf", "rf"])))
    print("| arm | pitch mean | roll mean | front load share | hind share | hind stance foot x, mm | hind pro Hz | hind rem Hz | mid Ti ext | hind dep | hind Ti ext | front dep |")
    print("|---" * 12 + "|")
    for r in rows: print("| " + r[0] + " | " + " | ".join(f(x, 2 if i in (2, 3, 4) else 1) for i, x in enumerate(r[1:], 1)) + " |")
    A = np.array([r[1:] for r in rows if r[0] != "kin_replay"], float); rk = lambda x: np.argsort(np.argsort(x))
    for j, lab in ((2, "front share"), (3, "hind share"), (4, "hind foot x"), (5, "hind promotors"), (7, "mid Ti ext"), (8, "hind dep")):
        m = np.isfinite(A[:, j]); print(f"spearman(pitch mean, {lab}) over {m.sum()} standing probe runs: {np.corrcoef(rk(A[m, 0]), rk(A[m, j]))[0, 1]:+.2f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--sides", action="store_true"); ap.add_argument("--lean", action="store_true"); a = ap.parse_args()
    main_sides() if a.sides else main_lean() if a.lean else main_motion()
