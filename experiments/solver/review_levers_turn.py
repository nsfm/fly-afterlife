"""review_levers_turn.py (docs/REVIEW_SOLVER_LEVERS.md, question 2): is the turn neural, body or per-leg? READ-ONLY: reads saved arrays
(the push probe's pushexc x4 and base, s3's best, s3's cord-alone run) and the graph; runs nothing.

    uv run python experiments/solver/review_levers_turn.py

1. each gain set per side: cells by soma side, and signed synapses onto the leg MNs of the left and right legs
2. the connectome's own left-right: each pool's MN count, input synapses (E / I) and the body's force weight capacity (sum of f_w as
   body_loop.py computes it: (insyn / max insyn of the leg-role group)^1.2, the Ti flexors by Azevedo class) per leg
3. per run: net yaw after the warm-up (unwrapped, deg; + = counterclockwise seen from above), yaw in 5 s quarters; per leg: tarsal load,
   other-segment load, off-ground fraction and lifts/s (the fine rule), coxa-pitch range, per pool the mean rate (Hz per cell) and the
   f_w-weighted drive (sum f_w x Hz); left minus right
"""
from review_levers_common import *
import objective as OB

RUNDIR = "experiments/solver/runs"
RUNS = {
    "pushexc x4 s11": f"{RUNDIR}/probe_push/PROBE_pushexc_x4_s11", "pushexc x4 s12": f"{RUNDIR}/probe_push/PROBE_pushexc_x4_s12",
    "s3 best s11": f"{RUNDIR}/s3/evals/g079_c00/SOLVER_s3_g079_c00_body_s11", "s3 best s12": f"{RUNDIR}/s3/evals/g079_c00/SOLVER_s3_g079_c00_body_s12",
    "base(s6) s11": f"{RUNDIR}/probe_push/PROBE_base_s11", "base(s6) s12": f"{RUNDIR}/probe_push/PROBE_base_s12",
    "pushMN x2 s11": f"{RUNDIR}/probe_push/PROBE_pushMN_x2_s11", "pushMN x2 s12": f"{RUNDIR}/probe_push/PROBE_pushMN_x2_s12",
}
print("== 1. the fourteen sets per side (soma side; signed synapses onto the left legs' MNs vs the right legs')")
print(f"{'set':9s} {'cells L/R/M':>12s} {'onto L MNs':>11s} {'onto R MNs':>11s} {'L/R':>5s}   per leg (lf lm lh | rf rm rh)")
for nm, m in SETS.items():
    e = m[pre] & isMN[post]; s = sg[pre[e]] * w[e]; lg = leg[post[e]]
    per = np.bincount(lg, weights=s, minlength=6); Ls, Rs = per[:3].sum(), per[3:].sum()
    if nm.startswith(("levMN", "pushMN")):
        cnt = np.bincount(leg[m], minlength=6)
        print(f"{nm:9s} {'MNs':>4s} {cnt[:3].sum():3d}/{cnt[3:].sum():3d}    (MN set)                     per leg MNs " + " ".join(f"{x:3d}" for x in cnt[:3]) + " | " + " ".join(f"{x:3d}" for x in cnt[3:])); continue
    print(f"{nm:9s} {int((side[m] == 'L').sum()):4d}/{int((side[m] == 'R').sum()):3d}/{int((side[m] == 'M').sum()):2d} {Ls:11.0f} {Rs:11.0f} {Ls / Rs if Rs else float('nan'):5.2f}   " + " ".join(f"{x:+6.0f}" for x in per[:3]) + " | " + " ".join(f"{x:+6.0f}" for x in per[3:]))

# ---- 2. the pools per leg, and the body's force weights
insyn = np.bincount(post, weights=w, minlength=N); inE = np.bincount(post, weights=w * (sg[pre] > 0), minlength=N); inI = insyn - inE
ROLEKEY = {"levators": ("levate", +1), "depressors": ("levate", -1), "Ti flexors": ("flex", +1), "Ti extensors": ("flex", -1), "promotors": ("protract", +1), "remotors": ("protract", -1)}
fw = np.zeros(N)
for li in range(6):
    for p in POOLS:
        js = np.flatnonzero((leg == li) & (pool == p))
        if len(js): fw[js] = (insyn[js] / insyn[js].max()) ** 1.2
tp = np.flatnonzero(ty == "Ti flexor MN"); tp = tp[np.argsort(insyn[tp], kind="stable")]
for cl, th in zip((0.0013, 0.1, 1.0), np.array_split(tp, 3)): fw[th] = cl
print("\n== 2. the pools per leg in the file: MNs, E / I input synapses per MN, and the force-weight capacity sum(f_w) (lf lm lh | rf rm rh)")
for p in POOLS:
    row = []
    for li in range(6):
        js = np.flatnonzero((leg == li) & (pool == p)); row.append(f"{len(js):2d} {inE[js].sum() / max(len(js), 1):5.0f}/{inI[js].sum() / max(len(js), 1):5.0f} {fw[js].sum():4.2f}")
    print(f"  {p:12s} " + " | ".join(row[:3]) + " || " + " | ".join(row[3:]))

# ---- 3. the runs
def yaw_unwrapped(Q):
    w_, x, y, z = Q.T; return np.unwrap(np.arctan2(2 * (w_ * z + x * y), 1 - 2 * (y ** 2 + z ** 2)))
jn = None
out = {}
for tag, pfx in RUNS.items():
    if not os.path.exists(pfx + ".npz"): print("missing", pfx); continue
    D = np.load(pfx + ".npz", allow_pickle=True); C = np.load(pfx + ".cells.npz", allow_pickle=True); R = OB.read_body(pfx, "fine")
    ya = np.degrees(yaw_unwrapped(D["quat"].astype(float))); W0 = 2000
    q = [ya[min(len(ya) - 1, W0 + k * 4500)] for k in range(5)]
    FT = D["tarsal_force"].astype(float)[W0:]; OL = D["other_leg_force"].astype(float)[W0:]
    J = D["joints"].astype(float); jn = [str(x) for x in D["joint_names"]]; J = J[W0 // 10:]
    cp = {l: np.percentile(J[:, jn.index(f"c_thorax->{l}_coxa:pitch")], [5, 95]) for l in LEG6}   # joints are saved in degrees
    cyaw = {l: np.percentile(J[:, jn.index(f"c_thorax->{l}_coxa:yaw")], [5, 95]) for l in LEG6}
    hz = C["frames"].astype(float)[W0 // 10:].mean(0) * 100.0; cb = C["bodyId"].astype(np.int64); ci = np.array([pos[int(x)] for x in cb])
    rates = {}; drive = {}
    for p in POOLS:
        for li in range(6):
            m = (leg[ci] == li) & (pool[ci] == p); rates[(p, li)] = hz[m].mean() if m.any() else np.nan; drive[(p, li)] = (fw[ci][m] * hz[m]).sum()
    out[tag] = dict(yaw=ya[-1] - ya[W0], q=np.diff(q), FT=FT.mean(0), OL=np.nanmean(OL, 0), off=[R["off_frac"][l] for l in LEG6], lhz=[R["lift_hz"][l] for l in LEG6],
                    cp=cp, cyaw=cyaw, rates=rates, drive=drive, fwd=R["speed_fwd"], abs=R["speed_abs"], feet=R["feet_share"])
print("\n== 3. the runs: yaw and the legs")
for tag, o in out.items():
    print(f"\n-- {tag}: net yaw after 2 s {o['yaw']:+.0f} deg (per 4.5 s: " + " ".join(f"{x:+.0f}" for x in o["q"]) + f"); fwd {o['fwd']:.2f} mm/s, abs {o['abs']:.2f}, feet share {o['feet']:.2f}")
    print("   leg          " + " ".join(f"{l:>7s}" for l in LEG6) + "   L sum  R sum")
    print("   tarsal uN    " + " ".join(f"{x:7.2f}" for x in o["FT"]) + f"   {o['FT'][:3].sum():5.2f}  {o['FT'][3:].sum():5.2f}")
    print("   other uN     " + " ".join(f"{x:7.2f}" for x in o["OL"]))
    print("   off frac     " + " ".join(f"{x:7.2f}" for x in o["off"]))
    print("   lifts / s    " + " ".join(f"{x:7.2f}" for x in o["lhz"]))
    print("   coxa pitch 5-95 deg " + " ".join(f"{a:+.0f}..{b:+.0f}" for a, b in (o["cp"][l] for l in LEG6)))
    print("   coxa yaw 5-95 deg   " + " ".join(f"{a:+.0f}..{b:+.0f}" for a, b in (o["cyaw"][l] for l in LEG6)))
    for p in POOLS:
        r = [o["rates"][(p, li)] for li in range(6)]; d = [o["drive"][(p, li)] for li in range(6)]
        print(f"   {p:12s} Hz " + " ".join(f"{x:6.1f}" for x in r) + f"   L-R per pair: " + " ".join(f"{r[i] - r[i + 3]:+5.1f}" for i in range(3)) + "   drive sum(f_w Hz) " + " ".join(f"{x:6.1f}" for x in d))
# the agonist - antagonist net per leg, f_w weighted: (levators - depressors), (promotors - remotors), (Ti flexors - Ti extensors)
print("\n== net drive per leg, sum(f_w x Hz), agonist minus antagonist; and left minus right per segment")
for tag, o in out.items():
    dd = o["drive"]; s = []
    for a, b_, nm in (("levators", "depressors", "lev-dep"), ("promotors", "remotors", "pro-rem"), ("Ti flexors", "Ti extensors", "flx-ext")):
        v = [dd[(a, li)] - dd[(b_, li)] for li in range(6)]
        s.append(f"{nm} " + " ".join(f"{x:+6.1f}" for x in v) + " (L-R " + " ".join(f"{v[i] - v[i + 3]:+5.1f}" for i in range(3)) + ")")
    print(f"  {tag:15s} " + " | ".join(s))
# the cord alone (s3's best): the cord's own left-right without the body
pfx = f"{RUNDIR}/s3/evals/g079_c00/SOLVER_s3_g079_c00_cord"
C = np.load(pfx + ".cells.npz", allow_pickle=True); hz = C["frames"].astype(float)[20:].mean(0) * 100.0; cb = C["bodyId"].astype(np.int64)
ci = np.array([pos.get(int(x), -1) for x in cb]); ok = ci >= 0
print(f"\n== s3's best, the CORD ALONE (standing floor, no body, {C['frames'].shape[0] * 10 / 1000:.0f} s): pool rates per leg (lf lm lh rf rm rh) and L-R per pair")
for p in POOLS:
    r = [hz[ok][(leg[ci[ok]] == li) & (pool[ci[ok]] == p)].mean() for li in range(6)]
    print(f"   {p:12s} " + " ".join(f"{x:6.1f}" for x in r) + "   L-R " + " ".join(f"{r[i] - r[i + 3]:+5.1f}" for i in range(3)))

# ---- 4. what the yaw follows, window by window (200 ms windows after the warm-up): the yaw rate against
#   neural: left minus right push drive (sum f_w x Hz over depressors + Ti extensors + remotors), and left minus right lift drive (levators + promotors)
#   mechanical: left minus right tarsal load
#   per leg: each leg's off-ground fraction and its tarsal load
# pearson r per run; and the body_loop log's "net turn", which wraps to [-180, 180)
print("\n== 4. the yaw rate, window by window (200 ms), against the legs: pearson r (n windows); + yaw = counterclockwise from above")
WIN = 200
for tag, pfx in RUNS.items():
    D = np.load(pfx + ".npz", allow_pickle=True); C = np.load(pfx + ".cells.npz", allow_pickle=True)
    ya = np.degrees(yaw_unwrapped(D["quat"].astype(float))); FT = D["tarsal_force"].astype(float); n = len(FT); W0 = 2000
    fr = C["frames"].astype(float) * 100.0; cb = C["bodyId"].astype(np.int64); ci = np.array([pos[int(x)] for x in cb])
    push = np.isin(pool[ci], ["depressors", "Ti extensors", "remotors"]); lift = np.isin(pool[ci], ["levators", "promotors"]); Lside = leg[ci] < 3
    k = np.arange(W0, n - WIN + 1, WIN)
    yr = np.array([(ya[a + WIN - 1] - ya[a]) / (WIN / 1000) for a in k])
    def nd(mask, a):  # f_w-weighted drive in the window from 10 ms frames
        f = fr[a // 10:(a + WIN) // 10][:, mask]; return (f.mean(0) * fw[ci][mask]).sum()
    dpush = np.array([nd(push & Lside, a) - nd(push & ~Lside, a) for a in k]); dlift = np.array([nd(lift & Lside, a) - nd(lift & ~Lside, a) for a in k])
    load = np.array([FT[a:a + WIN, :3].sum(1).mean() - FT[a:a + WIN, 3:].sum(1).mean() for a in k])
    off = np.array([[(np.convolve(FT[a:a + WIN, i], np.ones(5) / 5, "same") <= 0.05).mean() for i in range(6)] for a in k])
    ld = np.array([[FT[a:a + WIN, i].mean() for i in range(6)] for a in k])
    r = lambda x: np.corrcoef(x, yr)[0, 1] if np.std(x) > 0 else float("nan")
    P = D["thorax"].astype(float); disp = P[-1, :2] - P[W0, :2]
    print(f"  {tag:15s} yaw {ya[-1] - ya[W0]:+5.0f} deg (log prints {((ya[-1] - ya[W0] + 180) % 360) - 180:+.0f}), rate mean {yr.mean():+5.1f} sd {yr.std():5.1f} deg/s, net displacement {np.linalg.norm(disp):.1f} mm; "
          f"r(L-R push drive) {r(dpush):+.2f}, r(L-R lift drive) {r(dlift):+.2f}, r(L-R tarsal load) {r(load):+.2f}; r(off) " + " ".join(f"{LEG6[i]} {r(off[:, i]):+.2f}" for i in range(6))
          + "; r(load) " + " ".join(f"{LEG6[i]} {r(ld[:, i]):+.2f}" for i in range(6)))

# ---- 5. how much of the net turn the hind pair's stance share accounts for: yaw rate ~ b0 + b1 x (off lh - off rh), fitted on the pooled
# 200 ms windows of both seeds of one vector; the fitted line's prediction of each seed's mean rate against the measured mean
print("\n== 5. yaw rate against the hind pair's off-ground difference (lh - rh), per vector, both seeds pooled")
def windows(pfx):
    D = np.load(pfx + ".npz", allow_pickle=True); ya = np.degrees(yaw_unwrapped(D["quat"].astype(float))); FT = D["tarsal_force"].astype(float); k = np.arange(2000, len(FT) - WIN + 1, WIN)
    yr = np.array([(ya[a + WIN - 1] - ya[a]) / (WIN / 1000) for a in k])
    off = np.array([[(np.convolve(FT[a:a + WIN, i], np.ones(5) / 5, "same") <= 0.05).mean() for i in range(6)] for a in k]); return yr, off
for vec in ("pushexc x4", "s3 best", "base(s6)", "pushMN x2"):
    Y, X, S = [], [], []
    for sd in ("s11", "s12"):
        yr, off = windows(RUNS[f"{vec} {sd}"]); Y.append(yr); X.append(off); S += [sd] * len(yr)
    Y = np.concatenate(Y); X = np.concatenate(X); S = np.array(S)
    for lab, a_, c_ in (("hind lh-rh", 2, 5), ("middle lm-rm", 1, 4), ("front lf-rf", 0, 3)):
        d = X[:, a_] - X[:, c_]; A = np.c_[np.ones_like(d), d]; bb, *_ = np.linalg.lstsq(A, Y, rcond=None); r = np.corrcoef(d, Y)[0, 1]
        pred = {sd: (bb[0] + bb[1] * d[S == sd].mean()) for sd in ("s11", "s12")}; meas = {sd: Y[S == sd].mean() for sd in ("s11", "s12")}
        print(f"  {vec:11s} {lab:13s} slope {bb[1]:+6.1f} deg/s per unit, intercept {bb[0]:+5.1f}, r {r:+.2f}; mean diff s11 {d[S == 's11'].mean():+.2f} s12 {d[S == 's12'].mean():+.2f}; "
              f"predicted mean rate s11 {pred['s11']:+5.1f} / s12 {pred['s12']:+5.1f} deg/s, measured {meas['s11']:+5.1f} / {meas['s12']:+5.1f}")

# ---- 6. where the absolute speed goes: the thorax velocity (1 ms) split along / across the heading, and the same on 100 ms steps
print("\n== 6. the thorax's speed: along the heading (signed mean, mean |.|) and across it (mean |.|), at 1 ms and on 100 ms steps; the path's net displacement / length")
for tag, pfx in RUNS.items():
    D = np.load(pfx + ".npz", allow_pickle=True); P = D["thorax"].astype(float)[2000:, :2]; ya = yaw_unwrapped(D["quat"].astype(float))[2000:]
    out_ = []
    for st in (1, 100):
        dP = np.diff(P[::st], axis=0) * 1000 / st; h = ya[::st][1:]; f = dP[:, 0] * np.cos(h) + dP[:, 1] * np.sin(h); l = -dP[:, 0] * np.sin(h) + dP[:, 1] * np.cos(h)
        out_.append(f"{st:3d} ms: fwd {f.mean():+5.2f} (|.| {abs(f).mean():4.2f}) lat |.| {abs(l).mean():4.2f} total {np.hypot(f, l).mean():4.2f}")
    L100 = np.linalg.norm(np.diff(P[::100], axis=0), axis=1).sum()
    print(f"  {tag:15s} " + " | ".join(out_) + f" | net {np.linalg.norm(P[-1] - P[0]):5.1f} mm over a {L100:5.1f} mm path (100 ms steps)")
