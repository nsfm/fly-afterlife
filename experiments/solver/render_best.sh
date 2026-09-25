#!/bin/sh
# render a solver run's best-so-far vector with video, real speed and a fifth speed: sh experiments/solver/render_best.sh s3
# the clip is a SOLVER output, not a result (docs/SOLVER.md)
cd /home/nate/code/fly-afterlife
N=${1:-s1}; R=experiments/solver/runs/$N; F=$R/SOLVER_${N}_best_flags.txt; TAG=${N}_$(grep -o "g[0-9]*_c[0-9]*" $F | head -1); CMD=$(grep "^uv run" $F | sed 's/--no-video//')
echo "rendering $TAG"; $CMD --seconds 20 --seed 11 --fps 30 --out world/body/loop/solver_best_$TAG > $R/render.log 2>&1
$CMD --seconds 20 --seed 11 --fps 30 --playback-speed 0.2 --out world/body/loop/solver_best_${TAG}_slow >> $R/render.log 2>&1
grep -i "standing? feet\|done in" $R/render.log | head -2 | cut -c1-160; ls world/body/loop/solver_best_$TAG*.mp4
