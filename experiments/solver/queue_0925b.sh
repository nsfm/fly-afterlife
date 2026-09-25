#!/bin/sh
# after s12 ends (09-25 02:10): the sensory plan's S1 (the sense scales one at a time on s11's best) and S3 (the listening rig at s11's
# gains, one sense class off at a time). docs/PROPOSAL_SENSORY_PLAN.md section 4.
cd /home/nate/code/fly-afterlife; Q=experiments/solver/runs/queue_0925b.log
until grep -q "^SOLVER s12 .* end:" experiments/solver/runs/s12/log.txt; do sleep 60; done; sleep 240   # let s12's render finish
echo "$(date) S1 start" >> $Q
uv run python experiments/solver/probe.py --from s11 --objective v5 --name probe_senses --flags "hp_0:--hp-hz 0;hp_60:--hp-hz 60;load_0:--leg-load-hz 0;load_30:--leg-load-hz 30;lead:--load-deriv 1;lag:--load-deriv -1;hook_0:--hook-hz 0;tact_0:--tactile-hz 0;claw_50:--claw-hz 50" > experiments/solver/runs/probe_senses.log 2>&1
uv run python experiments/solver/review_senses_probe.py probe_senses --legs > experiments/solver/runs/probe_senses_phase.log 2>&1
echo "$(date) S1 end; S3 start" >> $Q
uv run python - <<'PY'
import json, os, subprocess, sys, threading; sys.path.insert(0, "experiments"); from solver import params as PR
p = PR.decode(PR.encode(json.load(open("experiments/solver/runs/s11/best.json"))["params"])); csv = "experiments/solver/runs/s11/SOLVER_s11_best.csv"
arms = {"kd11": [], "kd11_deaf": ["--loop", "off"], "kd11_hp0": ["--hp-hz", "0"], "kd11_load0": ["--leg-load-hz", "0"], "kd11_tact0": ["--tactile-hz", "0"], "kd11_claw0": ["--claw-hz", "0"], "kd11_hook0": ["--hook-hz", "0"]}
env = dict(os.environ, NUMBA_NUM_THREADS="1", OMP_NUM_THREADS="1")
def one(n, ex):
    fl = PR.body_flags(p, csv, 11, 20.0, f"world/body/loop/{n}") + ["--kin-drive", "spotlight"] + ex
    with open(f"world/body/loop/{n}.log", "w") as f: subprocess.run(["uv", "run", "python", "experiments/body_loop.py"] + fl, stdout=f, stderr=subprocess.STDOUT, env=env, timeout=2400)
th = [threading.Thread(target=one, args=(n, ex)) for n, ex in arms.items()]; [t.start() for t in th]; [t.join() for t in th]
PY
uv run python experiments/solver/review_senses_phase.py --runs "kd11=world/body/loop/kd11:kd,kd11_deaf=world/body/loop/kd11_deaf:deaf,kd11_hp0=world/body/loop/kd11_hp0:kd,kd11_load0=world/body/loop/kd11_load0:kd,kd11_tact0=world/body/loop/kd11_tact0:kd,kd11_claw0=world/body/loop/kd11_claw0:kd,kd11_hook0=world/body/loop/kd11_hook0:kd" > experiments/solver/runs/listen_s11_phase.log 2>&1
echo "$(date) S3 end" >> $Q
