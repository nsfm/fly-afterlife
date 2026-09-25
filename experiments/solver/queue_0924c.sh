#!/bin/sh
# s9 relaunched on v5 (21:05): v4 + the lean penalty; seeded from the push probe's pushexc x4; 4 h. rendered at its end.
cd /home/nate/code/fly-afterlife
uv run python experiments/solver/run.py --name s9 --hours 4 --lift-rule fine --objective v5 --cma-seed 5 --sigma0 0.2 --start-from probe_push --concurrent 16 --threads 1 > experiments/solver/runs/s9/stdout.log 2>&1
sh experiments/solver/render_best.sh s9 >> experiments/solver/runs/s9/stdout.log 2>&1
