"""review_sensephys_limits.py (docs/REVIEW_SENSES_PHYSICS.md, section 3): how hard the coxa pitch limit is on this body. READ-ONLY: the model
compiled as experiments/body_loop.py builds it (limit_joints: neutral +-45 deg on the coxa, the stiff limit solref / solimp of body_loop.py:282),
forward kinematics and the mass matrix at saved poses; no dynamics, no stepping.

    uv run python experiments/solver/review_sensephys_limits.py

MuJoCo's soft limit in static balance: the violation r = (1 - d) / d x A x tau / k, with A = the inverse inertia seen by the limit
(J M^-1 J^T, the constraint's diagApprox), tau the torque pushing past it, d ~ solimp's 0.999 and k = 1 / (dmax^2 tc^2) = 1 / (0.999^2 x
0.002^2) (dampratio 1). so the angle a given torque buys past the limit scales with A, and A blows up where two hinge axes line up.
"""
from __future__ import annotations
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from review_timing_common import LEG6
import warnings; warnings.filterwarnings("ignore")
import mujoco as mj
from flygym.compose import NeuroMechFly, KinematicPosePreset
from flygym.anatomy import JointPreset, Skeleton, AxisOrder

fly = NeuroMechFly(); jm = fly.add_joints(Skeleton(axis_order=AxisOrder.PITCH_ROLL_YAW, joint_preset=JointPreset.LEGS_ONLY), KinematicPosePreset.NEUTRAL, stiffness=20.0)
_pl = fly.get_pose_lookup(KinematicPosePreset.NEUTRAL); neutral_of = {"{}->{}:{}".format(*k.split("-")): float(v) for k, v in _pl.items() if k.count("-") == 2}
for dof, j in jm.items():   # body_loop.py limit_joints, verbatim rule
    n = f"{dof.parent.name}->{dof.child.name}:{dof.axis.value}"; c = dof.child.name.split("_", 1)[1]
    span = 70.0 if c == "tibia" else 50.0 if (c == "trochanterfemur" and dof.axis.value == "pitch") else 45.0 if c in ("coxa", "trochanterfemur") else 40.0
    ref = float(neutral_of.get(n, 0.0)); j.range = (ref - np.radians(span), ref + np.radians(span)); j.limited = 1
m, d = fly.compile(); m.jnt_solref[:, 0] = 0.002; m.jnt_solimp[:, 0] = 0.99; m.jnt_solimp[:, 1] = 0.999
JQ = {mj.mj_id2name(m, mj.mjtObj.mjOBJ_JOINT, i): i for i in range(m.njnt)}; q0 = m.key_qpos[0].copy() if m.nkey else d.qpos.copy()
k = 1.0 / (0.999 ** 2 * 0.002 ** 2); cf = (1 - 0.999) / 0.999
print(f"compiled: {m.njnt} joints, timestep {m.opt.timestep:g} s; the limit stiffness k = {k:.3g} /s^2, (1-d)/d = {cf:.4f}")
print("leg  coxa pitch range (deg, compiled)   limited   armature   A at neutral   A at s11 median pose   deg past the limit per 60 nN.m at that A")
D = np.load("world/body/loop/solver_best_s11_g008_c07.npz", allow_pickle=True); J = np.radians(D["joints"].astype(float))[200:]; jn = [x.replace("->", "-").replace(":", "-") for x in D["joint_names"].astype(str)]
qmed = q0.copy()
for kk, n in enumerate(jn):
    if n in JQ: qmed[m.jnt_qposadr[JQ[n]]] = np.median(J[:, kk])
def A_of(q, dof):
    d.qpos[:] = q; mj.mj_forward(m, d); M = np.zeros((m.nv, m.nv)); mj.mj_fullM(m, M, d.qM); return float(np.linalg.inv(M)[dof, dof])
for l in LEG6:
    for ax in ("pitch", "yaw"):
        j = JQ[f"c_thorax-{l}_coxa-{ax}"]; dof = int(m.jnt_dofadr[j]); a0 = A_of(q0, dof); a1 = A_of(qmed, dof)
        print(f"  {l} {ax:5s}  [{np.degrees(m.jnt_range[j, 0]):7.1f}, {np.degrees(m.jnt_range[j, 1]):7.1f}]   {m.jnt_limited[j]}   {m.dof_armature[dof]:.2g}   {a0:10.3g}   {a1:10.3g}   {np.degrees(cf * a1 * 60 / k):8.2f}")
