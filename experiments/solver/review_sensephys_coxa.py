"""review_sensephys_coxa.py (docs/REVIEW_SENSES_PHYSICS.md, section 3): what the thorax-coxa PITCH angle (the hair plates' input,
experiments/body_loop.py:508-512) means on this body. READ-ONLY: forward kinematics of the compiled model only (mj_kinematics, no dynamics),
on the saved joint angles; writes nothing but its printout.

    uv run python experiments/solver/review_sensephys_coxa.py

per leg: the neutral pose's coxa pitch / roll / yaw; the angle between the pitch and the yaw hinge axes (PITCH_ROLL_YAW order: at roll
90 deg they are collinear, a gimbal lock); then on the saved poses (every 10 ms after the 2 s warm-up) of s11's best (standing) and
kd_ex_walk (the real step imposed): the pitch's deviation from neutral against (a) the coxa's whole rotation from its neutral orientation
(the geodesic angle) and (b) the coxa's fore-aft swing: the azimuth of the coxa's long axis (coxa origin -> trochanter origin) in the
thorax's horizontal plane, from neutral, + = the distal end forward (protraction); and the sign of d(foot x) / d(pitch) at each pose
(results/body_dof_signs.json measured it at neutral only: + pitch moves the foot back).
"""
from __future__ import annotations
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from review_timing_common import LEG6          # chdirs to the repo root
import warnings; warnings.filterwarnings("ignore")
import mujoco as mj
from flygym.anatomy import AxisOrder
from kin_clip import _compiled

m, d, JQ = _compiled(AxisOrder.PITCH_ROLL_YAW)
q0 = m.key_qpos[0].copy()
bid = lambda n: mj.mj_name2id(m, mj.mjtObj.mjOBJ_BODY, n); jid = lambda n: mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, n)
TH = bid("c_thorax")


def pose(q):
    d.qpos[:] = q; mj.mj_kinematics(m, d)
    R = d.xmat[TH].reshape(3, 3); p = d.xpos[TH]
    return R, p


def reads(q, l):
    R, p = pose(q)
    Rc = R.T @ d.xmat[bid(f"{l}_coxa")].reshape(3, 3)
    ax = R.T @ (d.xpos[bid(f"{l}_trochanterfemur")] - d.xpos[bid(f"{l}_coxa")])
    foot = R.T @ (d.xpos[bid(f"{l}_tarsus5")] - p)
    ap = d.xaxis[jid(f"c_thorax-{l}_coxa-pitch")]; ay = d.xaxis[jid(f"c_thorax-{l}_coxa-yaw")]
    return Rc, ax, foot, float(np.degrees(np.arccos(np.clip(abs(ap @ ay), 0, 1))))


def main():
    print("neutral pose (flygym NEUTRAL, PITCH_ROLL_YAW): coxa pitch / roll / yaw, deg; angle between the pitch and yaw hinge axes, deg")
    base = {}
    for l in LEG6:
        pr = [np.degrees(q0[JQ[f"c_thorax-{l}_coxa-{a}"]]) for a in ("pitch", "roll", "yaw")]
        Rc, ax, foot, ang = reads(q0, l); base[l] = (Rc, ax)
        print(f"  {l}: {pr[0]:7.1f} {pr[1]:7.1f} {pr[2]:7.1f}   pitch-yaw axes {ang:5.1f} deg apart")
    for name, pre in (("s11 best (standing)", "world/body/loop/solver_best_s11_g008_c07"), ("kd_ex_walk (listening)", "world/body/loop/kd_ex_walk")):
        D = np.load(pre + ".npz", allow_pickle=True); J = np.radians(D["joints"].astype(float))[200:]; jn = [x.replace("->", "-").replace(":", "-") for x in D["joint_names"].astype(str)]
        cols = [(k, JQ[n]) for k, n in enumerate(jn) if n in JQ]
        print(f"\n{name}: {pre}, {len(J)} poses (10 ms apart, after 2 s); medians [p5, p95]")
        print("  leg  pitch-neutral   coxa rotation from neutral   coxa fore-aft (+ = forward)   pitch-yaw axes   d foot x / d pitch < 0 (foot back)   corr(pitch dev, fore-aft)")
        for l in LEG6:
            n_p = q0[JQ[f"c_thorax-{l}_coxa-pitch"]]; pdev, rot, fa, axa, sgn = [], [], [], [], []
            Rc0, ax0 = base[l]; az0 = np.degrees(np.arctan2(ax0[0], abs(ax0[1])))
            for fr in range(0, len(J), 2):
                q = q0.copy()
                for k, a in cols: q[a] = J[fr, k]
                Rc, ax, foot, ang = reads(q, l); pdev.append(np.degrees(q[JQ[f"c_thorax-{l}_coxa-pitch"]] - n_p))
                rot.append(np.degrees(np.arccos(np.clip((np.trace(Rc0.T @ Rc) - 1) / 2, -1, 1)))); fa.append(np.degrees(np.arctan2(ax[0], abs(ax[1]))) - az0); axa.append(ang)
                q2 = q.copy(); q2[JQ[f"c_thorax-{l}_coxa-pitch"]] += 1e-3; _, _, foot2, _ = reads(q2, l); sgn.append(foot2[0] - foot[0] < 0)
            f = lambda v: f"{np.median(v):6.1f} [{np.percentile(v, 5):6.1f}, {np.percentile(v, 95):6.1f}]"
            print(f"  {l}   {f(pdev)}   {f(rot)}   {f(fa)}   {f(axa)}   {100 * np.mean(sgn):5.1f} %   {np.corrcoef(pdev, fa)[0, 1]:+.2f}")


if __name__ == "__main__":
    main()
