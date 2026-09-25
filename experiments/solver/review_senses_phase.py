"""review_senses_phase.py (docs/PROPOSAL_SENSORY_PLAN.md, section 2): what each leg sense class says, and when in the leg's step, in the
listening cord (--kin-drive: a real fly's steps imposed, the cord only listening) and in the standing vectors (s10 / s11 bests and the
s10 re-test). READ-ONLY: saved arrays only, no simulation; writes nothing but its printout (and --json).

    uv run python experiments/solver/review_senses_phase.py [--json out.json]
    uv run python experiments/solver/review_senses_phase.py --runs "kd11=world/body/loop/kd11:kd,kd11_deaf=world/body/loop/kd11_deaf:deaf"   # other arms
    uv run python experiments/solver/review_senses_phase.py --tonic world/body/loop/solver_best_s11_g008_c07 --out tonic.json      # each row's mean

the body loop does not log the sensory cells' spikes (none of these runs has an SN type in --log-x), but under --senses v2 every sensory
row is a deterministic rate computed from the body each ms (experiments/body_loop.py, the per-ms loop), so it is rebuilt here from the
saved arrays with body_loop's own formulas and constants (the runs' args: --claw-hz 100, --hook-hz 100, --hook-vel 300, --hp-hz 30,
--leg-load-hz 15, --tactile-hz 20, --load-from tarsi, --claw-labels 50flex, --load-deriv 0):
  claw_50 (SNpp50, flexion-tuned under 50flex) = 100 x clip(k / 60)      k = knee (flexion from the model's neutral, saved per ms) + (knee_neutral - 90)
  claw_51 (SNpp51, extension-tuned)            = 100 x clip(-k / 60)     knee_neutral 78 / 103 / 101 deg front / middle / hind (flygym's NEUTRAL pose)
  hook_39 (flexion velocity)                   = 100 x clip(dknee/dt / 300 deg/s)      the knee differenced per ms, as body_loop does
  hook_41 (extension velocity)                 = 100 x clip(-dknee/dt / 300 deg/s)
  hair plates (45 + 52 + xx, one row)          = 30 x |coxa pitch - neutral| / 45 deg   (neutral 28 / -106 / -154 deg; joints saved every 10 ms)
      split here by side: hp_pro = the rate while the coxa is protracted (pitch < neutral: + pitch moves the foot back on every leg,
      results/body_dof_signs.json), hp_ret while retracted. the body loop drives every hair plate type with the same rate on both sides.
  load (campaniform + untyped)                 = 15 x clip(F / F_stand, 0, 2)   F = tarsal_force (tarsi, net of the pad), F_stand = 10.05 / 6 uN
  tact (a seeded quarter of the tactile cells) = 20 Hz while F > 0.05, 100 Hz for the first 30 ms after each touchdown (chatter restarts it)
  club, co_unclassified: held at 0 (floor_leg_quiet); no row.
the step cycle, per leg: lift-off = phase 0. the kin-drive arms: the imposed swing (kin_swing: the foot moving forward in the thorax frame);
the standing vectors: the objective's fine rule on tarsal_force (5 ms boxcar, <= 0.05 uN off, runs >= 10 ms).
per class and leg: the mean rate (Hz per cell), the rate in swing and in stance, the rate-weighted circular mean phase (deg) and its vector
strength, the phase of the peak (18 bins of 20 deg). and each motor pool (10 ms counts from .cells.npz) against each class's rate: the
cross-correlation at lags -150..+150 ms, r at the extreme and its lag (+ = the pool follows the sense).
"""
from __future__ import annotations
import os, sys, json, argparse, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from review_timing_common import LEG6, pools, xcorr     # chdirs to the repo root

KNEE_N = {"f": 78.0, "m": 103.0, "h": 101.0}; COXA_N = {"f": 28.0, "m": -106.0, "h": -154.0}; HP_SPAN = 45.0
F_STAND = 10.05 / 6.0
CL = ["claw_50", "claw_51", "hook_39", "hook_41", "hp", "hp_pro", "hp_ret", "load", "tact"]
T0 = 2000   # ms, the warm-up

RT = "experiments/solver/runs/retest_s10/PROBE_s10_{}_s{}"
STAND = [("s11 best s11", "world/body/loop/solver_best_s11_g008_c07"),
         ("s11 best s12", "experiments/solver/runs/s11/evals/g008_c07/SOLVER_s11_g008_c07_body_s12"),
         ("s10 best s11", "world/body/loop/solver_best_s10_g001_c04")]
STAND += [(f"retest {v} s{s}", RT.format(v, s)) for v in ("g001_c04", "g000_c02", "g002_c06") for s in (13, 14, 15)]
LISTEN = [("kd ex walk s11", "world/body/loop/kd_ex_walk"), ("kd ex walk s12", "world/body/loop/kd_ex_walk_s12"), ("kd a walk", "world/body/loop/kd_a_walk"),
          ("kd rel walk", "world/body/loop/kd_rel_walk")]
DEAF = [("kd ex deaf", "world/body/loop/kd_ex_deaf"), ("kd e deaf", "world/body/loop/kd_e_walk_deaf")]
clip01 = lambda x: np.clip(x, 0.0, 1.0)


def senses(D):
    """per ms (from T0), per leg: every class's rate, Hz per cell, as body_loop --senses v2 computes it."""
    knee = D["knee"].astype(float); n = len(knee); J = D["joints"].astype(float); jn = list(D["joint_names"].astype(str)); FT = np.nan_to_num(D["tarsal_force"].astype(float))
    out = {}
    for i, l in enumerate(LEG6):
        s = l[1]; k = knee[:, i] + (KNEE_N[s] - 90.0)
        om = np.zeros(n); om[1:] = np.diff(knee[:, i]) * 1000.0
        cx = np.repeat(J[:, jn.index(f"c_thorax->{l}_coxa:pitch")], 10)[:n]; d_ = cx - COXA_N[s]; hp = 30.0 * clip01(np.abs(d_) / HP_SPAN)
        on = FT[:, i] > 0.05; tact = np.zeros(n); last = -10 ** 9
        for t in range(n):
            if on[t] and (t == 0 or not on[t - 1]): last = t
            tact[t] = (100.0 if t - last < 30 else 20.0) if on[t] else 0.0
        R = dict(claw_50=100.0 * clip01(k / 60.0), claw_51=100.0 * clip01(-k / 60.0), hook_39=100.0 * clip01(om / 300.0), hook_41=100.0 * clip01(-om / 300.0),
                 hp=hp, hp_pro=np.where(d_ < 0, hp, 0.0), hp_ret=np.where(d_ > 0, hp, 0.0), load=15.0 * np.clip(FT[:, i] / F_STAND, 0.0, 2.0), tact=tact)
        out[l] = {c: v[T0:] for c, v in R.items()}
    return out


def swing(D, kind):
    if kind == "kd": return D["kin_swing"].astype(bool)[T0:]
    FT = D["tarsal_force"].astype(float); sm = np.stack([np.convolve(FT[:, i], np.ones(5) / 5, "same") for i in range(6)], 1); off = sm <= 0.05
    sw = np.zeros_like(off)
    for i in range(6):
        x = np.concatenate([[0], off[:, i].astype(int), [0]]); a = np.flatnonzero(np.diff(x) == 1); b = np.flatnonzero(np.diff(x) == -1)
        for a_, b_ in zip(a, b):
            if b_ - a_ >= 10: sw[a_:b_, i] = True
    return sw[T0:]


def cyc(sw):
    ph = np.full(len(sw), np.nan); on = np.flatnonzero(np.diff(sw.astype(int)) == 1) + 1
    for a, b in zip(on[:-1], on[1:]): ph[a:b] = (np.arange(b - a) + 0.5) / (b - a)
    return ph, on


def measure(prefix, kind):
    D = np.load(prefix + ".npz", allow_pickle=True); S = senses(D); SW = swing(D, kind); n = min(len(SW), len(S["lf"]["load"]))
    P, NC = pools(prefix, T0 // 10); nfr = min(n // 10, len(P["lf"]["pro"]))
    res = {}
    for i, l in enumerate(LEG6):
        sw = SW[:n, i]; ph, on = cyc(sw); ok = ~np.isnan(ph); L = dict(steps_hz=len(on) / (n / 1000.0), swing_frac=float(sw.mean()))
        for c in CL:
            r = S[l][c][:n]
            L[c] = dict(mean=float(r.mean()), sw=float(r[sw].mean()) if sw.any() else np.nan, st=float(r[~sw].mean()) if (~sw).any() else np.nan, frac_on=float((r > 0.5).mean()))
            if ok.sum() > 100 and r[ok].sum() > 0:
                z = (r[ok] * np.exp(2j * np.pi * ph[ok])).sum() / r[ok].sum(); bins = np.floor(ph[ok] * 18).astype(int)
                prof = np.bincount(bins, weights=r[ok], minlength=18) / np.maximum(np.bincount(bins, minlength=18), 1)
                L[c].update(ph=float(np.degrees(np.angle(z)) % 360), vs=float(abs(z)), peak=float((np.argmax(prof) + 0.5) * 20), prof=prof.tolist())
            # the pools against this sense, 10 ms frames
            rf = r[: nfr * 10].reshape(nfr, 10).mean(1)
            for p in ("pro", "rem", "lev", "dep"):
                y = P[l][p][:nfr]
                if y.sum() < 20 or rf.std() == 0: continue
                lags, cc = xcorr(rf, y); k = int(np.nanargmax(np.abs(cc)))
                L[c][f"x_{p}"] = (float(cc[15]), float(cc[k]), int(lags[k] * 10))
        # the pools themselves in the cycle
        for p in ("pro", "rem", "lev", "dep"):
            y = np.repeat(P[l][p][:nfr], 10)[:n]; okp = ok[: len(y)]
            if y[okp].sum() >= 20:
                z = (y[okp] * np.exp(2j * np.pi * ph[: len(y)][okp])).sum() / y[okp].sum(); L[f"pool_{p}"] = dict(ph=float(np.degrees(np.angle(z)) % 360), vs=float(abs(z)), hz=float(y.sum() / max(NC[l][p], 1) / (len(y) / 1000.0) / 10.0))
            else: L[f"pool_{p}"] = dict(ph=np.nan, vs=np.nan, hz=float(y.sum() / max(NC[l][p], 1) / (len(y) / 1000.0) / 10.0))
        res[l] = L
    return res


def med(vals):
    v = [x for x in vals if x is not None and np.isfinite(x)]; return float(np.median(v)) if v else np.nan


def circ_med(vals):
    v = [x for x in vals if x is not None and np.isfinite(x)]
    return float(np.degrees(np.angle(np.exp(1j * np.radians(v)).mean())) % 360) if v else np.nan


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--json", default="")
    ap.add_argument("--runs", default="", help="name=prefix:kind,... (kind kd | deaf | body) in place of the built-in lists; the first kd arm is the sense reference")
    ap.add_argument("--tonic", default="", help="a run prefix: print (and with --out, write) each body row's mean rate per leg after the warm-up, Hz, keyed row_leg as body_loop's state is")
    ap.add_argument("--out", default=""); a = ap.parse_args()
    if a.tonic:
        D = np.load(a.tonic + ".npz", allow_pickle=True); S = senses(D); ROW = dict(claw_50="claw_e", claw_51="claw_f", hook_39="hook_f", hook_41="hook_e", hp="hp", load="load", tact="tact")
        out = {f"{ROW[c]}_{l}": float(S[l][c].mean()) for l in LEG6 for c in ROW}
        print(json.dumps(out, indent=1))
        if a.out: json.dump(out, open(a.out, "w"), indent=1)
        return
    lists = (("listening", LISTEN, "kd"), ("deaf", DEAF, "kd"), ("standing", STAND, "body"))
    if a.runs:
        parsed = [(x.split("=")[0], x.split("=")[1].rsplit(":", 1)) for x in a.runs.split(",")]
        G = {"kd": "listening", "deaf": "deaf", "body": "standing"}
        lists = tuple((g, [(n, pk[0]) for n, pk in parsed if G[pk[1]] == g], "body" if g == "standing" else "kd") for g in ("listening", "deaf", "standing"))
    groups = {"listening": [], "standing": [], "deaf": []}; allres = {}
    for g, lst, kind in lists:
        for name, pre in lst:
            if not os.path.exists(pre + ".npz"): print("missing", pre, file=sys.stderr); continue
            r = measure(pre, kind); groups[g].append(r); allres[name] = r; print("done", name, file=sys.stderr)
    # the senses of the imposed body are the same in every kin-drive arm (position control from one clip); the first arm is the reference
    LREF = groups["listening"][0] if groups["listening"] else (groups["deaf"] or groups["standing"])[0]
    print("## A. each sense in the leg's step cycle (0 deg = lift-off). listening = the imposed real step (kd_ex_walk); standing = median of",
          len(groups["standing"]), "standing runs (s11 best x2, s10 best, the s10 re-test x9)\n")
    print("per cell: mean Hz | swing Hz / stance Hz | rate-weighted phase deg (VS) | peak bin deg\n")
    for c in CL:
        print(f"\n### {c}\n\n| run | " + " | ".join(LEG6) + " |\n|---|" + "---|" * 6)
        for gname, rs in (("listening", [LREF]), ("standing", groups["standing"])):
            cells = []
            for l in LEG6:
                m = med([r[l][c]["mean"] for r in rs]); s1 = med([r[l][c]["sw"] for r in rs]); s0 = med([r[l][c]["st"] for r in rs])
                ph = circ_med([r[l][c].get("ph") for r in rs]); vs = med([r[l][c].get("vs") for r in rs]); pk = circ_med([r[l][c].get("peak") for r in rs])
                cells.append(f"{m:.1f} | {s1:.1f} / {s0:.1f} | {ph:.0f} ({vs:.2f}) | {pk:.0f}".replace("|", "·"))
            print(f"| {gname} | " + " | ".join(cells) + " |")
    print("\n## B. the step itself: steps per s, swing fraction; and the pools' phase in the step (deg, VS), Hz per cell\n")
    print("| run | " + " | ".join(LEG6) + " |\n|---|" + "---|" * 6)
    for gname, rs in (("listening", groups["listening"]), ("standing", groups["standing"]), ("deaf", groups["deaf"])):
        print(f"| {gname} steps/s, swing frac | " + " | ".join(f"{med([r[l]['steps_hz'] for r in rs]):.1f}, {med([r[l]['swing_frac'] for r in rs]):.2f}" for l in LEG6) + " |")
        for p in ("pro", "rem", "lev", "dep"):
            print(f"| {gname} {p} | " + " | ".join(f"{circ_med([r[l]['pool_' + p]['ph'] for r in rs]):.0f} ({med([r[l]['pool_' + p]['vs'] for r in rs]):.2f}), {med([r[l]['pool_' + p]['hz'] for r in rs]):.1f} Hz" for l in LEG6) + " |")
    print("\n## C. each pool against each sense's rate (10 ms frames): r at lag 0 / r at the extreme (lag ms, + = pool follows). listening = median of the",
          len(groups["listening"]), "kin-drive arms; deaf = the same imposed body, senses computed but not delivered; standing = median of the standing runs\n")
    for p in ("pro", "rem", "lev", "dep"):
        print(f"\n### {p}\n\n| sense | group | " + " | ".join(LEG6) + " |\n|---|---|" + "---|" * 6)
        for c in CL:
            for gname, rs in (("listening", groups["listening"]), ("deaf", groups["deaf"]), ("standing", groups["standing"])):
                cells = []
                for l in LEG6:
                    xs = [r[l][c].get(f"x_{p}") for r in rs]; xs = [x for x in xs if x is not None]
                    cells.append("-" if not xs else f"{med([x[0] for x in xs]):+.2f} / {med([x[1] for x in xs]):+.2f} ({med([x[2] for x in xs]):+.0f})")
                print(f"| {c} | {gname} | " + " | ".join(cells) + " |")
    if a.json: json.dump(allres, open(a.json, "w"), default=float)


if __name__ == "__main__":
    main()
