#!/bin/sh
# the queue of 09-24, relaunched 18:05 after the machine froze at 13:00 (s3 at generation 91 of a 7 h budget, 4.4 h in). each run's
# driver log is runs/<name>/log.txt; its stdout runs/<name>/stdout.log; this script's marks runs/queue_0924.log. resumable: the same lines.
cd /home/nate/code/fly-afterlife; Q=experiments/solver/runs/queue_0924.log
run() { N=$1; shift; echo "$(date) $N start" >> $Q; uv run python experiments/solver/run.py --name $N "$@" --lift-rule fine --objective v2 --concurrent 16 --threads 1 > experiments/solver/runs/$N/stdout.log 2>&1; echo "$(date) $N end" >> $Q; sh experiments/solver/render_best.sh $N >> $Q 2>&1; }
mkdir -p experiments/solver/runs/s5
run s3 --hours 2.6 --cma-seed 7 --sigma0 0.35                      # the rest of s3's seven hours: explore from the file's vector under v2
run s4 --hours 5 --cma-seed 3 --sigma0 0.2 --start-from s1         # s1's basin under v2: does it survive once pinned legs and rocking cost
run s5 --hours 5 --cma-seed 11 --sigma0 0.5                        # a wide throw from the file's vector, another seed
echo "$(date) queue done" >> $Q
