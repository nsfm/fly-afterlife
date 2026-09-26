#!/bin/sh
# s15 (09-26 01:25, nate: "a fresh solver run that doesn't carry the burden of our earlier gaps"): from the file's own vector, every gain
# searched from x1 (the three timing sets and coordC included), the honest reads on (mild blocks, the contact state, the plates split by
# side, the unloading row, the pads released by the swing command at a fly's grip), objective v5, popsize 16, sigma 0.12, stall rule, 4 h.
cd /home/nate/code/fly-afterlife; Q=experiments/solver/runs/queue_0926a.log; mkdir -p experiments/solver/runs/s15
echo "$(date) s15 start" >> $Q
uv run python experiments/solver/run.py --name s15 --hours 4 --lift-rule fine --objective v5 --cma-seed 71 --sigma0 0.12 --popsize 16 \
  --bounds pushMN:1:6,coordI:1:8,pushdep:1:6,pushext:1:6 --stall 10:0.03 --min-sigma 0.02 \
  --body-extra "--terrain blocks:1.3:0.1:0.2:0 --contact hyst --hp-side split --untyped-enc unload --adhesion swing --adhesion-gain 10" --run-timeout 3000 --concurrent 16 --threads 1 > experiments/solver/runs/s15/stdout.log 2>&1
echo "$(date) s15 end" >> $Q; sh experiments/solver/render_best.sh s15 >> $Q 2>&1
