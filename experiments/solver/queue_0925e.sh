#!/bin/sh
# s14 (09-25 20:45): the search with the honest reads on, rather than the reads switched on under a vector fitted without them: from
# s11's best, v5 on mild blocks, the contact state, the plates split by side, the untyped cells driven by unloading, the pads released
# by the swing command at a fly's grip; the same eight gains, sigma 0.06, stall rule, 3 h cap; rendered with the same stack at its end.
cd /home/nate/code/fly-afterlife; Q=experiments/solver/runs/queue_0925e.log; mkdir -p experiments/solver/runs/s14
echo "$(date) s14 start" >> $Q
uv run python experiments/solver/run.py --name s14 --hours 3 --lift-rule fine --objective v5 --cma-seed 61 --sigma0 0.06 --popsize 8 --start-from s11 \
  --freeze hold13A,cmdinh,release,levMN_f,levMN_h,pushdep,pushext,coordC,swing,stancegate,stance --bounds pushMN:1:6,coordI:1:8,levinh:2:16,subnet:1:16 --stall 10:0.03 --min-sigma 0.02 \
  --body-extra "--terrain blocks:1.3:0.1:0.2:0 --contact hyst --hp-side split --untyped-enc unload --adhesion swing --adhesion-gain 10" --run-timeout 3000 --concurrent 16 --threads 1 > experiments/solver/runs/s14/stdout.log 2>&1
echo "$(date) s14 end" >> $Q; sh experiments/solver/render_best.sh s14 >> $Q 2>&1
