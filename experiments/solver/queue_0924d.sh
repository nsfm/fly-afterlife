#!/bin/sh
# s10 (docs/REVIEW_SOLVER_SEQUENCE.md step 5, 09-24 21:30): waits for P5 (lift x coordI on the standing vector), takes its best as the start,
# searches eight gains with the rest frozen at the start's values, small step, stall rule, 3 h cap; renders the best at the end.
cd /home/nate/code/fly-afterlife; Q=experiments/solver/runs/queue_0924d.log
until grep -q "^PROBE probe_p5\|Traceback" experiments/solver/runs/probe_p5.log; do sleep 15; done
uv run python - <<'PY'
import json, numpy as np
R = "experiments/solver/runs/probe_p5"; out = json.load(open(f"{R}/probe.json")); tags = sorted({k.rsplit("_s", 1)[0] for k in out})
best = max(tags, key=lambda t: np.mean([out[f"{t}_s{s}"]["total"] for s in (11, 12) if "total" in out.get(f"{t}_s{s}", {})] or [-1]))
tot = float(np.mean([out[f"{best}_s{s}"]["total"] for s in (11, 12)]))
import sys; sys.path.insert(0, "experiments"); from solver import params as PR
base = PR.decode(PR.encode(json.load(open("experiments/solver/runs/probe_p2/best.json"))["params"]))
p = dict(base); [p.__setitem__(a.rsplit("_x", 1)[0], float(a.rsplit("_x", 1)[1])) for a in best.split("_") if False]
# the tag is name_xg_name_xg...; parse it
parts = best.split("_x"); names = [parts[0]] + [q.split("_", 1)[1] for q in parts[1:-1]]; vals = [float(q.split("_", 1)[0]) for q in parts[1:]]
if best != "base": p.update(dict(zip(names, vals)))
json.dump(dict(SOLVER="probe_p5", NOT_A_RESULT="P5's best: the start for s10", tag=best, total=tot, params=p), open(f"{R}/best.json", "w"), indent=1)
print("s10 start:", best, round(tot, 3), PR.describe(p))
PY
echo "$(date) s10 start" >> $Q; mkdir -p experiments/solver/runs/s10
uv run python experiments/solver/run.py --name s10 --hours 3 --lift-rule fine --objective v5 --cma-seed 21 --sigma0 0.06 --popsize 8 --start-from probe_p5 \
  --freeze hold13A,cmdinh,release,levMN_f,levMN_h,pushdep,pushext,coordC --bounds pushMN:1:6,coordI:1:8,levinh:2:16,subnet:1:16 --stall 12:0.03 --min-sigma 0.02 \
  --concurrent 16 --threads 1 > experiments/solver/runs/s10/stdout.log 2>&1
echo "$(date) s10 end" >> $Q; sh experiments/solver/render_best.sh s10 >> $Q 2>&1
