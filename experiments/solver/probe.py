"""probe.py - one gain at a time on top of a run's best vector, scored, no CMA (the review of 09-24, section E: probe before searching).

    uv run python experiments/solver/probe.py --from s6 --sets pushexc,pushinh,pushMN --gains 0.25,2,4,8,16 --objective v4 --name probe_push
    uv run python experiments/solver/probe.py --from s6 --grid "pushexc:1,2,2.8,4;pushMN:1.4,2,2.8" --objective v5 --name probe_p2      # a cross

every (set, gain) pair is the base vector with that one gain replaced; the base itself runs too. two seeds each, --concurrent body runs at
once, the same body stack as the solver's. prints one row per candidate: the v4 total and its parts, the weight on the feet, the speed,
the rocking, the extensor and depressor rates. NOT A RESULT: a probe of the levers.
"""
import os, sys, json, time, argparse, subprocess, threading, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); os.chdir(os.path.dirname(os.path.dirname(HERE)))
from solver import params as PR, objective as OB
ap = argparse.ArgumentParser(); ap.add_argument("--from", dest="base", required=True); ap.add_argument("--sets", default="", help="one gain at a time: set,set,..."); ap.add_argument("--flags", default="", help="tag:--x v --y w;tag2:...: the base vector with raw body flags appended (argparse takes the last)"); ap.add_argument("--vectors", default="", help="run:tag,tag: re-run those evaluations' vectors (no base)"); ap.add_argument("--single", default="", help="one at a time with per-set values: set1:g,g;set2:g,g (pic_g and dng100_hz take their physical values)"); ap.add_argument("--grid", default="", help="a full cross: set1:g,g,g;set2:g,g (every combination, the base added)"); ap.add_argument("--gains", default="0.25,2,4,8,16")
ap.add_argument("--objective", default="v4"); ap.add_argument("--name", required=True); ap.add_argument("--seeds", default="11,12"); ap.add_argument("--seconds", type=float, default=20.0); ap.add_argument("--concurrent", type=int, default=16)
args = ap.parse_args(); RUN = os.path.join(HERE, "runs", args.name); os.makedirs(RUN, exist_ok=True)
base = json.load(open(os.path.join(HERE, "runs", args.base, "best.json")))["params"]; base = PR.decode(PR.encode(base))   # fills the sets the base run lacked at x1
cands = [("base", base)]
if args.vectors:   # run:tag,tag,...: those evaluations' full vectors from the run's evals.jsonl (the review's re-test of the top k on fresh seeds)
    run, tags = args.vectors.split(":"); recs = {r["tag"]: r for r in (json.loads(l) for l in open(os.path.join(HERE, "runs", run, "evals.jsonl")) if l.strip())}
    cands = [(f"{run}_{t}", PR.decode(PR.encode(recs[t]["params"]))) for t in tags.split(",")]
if args.sets: cands += [(f"{st}_x{g:g}", dict(base, **{st: float(g)})) for st in args.sets.split(",") for g in map(float, args.gains.split(","))]
if args.single: cands += [(f"{a.split(':')[0]}_x{float(g):g}", dict(base, **{a.split(":")[0]: float(g)})) for a in args.single.split(";") for g in a.split(":")[1].split(",")]
if args.grid:
    import itertools; axes = [(a.split(":")[0], [float(x) for x in a.split(":")[1].split(",")]) for a in args.grid.split(";")]
    for combo in itertools.product(*[v for _, v in axes]):
        cands.append(("_".join(f"{n}_x{g:g}" for (n, _), g in zip(axes, combo)), dict(base, **{n: float(g) for (n, _), g in zip(axes, combo)})))
extra = {}
if args.flags:
    for a in args.flags.split(";"): t, fl = a.split(":", 1); extra[t] = fl.split(); cands.append((t, dict(base)))
SEEDS = [int(s) for s in args.seeds.split(",")]; jobs = []
for tag, p in cands:
    csv = os.path.join(RUN, f"PROBE_{tag}.csv"); PR.write_csv(p, csv, f"PROBE_{args.name}_{tag}")
    for sd in SEEDS: jobs.append((tag, sd, PR.body_flags(p, csv, sd, args.seconds, os.path.join(RUN, f"PROBE_{tag}_s{sd}")) + extra.get(tag, []), os.path.join(RUN, f"PROBE_{tag}_s{sd}")))
sem = threading.Semaphore(args.concurrent); env = dict(os.environ, NUMBA_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"); out = {}
def one(j):
    tag, sd, flags, o = j
    with sem:
        if not os.path.exists(o + ".npz"):
            with open(o + ".log", "w") as f: subprocess.run(["uv", "run", "python", "experiments/body_loop.py"] + flags, stdout=f, stderr=subprocess.STDOUT, env=env, timeout=2400)
    try:
        R = OB.read_body(o, "fine"); S = OB.score(R, args.objective)
        C = np.load(o + ".cells.npz", allow_pickle=True); ty = C["type"].astype(str); hz = C["frames"].astype(float)[20:].mean(0) * 100
        ext = float(np.median(hz[ty == "Ti extensor MN"])) if (ty == "Ti extensor MN").any() else float("nan"); dep = float(np.median(hz[np.isin(ty, ["Tr extensor MN", "Sternotrochanter MN"])]))
        out[(tag, sd)] = dict(total=S["total"], M=S["M"], feet=S["feet_share"], step=S["step"], stance=S["stance"], coord=S["coord"], prog=S["prog"], wob=max(R["pitch_sd"], R["roll_sd"]), lean=S.get("lean", float("nan")), mn=S["pen_mn"], fell=S["fell"], fwd=R["speed_fwd"], ext=ext, dep=dep)
    except Exception as e: out[(tag, sd)] = dict(error=str(e)[:80])
t0 = time.time(); th = [threading.Thread(target=one, args=(j,)) for j in jobs]
for t in th: t.start()
for t in th: t.join()
print(f"PROBE {args.name} from {args.base}'s best, objective {args.objective}, {len(cands)} candidates x {len(SEEDS)} seeds, {time.time() - t0:.0f} s; NOT A RESULT")
print(f"{'candidate':14s} {'total':>6s} {'M':>5s} {'feet/W':>6s} {'step':>5s} {'stance':>6s} {'coord':>5s} {'prog':>5s} {'fwd':>5s} {'wob':>5s} {'lean':>5s} {'ext Hz':>6s} {'dep Hz':>6s} {'fell':>4s}")
for tag, _ in cands:
    rs = [out[(tag, sd)] for sd in SEEDS if "error" not in out.get((tag, sd), {"error": 1})]
    if not rs: print(f"{tag:14s} failed: {[out.get((tag, sd)) for sd in SEEDS]}"); continue
    m = lambda k: float(np.mean([r[k] for r in rs]))
    print(f"{tag:14s} {m('total'):6.3f} {m('M'):5.2f} {m('feet'):6.2f} {m('step'):5.2f} {m('stance'):6.2f} {m('coord'):5.2f} {m('prog'):5.2f} {m('fwd'):5.2f} {m('wob'):5.1f} {m('lean'):5.1f} {m('ext'):6.1f} {m('dep'):6.1f} {int(sum(r['fell'] for r in rs)):4d}")
json.dump({f"{k[0]}_s{k[1]}": v for k, v in out.items()}, open(os.path.join(RUN, "probe.json"), "w"), indent=1, default=float)
