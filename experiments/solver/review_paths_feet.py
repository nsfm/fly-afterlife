"""review_paths_feet.py (docs/REVIEW_STANCE_PATHS.md): the feet's paths, from saved arrays only (no simulation). READ-ONLY: writes nothing
but its printout (and, with --json, a json of the reads).

    uv run python experiments/solver/review_paths_feet.py [--json out.json]

the feet: forward kinematics of the saved joint angles (every 10 ms) on the NeuroMechFly model, reusing review_yardstick.feet_and_com
(tarsus5 origin; validated there). in the thorax's frame (the model's thorax frame is the identity at qpos 0: x forward, y left, z up) a
foot's position is a function of the joint angles alone; in the world it is placed by the saved thorax position and quaternion.

down / off: the objective's fine rule (5 ms boxcar of tarsal_force, <= 0.05 uN = off; a swing is an off run >= 10 ms). a stance is the down
stretch between two swings; its touchdown (AEP) is the first 10 ms frame at or after the swing's end, its liftoff (PEP) the last frame
before the next swing starts. only complete stances inside the window are counted.

the rigid-body fit ("odometry"): for each 10 ms step with >= 3 feet down at both ends, the down feet's thorax-frame displacements are fit
by the motion a planted foot would show under a body moving at (Vx, Vy) and yawing at w: u_i = (w y_i - Vx, -w x_i - Vy). V_pred is what the
feet say the body did if none of them slipped; the thorax's own motion (in its frame) is V_act. the fit's rms residual is the part of the
feet's motion no single planted-body motion explains (feet sliding against each other).
"""
from __future__ import annotations
import os, sys, json, argparse, numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.chdir(ROOT); sys.path.insert(0, os.path.join(ROOT, "experiments", "solver"))
import review_yardstick as Y

LEG6 = Y.LEG6
PP = "experiments/solver/runs/probe_push/PROBE_{}_s{}"
RUNS = [
    ("replay", "world/body/loop/kin_replay", Y.REPLAY_WIN),
    ("pushexc x4 s11", PP.format("pushexc_x4", 11), Y.SOLVER_WIN),
    ("pushexc x4 s12", PP.format("pushexc_x4", 12), Y.SOLVER_WIN),
    ("pushMN x2 s11", PP.format("pushMN_x2", 11), Y.SOLVER_WIN),
    ("pushMN x2 s12", PP.format("pushMN_x2", 12), Y.SOLVER_WIN),
    ("base (s6) s11", PP.format("base", 11), Y.SOLVER_WIN),
    ("base (s6) s12", PP.format("base", 12), Y.SOLVER_WIN),
    ("s1 best s11", "world/body/loop/solver_best_s1_g133_c02", Y.SOLVER_WIN),
    ("s3 best s11", "world/body/loop/solver_best_s3_g079_c00", Y.SOLVER_WIN),
    ("puppet 5 Hz", "world/body/loop/puppet_5_sw50", Y.SOLVER_WIN),
    ("tripod2 11 Hz", "world/body/loop/puppet2_11_sw50", Y.SOLVER_WIN),
]
JN = {"coxa": "c_thorax->{l}_coxa:pitch", "femur": "{l}_coxa->{l}_trochanterfemur:pitch", "tibia": "{l}_trochanterfemur->{l}_tibia:pitch"}


def coxae():
    mj, m, d, jadr, th, tar = Y.fk_model(); d.qpos[:] = 0; mj.mj_kinematics(m, d)
    return np.array([d.xpos[mj.mj_name2id(m, mj.mjtObj.mjOBJ_BODY, f"{l}_coxa")] - d.xpos[th] for l in LEG6])


def body_feet(D, frames):
    """thorax-frame foot positions (joint angles only) and world positions, per 10 ms frame."""
    feet_w, _ = Y.feet_and_com(D, frames)
    Q = D["quat"].astype(float); P = D["thorax"].astype(float)
    fb = np.zeros_like(feet_w)
    for i, f in enumerate(frames):
        R = Y.qmat(Q[f * 10]); fb[i] = (R.T @ (feet_w[i] - P[f * 10]).T).T
    return fb, feet_w


def measure(prefix, win):
    D = np.load(prefix + ".npz", allow_pickle=True); FT = D["tarsal_force"].astype(float); n = len(FT); t0, t1 = win[0], (win[1] or n)
    sm = np.stack([np.convolve(FT[:, i], np.ones(5) / 5, "same") for i in range(6)], 1); off = sm <= 0.05
    frames = np.arange(-(-t0 // 10), (t1 - 1) // 10 + 1); frames = frames[frames * 10 < n]
    fb, fw = body_feet(D, frames); f0 = frames[0]
    X = lambda fr: int(np.clip(fr - f0, 0, len(frames) - 1))   # frame number -> row
    down_fr = ~off[frames * 10]   # down at each frame's ms
    names = [str(x) for x in D["joint_names"]]; J = D["joints"].astype(float)
    Q = D["quat"].astype(float); P = D["thorax"].astype(float); yaw, _, _ = Y.euler(Q)
    cx = coxae(); R = dict(legs={})
    secs = (t1 - t0) / 1000
    dP = np.diff(P[t0:t1, :2], axis=0) * 1000; h = np.stack([np.cos(yaw[t0 + 1:t1]), np.sin(yaw[t0 + 1:t1])], 1)
    R["speed_fwd"] = float((dP * h).sum(1).mean()); R["speed_abs"] = float(np.linalg.norm(dP, axis=1).mean())
    R["speed_lat"] = float((dP * np.stack([-h[:, 1], h[:, 0]], 1)).sum(1).mean())
    R["yaw_rate"] = float(np.degrees(yaw[t1 - 1] - yaw[t0]) / secs)
    for i, l in enumerate(LEG6):
        sw = [(a, b) for a, b in Y.runs(off[:, i]) if b - a >= 10]
        st = [(sw[k][1], sw[k + 1][0]) for k in range(len(sw) - 1) if sw[k][1] >= t0 and sw[k + 1][0] <= t1 and sw[k + 1][0] - sw[k][1] >= 10]
        rows = []
        for k, (a, b) in enumerate(st):
            ia, ib = X(-(-a // 10)), X((b - 1) // 10)
            if ib <= ia: continue
            aep, pep = fb[ia, i] - cx[i], fb[ib, i] - cx[i]
            seg = slice(ia, ib + 1); wv = np.linalg.norm(np.diff(fw[seg, i, :2], axis=0), axis=1) * 100.0   # world horizontal foot speed, mm/s
            bdisp = np.linalg.norm(pep[:2] - aep[:2]); wdisp = np.linalg.norm(fw[ib, i, :2] - fw[ia, i, :2])
            jr = {j: float(J[frames[ib], names.index(JN[j].format(l=l))] - J[frames[ia], names.index(JN[j].format(l=l))]) for j in JN}
            jw = {j: float(np.ptp(J[frames[ia:ib + 1], names.index(JN[j].format(l=l))])) for j in JN}   # the within-stance range (max - min)
            nxt = st[k + 1] if k + 1 < len(st) else None
            swing = (fb[X(-(-nxt[0] // 10)), i] - cx[i] - pep) if nxt else np.full(3, np.nan)
            rows.append(dict(aep=aep, pep=pep, d=pep - aep, dur=b - a, wv=wv, bdisp=bdisp, wdisp=wdisp, jr=jr, jw=jw, swing=swing))
        L = dict(n=len(rows))
        if rows:
            A = np.array([r["aep"] for r in rows]); Pp = np.array([r["pep"] for r in rows]); d = np.array([r["d"] for r in rows]); S = np.array([r["swing"] for r in rows])
            wv = np.concatenate([r["wv"] for r in rows])
            L.update(aep_x=float(np.median(A[:, 0])), aep_y=float(np.median(A[:, 1])), pep_x=float(np.median(Pp[:, 0])), pep_y=float(np.median(Pp[:, 1])),
                     st_dx=float(np.median(d[:, 0])), st_dy=float(np.median(d[:, 1])), st_len=float(np.median(np.linalg.norm(d[:, :2], axis=1))),
                     st_back=float((d[:, 0] < 0).mean()), st_dur=float(np.median([r["dur"] for r in rows])),
                     sw_dx=float(np.nanmedian(S[:, 0])), sw_dy=float(np.nanmedian(S[:, 1])), sw_len=float(np.nanmedian(np.linalg.norm(S[:, :2], axis=1))),
                     aep_ahead=float((A[:, 0] > Pp[:, 0]).mean()),
                     slip_med=float(np.median(wv)), slip_gt2=float((wv > 2.0).mean()), slip_gt5=float((wv > 5.0).mean()),
                     w_over_b=float(np.median([r["wdisp"] / max(r["bdisp"], 1e-6) for r in rows])),
                     stance_hz=len(rows) / secs,
                     **{f"jr_{j}": float(np.median([abs(r["jr"][j]) for r in rows])) for j in JN}, **{f"jw_{j}": float(np.median([r["jw"][j] for r in rows])) for j in JN})
            # where in the fore-aft range the foot lands and lifts (percentile of the leg's thorax-frame x over the window)
            xs = fb[:, i, 0]; pct = lambda v: float((xs < v).mean())
            L["land_pct"] = float(np.median([pct(r["aep"][0] + cx[i, 0]) for r in rows])); L["lift_pct"] = float(np.median([pct(r["pep"][0] + cx[i, 0]) for r in rows]))
            L["x_range"] = float(np.percentile(xs, 95) - np.percentile(xs, 5))
        # thorax-frame x velocity of the foot while down vs off (mm/s), and the treadmill rate: mean backward sweep while down
        vx = np.diff(fb[:, i, 0]) * 100.0; dn = down_fr[:-1, i] & down_fr[1:, i]; up = ~down_fr[:-1, i] & ~down_fr[1:, i]
        L["vx_down"] = float(vx[dn].mean()) if dn.any() else np.nan; L["vx_off"] = float(vx[up].mean()) if up.any() else np.nan
        L["down_frac"] = float(down_fr[:, i].mean())
        # the useful share of the foot's fore-aft path: backward while down and forward while off count +, the reverse -, over all |vx| in those frames
        both = dn | up; L["useful"] = float((np.sum(-vx[dn]) + np.sum(vx[up])) / max(np.abs(vx[both]).sum(), 1e-9))
        L["sweep_rate"] = float(-vx[dn].sum() / 100.0 / secs)   # mm of backward stance sweep per second (thorax frame)
        L["path_rate"] = float(np.abs(vx).sum() / 100.0 / secs / 2)   # half the foot's whole fore-aft path per second: the sweep rate if every mm were phased right
        # joint ranges while down (p5-p95 over down frames)
        for j in JN:
            c = J[frames, names.index(JN[j].format(l=l))][down_fr[:, i]]
            L[f"rng_{j}"] = float(np.percentile(c, 95) - np.percentile(c, 5)) if len(c) > 10 else np.nan
        # horizontal / vertical force while loaded: the leg sensor is |F| of the whole leg net of the 1 uN pad; tarsal / other are vertical
        LF = D["leg_force"].astype(float)[t0:t1, i]; TF = FT[t0:t1, i]; FO = np.nan_to_num(D["other_leg_force"].astype(float)[t0:t1, i])
        ld = (TF > 0.3) & (LF > 0.3)
        Fh = np.sqrt(np.maximum((LF[ld] + 1) ** 2 - (TF[ld] + 1 + FO[ld]) ** 2, 0))
        L["fh_over_fz"] = float(np.median(Fh / (TF[ld] + 1 + FO[ld]))) if ld.any() else np.nan
        L["fz_mean"] = float(TF.mean())
        R["legs"][l] = L
    # rigid-body odometry
    Vp, Va, wp, wa, res = [], [], [], [], []
    for k in range(len(frames) - 1):
        dn = down_fr[k] & down_fr[k + 1]
        if dn.sum() < 3: continue
        b0 = fb[k, dn, :2]; u = (fb[k + 1, dn, :2] - b0) * 100.0   # mm/s in the thorax frame
        A = np.zeros((2 * dn.sum(), 3)); y = u.reshape(-1)
        A[0::2, 0] = -1; A[0::2, 2] = b0[:, 1]; A[1::2, 1] = -1; A[1::2, 2] = -b0[:, 0]
        sol, *_ = np.linalg.lstsq(A, y, rcond=None); Vp.append(sol[:2]); wp.append(np.degrees(sol[2])); res.append(np.sqrt(np.mean((A @ sol - y) ** 2)))
        f = frames[k]; Rm = Y.qmat(Q[f * 10]); v = Rm.T @ ((P[f * 10 + 10] - P[f * 10]) * 100.0); Va.append(v[:2]); wa.append(np.degrees(yaw[f * 10 + 10] - yaw[f * 10]) * 100.0)
    Vp, Va = np.array(Vp), np.array(Va)
    R["odo"] = dict(frac=len(Vp) / max(len(frames) - 1, 1), vpred_fwd=float(Vp[:, 0].mean()), vpred_lat=float(Vp[:, 1].mean()), vact_fwd=float(Va[:, 0].mean()), vact_lat=float(Va[:, 1].mean()),
                    wpred=float(np.mean(wp)), wact=float(np.mean(wa)), resid=float(np.median(res)), r_fwd=float(np.corrcoef(Vp[:, 0], Va[:, 0])[0, 1]), r_w=float(np.corrcoef(wp, wa)[0, 1]))
    # the turn: left-right treadmill asymmetry against yaw, per 500 ms window
    vx_all = np.diff(fb[:, :, 0], axis=0) * 100.0; dn_all = down_fr[:-1] & down_fr[1:]
    asym, yr = [], []
    for s in range(0, len(frames) - 51, 50):
        sl = slice(s, s + 50)
        vl = vx_all[sl, :3][dn_all[sl, :3]]; vr = vx_all[sl, 3:][dn_all[sl, 3:]]
        if len(vl) < 10 or len(vr) < 10: continue
        asym.append(vr.mean() - vl.mean()); yr.append(np.degrees(yaw[frames[s + 50] * 10] - yaw[frames[s] * 10]) * 2.0)
    asym, yr = np.array(asym), np.array(yr)
    R["turn"] = dict(asym_mean=float(asym.mean()), r=float(np.corrcoef(asym, yr)[0, 1]) if len(asym) > 3 else np.nan,
                     slope=float(np.polyfit(asym, yr, 1)[0]) if len(asym) > 3 else np.nan, n=len(asym))
    return R


def f(x, p=2):
    return "nan" if x is None or not np.isfinite(x) else f"{x:.{p}f}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--json", default=""); a = ap.parse_args()
    res = {}
    for name, pre, win in RUNS:
        if not os.path.exists(pre + ".npz"): print("missing", pre); continue
        res[name] = measure(pre, win); print("done", name, file=sys.stderr)
    print("## body\n| run | fwd mm/s | lat mm/s | abs mm/s | yaw deg/s | odo frac | V_pred fwd | V_act fwd | V_pred lat | V_act lat | w_pred | w_act | resid mm/s | r fwd | r w | asym R-L mm/s | r(asym,yaw) | slope deg/s per mm/s |")
    print("|---" * 18 + "|")
    for k, R in res.items():
        o = R["odo"]; t = R["turn"]
        print(f"| {k} | {f(R['speed_fwd'])} | {f(R['speed_lat'])} | {f(R['speed_abs'])} | {f(R['yaw_rate'],1)} | {f(o['frac'])} | {f(o['vpred_fwd'])} | {f(o['vact_fwd'])} | {f(o['vpred_lat'])} | {f(o['vact_lat'])} | {f(o['wpred'],1)} | {f(o['wact'],1)} | {f(o['resid'],1)} | {f(o['r_fwd'])} | {f(o['r_w'])} | {f(t['asym_mean'])} | {f(t['r'])} | {f(t['slope'],1)} |")
    keys = [("n", 0), ("stance_hz", 1), ("down_frac", 2), ("st_dur", 0), ("aep_x", 3), ("aep_y", 3), ("pep_x", 3), ("pep_y", 3), ("st_dx", 3), ("st_dy", 3), ("st_len", 3), ("st_back", 2), ("aep_ahead", 2),
            ("sw_dx", 3), ("sw_dy", 3), ("sw_len", 3), ("land_pct", 2), ("lift_pct", 2), ("x_range", 3), ("vx_down", 2), ("vx_off", 2), ("slip_med", 2), ("slip_gt2", 2), ("slip_gt5", 2), ("w_over_b", 2),
            ("fh_over_fz", 2), ("fz_mean", 2), ("useful", 2), ("sweep_rate", 2), ("path_rate", 2), ("jr_coxa", 1), ("jr_femur", 1), ("jr_tibia", 1), ("jw_coxa", 1), ("jw_femur", 1), ("jw_tibia", 1), ("rng_coxa", 1), ("rng_femur", 1), ("rng_tibia", 1)]
    for key, p in keys:
        print(f"\n## {key} (lf lm lh rf rm rh)")
        for k, R in res.items():
            print(f"| {k} | " + " | ".join(f(R["legs"][l].get(key, np.nan), p) for l in LEG6) + " |")
    if a.json: json.dump(res, open(a.json, "w"), indent=1, default=float); print("wrote", a.json)


if __name__ == "__main__":
    main()
