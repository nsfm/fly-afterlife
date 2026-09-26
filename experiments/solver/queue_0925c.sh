#!/bin/sh
# s13 (09-25 18:15): the first search on the ground. from s11's best (the basin that stands with its senses on blocks), objective v5 on
# 1.3 mm blocks of 0.1-0.2 mm, the same eight gains as s10 / s11, sigma 0.06, stall rule, 3 h cap; rendered on the blocks at its end.
cd /home/nate/code/fly-afterlife; Q=experiments/solver/runs/queue_0925c.log; mkdir -p experiments/solver/runs/s13
echo "$(date) s13 start" >> $Q
uv run python experiments/solver/run.py --name s13 --hours 3 --lift-rule fine --objective v5 --cma-seed 51 --sigma0 0.06 --popsize 8 --start-from s11 \
  --freeze hold13A,cmdinh,release,levMN_f,levMN_h,pushdep,pushext,coordC,swing,stancegate,stance --bounds pushMN:1:6,coordI:1:8,levinh:2:16,subnet:1:16 --stall 10:0.03 --min-sigma 0.02 \
  --body-extra "--terrain blocks:1.3:0.1:0.2:0" --run-timeout 3000 --concurrent 16 --threads 1 > experiments/solver/runs/s13/stdout.log 2>&1
echo "$(date) s13 end" >> $Q; sh experiments/solver/render_best.sh s13 >> $Q 2>&1
