#!/bin/sh
# the second queue of 09-24 (18:55): objective v3 (progress = speed / 8 mm/s), three four-hour runs from three starts. nate: the long runs
# plateau on a strategy anyway, redirect sooner. s3 stopped at generation 94 (+0.477 under v2, resumable on v2); s4 / s5 never ran.
cd /home/nate/code/fly-afterlife; Q=experiments/solver/runs/queue_0924b.log
run() { N=$1; shift; mkdir -p experiments/solver/runs/$N; echo "$(date) $N start" >> $Q; uv run python experiments/solver/run.py --name $N "$@" --lift-rule fine --objective v3 --concurrent 16 --threads 1 > experiments/solver/runs/$N/stdout.log 2>&1; echo "$(date) $N end" >> $Q; sh experiments/solver/render_best.sh $N >> $Q 2>&1; }
run s6 --hours 4 --cma-seed 7 --sigma0 0.25 --start-from s3     # s3's basin (steady, the knee locked): can it find the push
run s7 --hours 4 --cma-seed 3 --sigma0 0.2 --start-from s1      # s1's basin (1.6 mm/s already, rocking): the same question from the other side
run s8 --hours 4 --cma-seed 11 --sigma0 0.5                     # a wide throw from the file's vector
echo "$(date) queue done" >> $Q
