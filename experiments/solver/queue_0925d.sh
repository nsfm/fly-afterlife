#!/bin/sh
# after s13 ends: the contact state's probe (REVIEW_SENSES_PHYSICS R2) on s11's best, flat and on blocks, with its phase read
cd /home/nate/code/fly-afterlife; Q=experiments/solver/runs/queue_0925d.log
until grep -q "^SOLVER s13 .* end:" experiments/solver/runs/s13/log.txt; do sleep 60; done; sleep 300   # the render
echo "$(date) contact probe start" >> $Q
T="--terrain blocks:1.3:0.1:0.2:0"
uv run python experiments/solver/probe.py --from s11 --objective v5 --name probe_contact --flags "hyst:--contact hyst;hyst_unload:--contact hyst --untyped-enc unload;hyst_su:--contact hyst --hp-side split --untyped-enc unload;blocks:$T;blocks_hyst:$T --contact hyst;blocks_hyst_unload:$T --contact hyst --untyped-enc unload;blocks_hyst_su:$T --contact hyst --hp-side split --untyped-enc unload" > experiments/solver/runs/probe_contact.log 2>&1
uv run python experiments/solver/review_senses_probe.py probe_contact --legs > experiments/solver/runs/probe_contact_phase.log 2>&1
echo "$(date) contact probe end" >> $Q
