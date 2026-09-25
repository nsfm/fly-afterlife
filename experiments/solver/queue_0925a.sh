#!/bin/sh
# s12 relaunched (09-24 23:58) after its bounds-on-a-frozen-name crash: the wide throw from the file's vector with pushMN x2.8 and
# coordI x2.8 preset; the timing sets frozen at x1 (the night probe: swing / stance hurt or fall at x2-4, stancegate moves nothing).
cd /home/nate/code/fly-afterlife; Q=experiments/solver/runs/queue_0925a.log; mkdir -p experiments/solver/runs/s12
echo "$(date) s12 start" >> $Q
uv run python experiments/solver/run.py --name s12 --hours 4 --lift-rule fine --objective v5 --cma-seed 41 --sigma0 0.12 --popsize 16 --start-from file_push \
  --freeze pushdep,pushext,coordC,swing,stancegate,stance --bounds pushMN:1:6,coordI:1:8 --stall 10:0.03 --min-sigma 0.02 --concurrent 16 --threads 1 > experiments/solver/runs/s12/stdout.log 2>&1
echo "$(date) s12 end" >> $Q; sh experiments/solver/render_best.sh s12 >> $Q 2>&1
