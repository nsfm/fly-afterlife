"""review_evals.py (docs/REVIEW_SOLVER_OBJECTIVE.md, sections B, C, E): every evaluation of s1, s3 and s6 read back from evals.jsonl (the
per-seed reads the driver stored), no simulation. READ-ONLY.

    uv run python experiments/solver/review_evals.py

prints, per run: the plateau (best-so-far by generation), the seed noise of the score, the components of the good candidates, how each
term was earned, the MN penalty's spread, the posture / push reads against the push motor neurons' rates, and the rescoring of every
evaluation under the review's v4 (score_v4 below; every term is computable from the stored reads).
"""
from __future__ import annotations
import os, sys, json, numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.chdir(ROOT); sys.path.insert(0, os.path.join(ROOT, "experiments")); sys.path.insert(0, os.path.join(ROOT, "experiments", "solver"))
import objective as OBJ

LEG6 = OBJ.LEG6; W = OBJ.STAND_FULL
PUSH_MN = ["Ti extensor MN", "Tr extensor MN", "Sternotrochanter MN"]
LIFT_MN = ["Tr flexor MN", "Ti flexor MN"]


def load(run):
    out = []
    for ln in open(f"experiments/solver/runs/{run}/evals.jsonl"):
        d = json.loads(ln)
        seeds = {s: b for s, b in (d.get("body") or {}).items() if b.get("reads")}
        d["_seeds"] = seeds; out.append(d)
    return out


# ---------------------------------------------------------------- the v4 of the review (section C)
# raw = M x (0.25 step + 0.25 stance + 0.20 coord + 0.30 prog),  M = 0.5 + 0.5 x support,  support = ramp(feet / weight, 0.50 -> 0, 0.95 -> 1)
# x (1 - min(0.9, body touch 0.5 + wobble (free 5 deg, 0.30 at 15) + MN above 60 Hz x 0.2 + types over 200 Hz)); a fall: 0.02 x raw.
# the < 3-feet-down read and the COM margin are logged, not scored (review section C: they rank the kept runs as the wobble does, rho 0.87-0.89).
V4 = dict(W_STEP=0.25, W_STANCE=0.25, W_COORD=0.20, W_PROG=0.30, M_FLOOR=0.50,
          SUPPORT_ZERO=0.50, SUPPORT_FULL=0.95,          # feet / weight: the replay 0.99, every solver best 0.58-0.68
          STANCE=(0.03, 0.10, 0.55, 0.75),               # off-ground fraction per leg, the fine rule's own read: the replay 0.09-0.49
          PROG_CAP=8.0,
          WOB_FREE=5.0, WOB_FULL=15.0, P_WOB=0.30)       # max(pitch sd, roll sd): the replay 1.5 / 2.5


def stance_v4(o):
    z0, f0, f1, z1 = V4["STANCE"]
    if o <= z0 or o >= z1: return 0.0
    if o < f0: return (o - z0) / (f0 - z0)
    if o > f1: return (z1 - o) / (z1 - f1)
    return 1.0


def score_v4(R):
    """R = one seed's reads (objective.read_body's dict)."""
    feet = R["feet"] / W
    support = float(np.clip((feet - V4["SUPPORT_ZERO"]) / (V4["SUPPORT_FULL"] - V4["SUPPORT_ZERO"]), 0, 1)); M = V4["M_FLOOR"] + (1 - V4["M_FLOOR"]) * support
    step = float(np.mean([OBJ.lift_credit(R["lift_hz"][l]) for l in LEG6]))
    stance = float(np.mean([stance_v4(R["off_frac"][l]) for l in LEG6]))
    coord = OBJ.score(R, "v1")["coord"]
    prog = float(np.clip(R["speed_fwd"] / V4["PROG_CAP"], 0, 1))
    pos = M * (V4["W_STEP"] * step + V4["W_STANCE"] * stance + V4["W_COORD"] * coord + V4["W_PROG"] * prog)
    wob = max(R.get("pitch_sd", 0), R.get("roll_sd", 0))
    pen_wob = V4["P_WOB"] * float(np.clip((wob - V4["WOB_FREE"]) / (V4["WOB_FULL"] - V4["WOB_FREE"]), 0, 1))
    pen_body = OBJ.P_BODY if R["body"] > OBJ.BODY_TOUCH else 0.0
    pen_type = min(OBJ.P_TYPE_CAP, OBJ.P_TYPE * len(R["types_over"]))
    pen_mn_hi = OBJ.P_MN * (R.get("mn_above", 0) / max(R.get("mn_n", 1), 1))            # runaway only: the silent half is dropped
    fell = R["body"] > OBJ.BODY_FALL
    total = OBJ.FALL_FACTOR * pos if fell else pos * (1 - min(0.9, pen_body + pen_wob + pen_type + pen_mn_hi))
    return dict(total=total, support=support, M=M, step=step, stance=stance, coord=coord, prog=prog, pen_wob=pen_wob, pen_mn_hi=pen_mn_hi, fell=fell)


def refs_v4():
    print("v4 on the yardsticks and the arms (seed 11 unless named; the replay has no MN log):")
    for name, pre in [("the replay", "world/body/loop/kin_replay"), ("puppet 5 Hz 50/25", "world/body/loop/puppet_5_sw50"),
                      ("s1 best s11", "experiments/solver/runs/s1/evals/g133_c02/SOLVER_s1_g133_c02_body_s11"), ("s1 best s12", "experiments/solver/runs/s1/evals/g133_c02/SOLVER_s1_g133_c02_body_s12"),
                      ("s3 best s11", "experiments/solver/runs/s3/evals/g079_c00/SOLVER_s3_g079_c00_body_s11"), ("s3 best s12", "experiments/solver/runs/s3/evals/g079_c00/SOLVER_s3_g079_c00_body_s12"),
                      ("s6 best s11", "experiments/solver/runs/s6/evals/g035_c05/SOLVER_s6_g035_c05_body_s11"), ("s6 best s12", "experiments/solver/runs/s6/evals/g035_c05/SOLVER_s6_g035_c05_body_s12"),
                      ("row 28 lift x5", "world/body/loop/gain_free_x5"), ("row 30 lift x3 + release x5", "world/body/loop/comp_free_l3_r5"), ("the connectome, DNg100 (i7_x1_s11)", "world/body/loop/i7_x1_s11"),
                      ("hill_best (the hop)", "world/body/loop/hill_best")]:
        if not os.path.exists(pre + ".npz"): continue
        import warnings; warnings.filterwarnings("ignore")
        R = OBJ.read_body(pre, "fine"); s = score_v4(R); v3 = OBJ.score(R, "v3")["total"]
        print(f"  {name:36s} v3 {v3:.3f}  v4 {s['total']:.3f}  (support {s['support']:.2f} -> M {s['M']:.2f}; step {s['step']:.2f} stance {s['stance']:.2f} coord {s['coord']:.2f} prog {s['prog']:.2f}; wobble pen {s['pen_wob']:.2f}; fell {s['fell']})")


def mean_seeds(d, f):
    v = [f(b["reads"]) for b in d["_seeds"].values()]
    return float(np.mean(v)) if v else np.nan


def spearman(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float); m = np.isfinite(a) & np.isfinite(b)
    if m.sum() < 5: return np.nan
    ra = np.argsort(np.argsort(a[m])); rb = np.argsort(np.argsort(b[m])); return float(np.corrcoef(ra, rb)[0, 1])


def report(run):
    E = load(run); ver = json.load(open(f"experiments/solver/runs/{run}/config.json"))["fixed"].get("objective", "v1")
    print(f"\n==================== {run} (objective {ver}): {len(E)} evaluations")
    tot = np.array([d["total"] for d in E]); gen = np.array([d["gen"] for d in E])
    rej = int((tot < 0).sum()); fell = sum(1 for d in E if d.get("components", {}).get("fell", 0) >= 0.5)
    print(f"prefilter / crash rejects {rej}, falls (either seed averaged >= 0.5) {fell}")
    best = -9; bests = []
    for g in range(gen.max() + 1):
        m = gen == g
        if m.any(): best = max(best, tot[m].max())
        bests.append(best)
    bests = np.array(bests); final = bests[-1]
    g95 = int(np.argmax(bests >= final - 0.02)); g99 = int(np.argmax(bests >= final - 0.005))
    print(f"best {final:.3f}; within 0.02 of it by generation {g95}, within 0.005 by {g99}; of {gen.max() + 1} generations")
    print("  best-so-far at generations " + ", ".join(f"{g}: {bests[g]:.3f}" for g in [0, 5, 10, 20, 30, 50, 80, 120, 200, 262] if g < len(bests)))
    # seed noise: the two seeds' totals for the same vector
    diffs = [];
    for d in E:
        s = d["_seeds"]
        if "11" in s and "12" in s and "score" in s["11"] and "score" in s["12"]:
            a, b = s["11"]["score"]["total"], s["12"]["score"]["total"]
            if a > 0.05 and b > 0.05: diffs.append(a - b)
    diffs = np.array(diffs); sd1 = diffs.std() / np.sqrt(2)
    print(f"seed noise: per-seed score sd {sd1:.3f} (from {len(diffs)} pairs, both seeds standing), so the 2-seed mean carries sd {sd1 / np.sqrt(2):.3f}")
    spd = np.array([[b['reads']['speed_fwd'] for b in d['_seeds'].values()] for d in E if len(d['_seeds']) == 2 and all(b['reads']['body'] < 1 for b in d['_seeds'].values())])
    if len(spd): print(f"  speed seed sd {np.std(spd[:, 0] - spd[:, 1]) / np.sqrt(2):.2f} mm/s per seed")
    ok = [d for d in E if d["total"] > 0 and d.get("components", {}).get("fell", 0) < 0.5]
    top = sorted(ok, key=lambda d: -d["total"])[:max(10, len(ok) // 20)]
    keys = ["stand", "step", "stance", "coord", "prog", "pen_mn", "pen_wobble", "pen_body"]
    print(f"components, mean over the top {len(top)} (5 %) | over all {len(ok)} standing:")
    for k in keys:
        a = [d["components"].get(k, np.nan) for d in top]; b = [d["components"].get(k, np.nan) for d in ok]
        print(f"  {k:10s} {np.nanmean(a):.3f} | {np.nanmean(b):.3f}   spearman with total (all standing) {spearman(b, [d['total'] for d in ok]):+.2f}")
    # the MN penalty
    mo = np.array([mean_seeds(d, lambda r: r["mn_out_frac"]) for d in ok]); mb = np.array([mean_seeds(d, lambda r: r["mn_below"] / r["mn_n"]) for d in ok]); ma = np.array([mean_seeds(d, lambda r: r["mn_above"] / r["mn_n"]) for d in ok])
    print(f"MN out-of-range fraction: p5 {np.nanpercentile(mo, 5):.2f} median {np.nanmedian(mo):.2f} p95 {np.nanpercentile(mo, 95):.2f}; below 0.5 Hz median {np.nanmedian(mb):.2f}, above 60 Hz median {np.nanmedian(ma):.3f}")
    # posture and push against the push MNs
    rd = lambda f: np.array([mean_seeds(d, f) for d in ok])
    other = rd(lambda r: r["other"] / W); feet = rd(lambda r: r["feet"] / W); z = rd(lambda r: r["thorax_z"]); v = rd(lambda r: r["speed_fwd"])
    wob = rd(lambda r: max(r["pitch_sd"], r["roll_sd"])) if "pitch_sd" in ok[0]["_seeds"][next(iter(ok[0]["_seeds"]))]["reads"] else np.full(len(ok), np.nan)
    ph = {t: rd(lambda r, t=t: r["type_hz"].get(t, np.nan)) for t in PUSH_MN + LIFT_MN}
    push = np.nanmean([ph[t] for t in PUSH_MN], 0); flex = ph["Ti flexor MN"]
    print(f"posture over all standing: feet/W p5 {np.nanpercentile(feet, 5):.2f} median {np.nanmedian(feet):.2f} max {np.nanmax(feet):.2f}; other/W median {np.nanmedian(other):.2f} min {np.nanmin(other):.2f}; thorax z median {np.nanmedian(z):.2f} max {np.nanmax(z):.2f}")
    print(f"  spearman: other/W vs thorax z {spearman(other, z):+.2f}; push MN mean rate vs other/W {spearman(push, other):+.2f}, vs thorax z {spearman(push, z):+.2f}, vs speed {spearman(push, v):+.2f}; "
          f"Ti extensor vs speed {spearman(ph['Ti extensor MN'], v):+.2f}; lift-rate-mean vs other/W {spearman(rd(lambda r: np.mean(list(r['lift_hz'].values()))), other):+.2f}; speed vs other/W {spearman(v, other):+.2f}; speed vs wobble {spearman(v, wob):+.2f}")
    print(f"  push MN rates (Ti ext / Tr ext / sternotroch, Hz): median {np.nanmedian(ph['Ti extensor MN']):.2f} / {np.nanmedian(ph['Tr extensor MN']):.2f} / {np.nanmedian(ph['Sternotrochanter MN']):.2f}, "
          f"p95 {np.nanpercentile(ph['Ti extensor MN'], 95):.2f} / {np.nanpercentile(ph['Tr extensor MN'], 95):.2f} / {np.nanpercentile(ph['Sternotrochanter MN'], 95):.2f}; Ti flexor median {np.nanmedian(flex):.1f}")
    # the feet vs moving legs trade-off: best feet/W among candidates whose legs step (step credit >= 0.7)
    stp = np.array([d["components"]["step"] for d in ok])
    for thr in (0.5, 0.7, 0.85):
        m = stp >= thr
        if m.any(): print(f"  step credit >= {thr}: n {m.sum()}, feet/W max {np.nanmax(feet[m]):.2f} p90 {np.nanpercentile(feet[m], 90):.2f}; other/W min {np.nanmin(other[m]):.2f}; speed max {np.nanmax(v[m]):.2f}")
    fast = v >= 1.0
    print(f"  speed >= 1 mm/s: n {fast.sum()}" + (f", their wobble median {np.nanmedian(wob[fast]):.1f} deg, feet/W median {np.nanmedian(feet[fast]):.2f}" if fast.any() else ""))
    # gains at the bounds among the top 10
    t10 = sorted(ok, key=lambda d: -d["total"])[:10]; U = np.array([d["u"] for d in t10]); names = list(t10[0]["params"].keys())
    lo = [names[i] for i in range(U.shape[1]) if (U[:, i] < 0.05).mean() > 0.5]; hi = [names[i] for i in range(U.shape[1]) if (U[:, i] > 0.95).mean() > 0.5]
    print(f"top-10 gains pinned at the low bound: {lo or 'none'}; high bound: {hi or 'none'}; spread of u across the top 10 (sd): " + " ".join(f"{n} {U[:, i].std():.2f}" for i, n in enumerate(names)))
    # v4 rescoring (reads-only)
    s4 = [(float(np.mean([score_v4(b["reads"])["total"] for b in d["_seeds"].values()])), d) for d in ok]
    s4.sort(key=lambda x: -x[0])
    print("v4 top 5: " + "; ".join(f"{d['tag']} {s:.3f} ({ver} {d['total']:.3f}, rank {sorted(ok, key=lambda e: -e['total']).index(d) + 1})" for s, d in s4[:5]))
    b4 = s4[0][1]; r = [b["reads"] for b in b4["_seeds"].values()]
    print(f"  v4's pick {b4['tag']}: feet/W {np.mean([x['feet'] for x in r]) / W:.2f}, other/W {np.mean([x['other'] for x in r]) / W:.2f}, z {np.mean([x['thorax_z'] for x in r]):.2f}, speed {np.mean([x['speed_fwd'] for x in r]):.2f}, "
          f"wobble {np.mean([max(x['pitch_sd'], x['roll_sd']) for x in r]) if 'pitch_sd' in r[0] else float('nan'):.1f}; params " + " ".join(f"{k} {v_:.2f}" for k, v_ in b4["params"].items()))
    print(f"  spearman(v4, {ver}) over all standing: {spearman([s for s, _ in s4], [d['total'] for _, d in s4]):+.2f}")
    return dict(run=run, ok=ok, bests=bests)


if __name__ == "__main__":
    refs_v4()
    for run in sys.argv[1:] or ["s1", "s3", "s6"]: report(run)
