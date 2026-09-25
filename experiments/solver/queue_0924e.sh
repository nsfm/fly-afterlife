#!/bin/sh
# the night of 09-24 (22:55): s11 from the mean of s10's top three (popsize 16, sigma 0.08, stall rule, 4 h cap); then a probe of the
# stance-timing sets if runs/night_probe.sh exists by then (written when the timing review reports); then s12, a wide throw from the
# file's vector with pushMN x2.8 and coordI x2.8 preset. each rendered at its end. logs: runs/<name>/log.txt, runs/queue_0924e.log.
cd /home/nate/code/fly-afterlife; Q=experiments/solver/runs/queue_0924e.log
uv run python - <<'PY'
import json, os, sys, numpy as np; sys.path.insert(0, "experiments"); from solver import params as PR
recs = [json.loads(l) for l in open("experiments/solver/runs/s10/evals.jsonl") if l.strip()]; top = sorted(recs, key=lambda r: -r["total"])[:3]
U = np.mean([PR.encode(r["params"]) for r in top], 0); p = PR.decode(U); os.makedirs("experiments/solver/runs/s10_top3", exist_ok=True)
json.dump(dict(SOLVER="s10_top3", NOT_A_RESULT="the mean (in the cube) of s10's top three: the start for s11", tag="mean3", total=float(np.mean([r["total"] for r in top])), params=p), open("experiments/solver/runs/s10_top3/best.json", "w"), indent=1)
q = PR.decode(PR.u_file()); q.update(pushMN=2.8, coordI=2.8); os.makedirs("experiments/solver/runs/file_push", exist_ok=True)
json.dump(dict(SOLVER="file_push", NOT_A_RESULT="the file's vector with pushMN x2.8 and coordI x2.8: the start for s12", tag="file_push", total=None, params=q), open("experiments/solver/runs/file_push/best.json", "w"), indent=1)
print("s11 start:", PR.describe(p)); print("s12 start:", PR.describe(q))
PY
run() { N=$1; shift; mkdir -p experiments/solver/runs/$N; echo "$(date) $N start" >> $Q; uv run python experiments/solver/run.py --name $N "$@" --lift-rule fine --objective v5 --concurrent 16 --threads 1 > experiments/solver/runs/$N/stdout.log 2>&1; echo "$(date) $N end" >> $Q; sh experiments/solver/render_best.sh $N >> $Q 2>&1; }
run s11 --hours 4 --cma-seed 31 --sigma0 0.08 --popsize 16 --start-from s10_top3 --freeze hold13A,cmdinh,release,levMN_f,levMN_h,pushdep,pushext,coordC --bounds pushMN:1:6,coordI:1:8,levinh:2:16,subnet:1:16 --stall 10:0.03 --min-sigma 0.02
if [ -f experiments/solver/runs/night_probe.sh ]; then echo "$(date) night probe start" >> $Q; sh experiments/solver/runs/night_probe.sh >> $Q 2>&1; echo "$(date) night probe end" >> $Q; fi
run s12 --hours 4 --cma-seed 41 --sigma0 0.12 --popsize 16 --start-from file_push --freeze pushdep,pushext,coordC --bounds pushMN:1:6,coordI:1:8,pushdep:1:6,pushext:1:6 --stall 10:0.03 --min-sigma 0.02
echo "$(date) queue done" >> $Q
