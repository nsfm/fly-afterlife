# review: the solver's objective against the live fly's replay (09-24, independent read)

scope: `experiments/solver/objective.py` (v1 / v2 / v3), `params.py` (the fourteen sets), the three bests (s1 g133_c02, s3 g079_c00, s6
g035_c05, both seeds each, from `runs/<run>/evals/<tag>/`), every evaluation in `runs/{s1,s3,s6}/evals.jsonl` (2,104 + 760 + 336), the
kinematic replay (`world/body/loop/kin_replay.npz`) and four pre-solver arms. no simulation was run; no existing file was changed. three
read-only scripts, all numbers below come from them:

    uv run python experiments/solver/review_yardstick.py --refs     # section A: every read, the replay beside the bests (and the arms)
    uv run python experiments/solver/review_yardstick.py --kept     # the balance reads against each other on the 60 kept candidate runs
    uv run python experiments/solver/review_evals.py                # sections B, C, E: every evaluation, the seed noise, v4 rescored
    uv run python experiments/solver/review_levers.py               # section D: what each set reaches in brain_cord.npz

s6 was still running when this was read (generation 41); its numbers are as of then.

## the findings, first

1. **the steady basins are steady because they sit on their hind legs.** 30-41 % of his weight is on leg segments that are not feet (the
   replay: 0.000). in s6's best the left hind leg's segments above the tarsus carry 1.9 uN and the right hind's 1.2-1.5 (of 10.05), some leg segment is
   loaded above 0.5 uN 78-81 % of the time, the thorax is at 0.69 mm (the replay: 1.34) and the knees move 3-9 deg (the replay: 46-72).
   across the 60 kept candidate runs, weight off the feet goes with LESS rocking (spearman -0.62). so a term that rewards steadiness
   and does nothing else pays for kneeling. the objective's only read of this is `stand` (feet / weight), worth 0.10 in v2 / v3 and
   linear: sitting on the hind tibiae costs s6 0.04. in s3 and s6 `stand` has a spearman of -0.01 and -0.18 with the total: the search
   gives it up on purpose.
2. **"balance", as the reads define it, is nearly done in s6 and is not what is missing.** s6's centre of mass is over its support
   polygon 93 % of the time (the replay 97 %), fewer than three feet are down 5 % of the time (the replay 1 %), pitch / roll sd are 4.1 /
   5.4 deg (the replay 1.5 / 2.5; the wobble term's free zone is 7). what is missing is support (the weight on the feet, the height) and
   push (0.48 mm/s against 10.6). both are the push side's job: the tibia extensors and the trochanter depressors hold the body up and
   drive it forward. in s6's evaluations the Ti extensors fire 0.46 Hz (median), the Tr extensors 0.00, the sternotrochanters 0.68. so
   "the limbs are active at a better intensity, we just need balance" is half right: the lift side is (every leg lifts 5-9 Hz), the
   push side is silent, and balance and push are one problem with one lever family.
3. **in every basin found so far, speed is rocking.** across the 60 kept runs, forward speed against max(pitch sd, roll sd): spearman
   +0.96; against the fraction of time with fewer than three feet down: +0.86. forward speed is 16-18 % of the thorax's absolute speed in
   every solver best (the replay: 74 %). s1's 1.6 mm/s was the lurch. any balance term added to these levers will be paid for in speed,
   until a lever makes speed out of extension.
4. **the stance band was calibrated on a different read than the one it scores.** v2 took "the replay's swing fractions 0.32-0.42" from
   the kin-drive's foot-velocity swing; the term scores time off the ground by the fine lift rule, on which the replay's legs read 0.41-0.49
   (front, middle) and 0.09-0.15 (hind). the replay scores 0.74 on its own stance term. and the replay's hind legs are a weak yardstick:
   18 / 15 ms swings and a 61 um clearance on the right, the body's fault (SEAM 09-23 14:32).
5. **the MN penalty is a constant tax.** 69-84 % of the 373 leg motor neurons are below 0.5 Hz in every one of the 3,200 evaluations
   (median 0.72-0.78 by run; the file's own vector is the same). the term takes 0.14-0.16 off every score, varies by a few hundredths,
   and its spearman with the total is -0.44 to +0.17: rank noise, and a standing incentive to wake any silent motor neuron. the part that
   guards physiology (above 60 Hz: median 0.3-2.7 % of cells) is worth keeping; the silent part is not.
6. **the score's seed noise is as large as the late gains.** the two seeds of one vector differ by a per-seed sd of 0.048 (s1), 0.023 (s3)
   and 0.021 (s6), so a two-seed mean carries 0.034 / 0.016 / 0.015. s1's move from 0.568 (generation 29) to 0.584 (generation 133) is half
   a noise sd; the 233 generations after 29 (1,864 evaluations, 89 % of its budget) bought nothing measurable. s6 was within 0.02 of its best by
   generation 12. at s6's basin one mm/s is worth 0.021 of v3's total: a speed change under ~0.7 mm/s is inside one noise sd.
7. **the sets fight each other, and three of s3's moves feed the push side's inhibitors.** by synapse count: `release` inhibits the push
   motor neurons (-2,911 synapses onto `pushMN` cells) and the middle / hind depressors (-124 / -129 per cell); `levinh` inhibits the push
   motor neurons as hard (-2,808) as it inhibits the levator motor neurons it is named for (-6,537 across the three levMN sets); `subnet`
   is half inhibitory (18 E, 18 I cells) and its net output onto `pushinh` is +9,742 (E) against -3,586 (I); `cmdinh` and `hold13A`
   inhibit `pushinh` (-5,178, -4,138). s3's basin cut cmdinh to x0.38 and hold13A to x0.27 and raised subnet to x4.5: three moves that
   each raise the push inhibitors, which is a wiring account of s3's silent extensors (a count, not a rate: the push inhibitors were not
   logged in s3 / s6).
8. **coordination (weight 0.30 in v1-v3, the largest) has no lever.** none of the left-right coupling pathway (AN19B009, IN19B005,
   IN19A011 / 012 / 001 / 016, IN19B003) or the 07B intersegmental cells is in a set. the bests earn 0.26-0.42 of it, mostly from the
   front pair's both-off ratio; the middle pair sits at independence in s3 and s6 (both-off x1.07-1.13, vector strength 0.08).

the v4 recommended in section C, in one line: **raw = M x (0.25 step + 0.25 stance + 0.20 coord + 0.30 progress), M = 0.5 + 0.5 x
ramp(feet / weight, 0.50 -> 0.95), the stance band re-taken from the replay's off-ground read, the wobble free zone tightened to 5 deg,
the silent-MN half of the MN penalty dropped, `stand` merged into M.** the replay scores 0.972 on it; the bests 0.26-0.32; the file's
standing arm 0.257. rescoring every stored evaluation, it picks in each run a candidate the run passed over, with 0.13-0.19 more of his
weight on his feet, at the same speed (s6) or at half to two-thirds of it (s3, s1).

## A. the yardstick, measured

**the window.** the replay's arrays run 12 s: 0-0.5 s the feet-down settle, 0.5-2.0 s the clip's first frame held still (pitch -5.5,
roll -3.3, 0.2 mm/s: the unnatural pose), from 2.0 s the replay. its first 0.5 s is the jump out of the held pose (speed 9.2 then 6.0 mm/s
against 10-14 afterwards). the clip loops every 1.873 s (the cut at frame 618 of 660; a 30 ms crossfade whose seam is 16.7 deg rms). the
window is **2.5-11.865 s: five whole loops**, so every part of the recording counts once. the arrays end with the replay (nothing is held at
the end in the saved run; the tail is not distinguishable from the middle in any read here). the solver runs: the objective's own window,
2.1-20 s. forward kinematics for the balance reads: the saved joint angles (every 10 ms) on the same NeuroMechFly model, placed by the
saved thorax position and quaternion; the check is that feet read as down sit at z 0.045-0.079 mm and feet read as up at 0.18-0.85.

**per leg** (the fine lift rule, the objective's; s1 / s3 / s6 as seed 11 / seed 12)

| read | leg | replay | s1 best | s3 best | s6 best |
|---|---|---|---|---|---|
| time off the ground | lf lm lh | .48 .49 .15 | .57/.53 .59/.66 .38/.26 | .23/.32 .39/.36 .27/.35 | .43/.45 .22/.23 .18/.17 |
| | rf rm rh | .41 .48 .09 | .46/.37 .75/.71 .31/.37 | .20/.22 .80/.79 .06/.07 | .32/.27 .47/.50 .06/.08 |
| lifts per s | lf lm lh | 11.1 11.6 6.6 | 7.7/7.7 8.0/7.0 7.0/6.2 | 6.0/7.4 6.8/6.5 5.6/6.9 | 7.9/8.4 5.5/5.9 5.2/4.4 |
| | rf rm rh | 11.0 11.2 4.4 | 8.9/7.1 6.8/7.0 6.9/7.7 | 5.0/5.1 5.7/6.7 1.7/2.4 | 7.1/7.0 8.5/8.6 2.0/3.0 |
| swing, median ms | lf lm lh | 42 39 18 | 66/53 78/92 52/39 | 35/40 49/48 36/36 | 50/46 33/34 28/31 |
| | rf rm rh | 37 39 15 | 40/40 99/100 38/42 | 33/33 116/76 27/27 | 37/32 50/55 19/22 |
| tarsal load share | lf lm lh | .13 .11 .21 | .15/.16 .13/.09 .22/.26 | .20/.16 .14/.17 .14/.13 | .12/.10 .18/.18 .18/.19 |
| | rf rm rh | .17 .15 .23 | .15/.17 .07/.08 .27/.24 | .15/.17 .03/.04 .34/.34 | .12/.14 .11/.10 .29/.28 |
| weight on non-foot segments, uN (s11) | lf lm lh rf rm rh | 0 0 0 0 0 0 | .71 .36 .35 .55 .43 .66 | .10 .37 1.91 .03 .13 .63 | .09 .30 1.90 .09 .51 1.18 |

**phase** (B's lift onsets in A's cycles: circular mean phase 0-1 / vector strength R / both-off time against independence; seed 11)

| pair | replay | s1 | s3 | s6 |
|---|---|---|---|---|
| lf-rf (contralateral) | 0.54 / 0.81 / x0.23 | 0.60 / 0.11 / x0.88 | 0.54 / 0.25 / x0.47 | 0.58 / 0.17 / x0.68 |
| lm-rm | 0.47 / 0.48 / x0.59 | 0.46 / 0.43 / x0.88 | 0.08 / 0.08 / x1.07 | 0.02 / 0.08 / x1.10 |
| lh-rh | 0.38 / 0.47 / x0.03 | 0.48 / 0.55 / x0.23 | 0.17 / 0.09 / x0.92 | 0.67 / 0.23 / x0.58 |
| lf-lm (ipsilateral) | 0.55 / 0.67 / x0.36 | 0.04 / 0.18 / x1.12 | 0.43 / 0.21 / x0.75 | 0.46 / 0.14 / x0.83 |
| lm-lh | 0.73 / 0.89 / x0.16 | 0.64 / 0.66 / x0.50 | 0.14 / 0.02 / x0.77 | 0.54 / 0.15 / x0.50 |
| rf-rm | 0.51 / 0.67 / x0.19 | 0.85 / 0.11 / x0.99 | 0.48 / 0.10 / x1.00 | 0.42 / 0.11 / x0.69 |
| rm-rh | 0.73 / 0.86 / x0.07 | 0.66 / 0.58 / x0.67 | 0.89 / 0.20 / x0.96 | 0.65 / 0.22 / x0.63 |
| lf-rm (tripod A) | 0.04 / 0.52 / x1.52 | 0.46 / 0.30 / x0.88 | 0.24 / 0.09 / x1.02 | 0.44 / 0.02 / x1.06 |
| rm-lh (tripod A) | 0.25 / 0.73 / x1.53 | 0.15 / 0.49 / x1.25 | 0.96 / 0.17 / x1.08 | 0.08 / 0.19 / x1.38 |
| rf-lm (tripod B) | 0.05 / 0.68 / x1.58 | 0.97 / 0.11 / x0.97 | 0.96 / 0.26 / x1.48 | 0.91 / 0.21 / x1.09 |
| lm-rh (tripod B) | 0.26 / 0.69 / x1.54 | 0.11 / 0.54 / x1.39 | 0.09 / 0.54 / x2.05 | 0.02 / 0.22 / x2.58 |

the replay is a tripod with the hind legs a quarter cycle late: the contralateral pairs antiphase (0.38-0.54) with the front pair
strongest (R 0.81), the ipsilateral front-middle antiphase (0.51-0.55), the middle-hind at 0.73, the front and middle legs of each tripod
in phase (0.04-0.05) and the hind leg 0.25-0.26 behind them. no solver best locks any contralateral pair above R 0.55; s3 and s6 lock
nothing above R 0.26 except lm-rh, which co-lifts in every run including the replay (x1.4-2.6) and is likely the body's load transfer
(the middle leg lifts, the diagonal hind unloads), not a neural coupling.

**the body and the support**

| read | replay | s1 (s11 / s12) | s3 | s6 |
|---|---|---|---|---|
| forward speed, mm/s | 10.63 | 1.59 / 1.41 | 0.63 / 0.72 | 0.48 / 0.48 |
| absolute speed (1 ms steps) | 14.36 | 9.32 / 7.82 | 4.01 / 4.00 | 2.76 / 2.82 |
| forward / absolute | 0.74 | 0.17 / 0.18 | 0.16 / 0.18 | 0.18 / 0.17 |
| mean yaw rate, deg/s | -81 | -2.6 / +11.5 | -4.3 / -1.9 | +1.2 / +4.0 |
| straightness (net / path) | 0.024 | 0.13 / 0.09 | 0.17 / 0.19 | 0.18 / 0.16 |
| thorax z mean (sd), mm | 1.34 (0.08) | 0.61 (0.15) / 0.62 (0.14) | 0.72 (0.07) / 0.73 (0.06) | 0.69 (0.05) / 0.70 (0.06) |
| thorax z p5 | 1.21 | 0.43 / 0.44 | 0.62 / 0.63 | 0.62 / 0.62 |
| COM height | 1.20 | 0.72 / 0.70 | 0.64 / 0.62 | 0.62 / 0.62 |
| pitch mean / sd, deg | -0.6 / 1.5 | 15.1 / 14.4; 12.8 / 12.7 | 1.7 / 5.9; -0.7 / 5.1 | 2.5 / 4.1; 1.9 / 4.2 |
| roll mean / sd | -0.3 / 2.5 | -3.5 / 20.0; 0.3 / 18.1 | -6.0 / 8.3; -3.1 / 7.8 | 0.4 / 5.4; 2.0 / 4.7 |
| weight on the feet / on other leg segments / on the body (x weight) | 0.99 / 0.00 / 0.00 | 0.64 / 0.31 / 0.05 | 0.68 / 0.32 / 0.01; 0.61 / 0.38 / 0.01 | 0.59 / 0.41 / 0.00 |
| feet down, mean | 3.90 | 2.94 / 3.10 | 4.05 / 3.89 | 4.32 / 4.29 |
| time with < 3 feet down | 0.010 | 0.284 / 0.253 | 0.077 / 0.098 | 0.046 / 0.052 |
| time with a whole tripod down / an exact tripod | 0.77 / 0.14 | 0.23 / 0.08 | 0.57 / 0.04 | 0.70 / 0.04 |
| COM over the feet's polygon | 0.973 | 0.644 / 0.683 | 0.891 / 0.875 | 0.934 / 0.935 |
| its margin, median / p10, mm | 0.72 / 0.36 | 0.23 / -0.89 | 0.97 / -0.02 | 1.09 / 0.18 |
| tarsal load, front / middle / hind | .30 / .26 / .44 | .30 / .21 / .49 | .35 / .18 / .48 | .24 / .29 / .47 |
| largest single-leg share, p95 of 100 ms windows | 0.32 | 0.45 / 0.48 | 0.46 / 0.44 | 0.41 / 0.39 |
| per-leg share sd over 100 ms windows | 0.03-0.06 | 0.08-0.11 | 0.04-0.10 | 0.06-0.07 |
| left share of the tarsal load | 0.45 | 0.50 / 0.51 | 0.48 / 0.46 | 0.48 / 0.47 |

**joint ranges**, p5-p95 in deg, lf lm lh rf rm rh (seed 11; seed 12 within a few deg)

| joint | replay | s1 | s3 | s6 |
|---|---|---|---|---|
| coxa pitch | 30 36 19 28 72 20 | 9 22 36 14 14 41 | 22 46 35 22 37 33 | 23 14 16 22 7 16 |
| coxa roll | 32 19 25 23 35 20 | 5 10 5 5 7 4 | 3 9 4 4 4 4 | 2 8 3 2 6 3 |
| femur (trochanter-femur pitch) | 39 42 43 49 28 47 | 44 67 68 45 65 108 | 15 48 31 10 48 47 | 18 24 25 12 36 22 |
| tibia | 64 51 68 72 46 50 | 5 51 6 4 26 19 | 5 11 5 3 2 10 | 3 9 5 3 3 6 |

(the replay's coxa roll and the right middle coxa pitch carry the axis-order refit: the rm coxa's orientation error is 9.4 deg median,
22 deg p95; read those two rows as the refit's, not the fly's.)

**what the tables say.** the replay walks at 10.6 mm/s on its feet alone, 1.34 mm up, rocking 1.5-2.5 deg, with never fewer than three
feet down for more than 1 % of the time, its centre of mass inside the feet 97 % of the time, and its knees swinging 46-72 deg. s6 lifts
every leg at 2-9 Hz, spends 4.3 feet on the floor, keeps the centre of mass inside 93 % of the time, rocks 4-5 deg, and does it at half
the height with 41 % of its weight on its hind femora and tibiae and knees that barely move. s3 is s6 with a pinned right middle leg (off
80 %) and twice the rocking. s1 is the lurch: 25-28 % of the time on fewer than three feet, 13-20 deg of rocking, 1.5 mm/s. the replay
itself circles (-81 deg/s, straightness 0.024), so the clip cannot give a heading target, and the solver bests are straighter only because
they barely go anywhere.

## B. term by term

| term (v3 weight) | the replay's credit | the bests' credit (s1 / s3 / s6, seed 11) | does it measure what it claims | how it was gamed |
|---|---|---|---|---|
| stand (0.10) | 0.99 | 0.64 / 0.68 / 0.59 | yes: mean feet force / weight is physics (mean ground reaction = weight), cannot be inflated except by falling | the weight moved onto the hind femora / tibiae (other 0.30-0.41 x weight). at 0.10 and linear, a 40 % loss costs 0.04; spearman with the total -0.01 (s3), -0.18 (s6) |
| step (0.20) | 0.96 (rh 4.4 Hz) | 1.00 / 0.89 / 0.90 | partly: the fine rule counts any >= 10 ms off-run, so a bounce is a lift | the file's standing arm (i7_x1) earns 0.46 by bouncing; s1's rocking earns 1.00. the band itself (5-11 Hz) is sound |
| stance (0.20) | **0.74** | 0.65 / 0.68 / 0.81 | no: calibrated on the foot-velocity swing (0.32-0.42), scored on time off the ground (the replay 0.09-0.49) | s6 maxes it with planted hind legs (off 0.06-0.18 earn 0.07-0.87 each) and front legs at 0.32-0.45; s3's pinned rm (0.80) scores 0 and costs only 0.033 |
| coord (0.30) | 0.95 | 0.42 / 0.39 / 0.27 | half: contralateral pairs only (lm-rm, lf-rf); a pace (ipsilateral in phase) would max it | no basin reached it; s6's 0.27 is mostly the front pair's both-off x0.68. the largest weight, and no set is aimed at it (section D) |
| prog (0.20; /8 mm/s) | 1.00 | 0.20 / 0.08 / 0.06 | yes (forward along heading) | under v1 / v2 (/2) s1's lurch (1.6 mm/s, speed-wobble rho +0.96) earned 0.80 |
| wobble (x, free 7, 0.30 at 25 deg) | 0 | 0.22 / 0.02 / 0.00 | yes | not gamed, but it pays for kneeling (weight off the feet vs wobble rho -0.62) |
| body touch / fall | 0 / no | 0 / no | yes | works: 455 of s1's 2,104 had a fall on a seed; 2 of s3's, 1 of s6's |
| MN range (x0.2 x fraction) | not applicable | 0.14 / 0.15 / 0.16 | no: 69-84 % of leg MNs are silent in every evaluation, the file's included | a near-constant tax; the variable part (rho -0.44..+0.17) is noise |
| type > 200 Hz | - | 0 | yes | fired on 64 / 88 / 15 evaluations; keep |

**what a paddling fly can earn without pushing.** under v3, with progress at zero, raw can reach 0.80 (0.10 + 0.20 + 0.30 + 0.20), and
after the MN tax ~0.68. progress is 0.20 of raw. s6's 0.414 is 97 % posture and pattern; its progress term is worth 0.010. the weights make
the objective mostly a gait-appearance score, and in the current basins the appearance terms (step, stance, wobble) are the cheap ones.
the fix is not a bigger progress weight alone: with the levers of s1-s6, every candidate that moved faster rocked more (finding 3), so a
heavier progress term re-selects the lurch. what must change first is the price of kneeling (section C) and the push side's levers
(section D).

the objective scores on the yardsticks, for the record (the replay has no motor neurons, so no MN penalty):

| run | v1 | v2 | v3 | v4 (section C) |
|---|---|---|---|---|
| the replay | 0.975 | 0.926 | 0.926 | 0.972 |
| the puppet, 5 Hz 50 / 25 | 0.718 | 0.639 | 0.547 | 0.459 |
| s1 best (s11 / s12) | 0.600 / 0.569 | 0.432 / 0.431 | 0.356 / 0.361 | 0.267 / 0.261 |
| s3 best | 0.474 / 0.482 | 0.469 / 0.486 | 0.429 / 0.440 | 0.319 / 0.302 |
| s6 best | 0.408 / 0.407 | 0.446 / 0.443 | 0.416 / 0.412 | 0.307 / 0.317 |
| row 28, lift x5 | 0.384 | 0.364 | 0.352 | 0.266 |
| row 30, lift x3 + release x5 | 0.302 | 0.215 | 0.203 | 0.174 |
| the connectome at the file's weights, DNg100 (i7_x1_s11: stands, bounces rm) | 0.293 | 0.223 | 0.217 | 0.257 |
| hill_best (the hop) | - | - | 0.265 | 0.275 |

## C. balance: the smallest set, and a v4

**what "balance" can mean here, measured, and which reads carry it.** on the 60 kept candidate runs (the top ten of each run, both
seeds): the time on fewer than three feet and the time with the centre of mass outside the feet's polygon rank the runs identically
(spearman -0.99); both rank them nearly as the wobble does (+0.87, -0.89). weight off the feet is the one read that is not the same axis
(against wobble -0.62, against < 3 feet -0.27, against the height +0.67 across basins). so there are two balance facts, not four: **is he
rocking** (wobble, < 3 feet, COM margin: one axis) and **is he on his feet** (support). the objective reads the first and prices it; it
reads the second and does not price it.

**the smallest set, then:**

1. **support, as a multiplier (new shape; replaces `stand`).** support = clip((feet / weight - 0.50) / (0.95 - 0.50), 0, 1); M = 0.5 +
   0.5 x support; M multiplies every positive term. the replay: feet / weight 0.99, support 1.00, M 1.00. the bests: 0.59-0.68, support
   0.18-0.40, M 0.59-0.70. why a multiplier: an additive support term is won by standing still (the file's arm stands at 1.00 and would
   outscore every stepping basin: tried, 0.353 against s6's 0.312 with an additive 0.20); a multiplier pays for support only in proportion
   to what the legs do, so support alone earns nothing and kneeling discounts everything. the exchange rate it sets: at s6, +0.1 of weight
   back on the feet is +18 % on every positive term. why 0.50 / 0.95: 0.95 is the replay less its noise (0.99); 0.50 is below every
   run's median (0.62-0.64) and above its p5 (0.25-0.41), so the ramp has a gradient over most of where the searches have been.
   *to game it* a vector has to put the mean vertical ground reaction on the tarsi, which is the weight minus what the femora, tibiae
   and body carry: it cannot be faked by bouncing (a mean over 18 s) or by the pads (the read is net of the pads). the only way to score
   it is to stand on the feet.
2. **wobble, kept, tightened.** penalty 0.30 x clip((max(pitch sd, roll sd) - 5) / (15 - 5), 0, 1). the replay 2.5; free to 5 (twice the
   replay's roll), full at 15 (s1's basin is 13-20). s6 sits at 4.1-5.4 and is not touched; s3 (5.1-8.3) is. with support priced, the
   wobble term no longer pays for kneeling. *to game it*, keep the thorax still: by planting legs (the stance term then charges), by
   kneeling (M then charges), or by walking well.
3. **nothing else scored; two reads logged.** the time on fewer than three feet (the replay 0.010) and the COM margin (the replay 0.97
   inside, p10 +0.36 mm) should be printed with every evaluation, not scored: on every candidate we have they say what the wobble says, and
   the margin rewards a sprawl (s6's median margin, 1.09 mm, beats the replay's 0.72 because a crouched fly's feet are splayed). if a
   future basin stops rocking and still falls off its support, they are ready.

**what not to add, and why.** a height target (the replay's 1.34): a height number is a pose; across the kept runs height does not even
track support (weight off the feet against height +0.67: the kneelers sit higher than the lurchers); and the replay's 1.34 is 0.4 mm above
anything the solver has found (max 0.96), so a ramp to it would be flat everywhere the searches go. a load-share evenness term: the replay itself is uneven (hind 0.44, middle 0.26) and s6's shares
are already the replay's to within 0.06. ipsilateral phase: no lever reaches it, and it would be the first term that asks for a pattern
rather than a result. joint ranges (the knee's 46-72 deg): the push reads them without asking; a range target would sculpt him.

**the other changes in v4.**

- **stance band from the same read it scores:** zero at <= 0.03, full 0.10-0.55, zero at >= 0.75 (time off the ground, the fine rule). the
  replay's legs are at 0.09-0.49 (credit 0.97); a pinned leg (s3's rm at 0.80) still earns 0, a planted one (< 0.03) still earns 0. it is
  looser than v2's on the hind legs because the replay's hind legs are the body's problem (15-18 ms swings), not a target.
- **MN penalty: the silent half dropped.** 0.20 x the fraction of leg motor neurons above 60 Hz (runaway only); the type penalty (> 200 Hz)
  unchanged. the silent fraction is 69-84 % everywhere, the file's weights included.
- **coord and step unchanged** (the replay 0.95 / 0.96). step's bounce-counting stays a known caveat: the fine rule was chosen so that the
  replay's 40 ms swings count, and no amplitude read is saved per ms to separate a swing from a bounce (the foot heights would need the
  forward kinematics of section A per evaluation, ~1 s: possible, not done).
- **progress unchanged: speed / 8, linear.** a log or square-root shape would make the first mm/s steeper (2.4x at 0.5 mm/s) and would pay
  s1's lurch 0.44 of the term; not until a candidate walks > 2 mm/s with wobble < 5.

**v4, the table.**

| term | formula | constants (from) | weight | the replay | s6 best |
|---|---|---|---|---|---|
| M (support) | 0.5 + 0.5 x clip((feet/W - 0.50) / 0.45, 0, 1), multiplies the four below | 0.95 (the replay 0.99), 0.50 | x | 1.00 | 0.59-0.60 |
| step | mean over legs of lift_credit(lifts / s), unchanged | 5-11 Hz (the puppet, the replay) | 0.25 | 0.96 | 0.90-0.91 |
| stance | mean over legs, 0 / 0.03, 1 / 0.10-0.55, 0 / 0.75 of time off the ground | the replay's 0.09-0.49 | 0.25 | 0.97 | 0.89-0.95 |
| coord | unchanged (lm-rm, lf-rf: both-off, antiphase) | the replay | 0.20 | 0.95 | 0.26-0.27 |
| progress | clip(forward speed / 8, 0, 1) | the replay 10.6 | 0.30 | 1.00 | 0.06 |
| wobble (penalty) | 0.30 x clip((max(pitch sd, roll sd) - 5) / 10, 0, 1) | the replay 1.5 / 2.5 | factor | 0 | 0-0.01 |
| body touch / fall | unchanged (0.5; x0.02 over 3 uN) | | factor | 0 | 0 |
| MN runaway / types | 0.2 x fraction above 60 Hz; 0.1 per type over 200 Hz, cap 0.3 | | factor | - | 0 |
| logged, not scored | time on < 3 feet; COM margin (median, p10); weight on other leg segments per leg; forward / absolute speed | | | | |

total = M x (0.25 step + 0.25 stance + 0.20 coord + 0.30 progress) x (1 - min(0.9, penalties)); a fall: 0.02 x that.

**what v4 does to what we have** (every stored evaluation rescored from its reads; `review_evals.py`): the ranking agrees with the run's
own objective at spearman +0.60 (s1), +0.68 (s3), +0.75 (s6). its pick in each run is a candidate the run passed over: s6 g008_c06 (feet
0.72 against the best's 0.59, speed 0.48 against 0.48, wobble 5.4); s3 g040_c05 (feet 0.78 against 0.65, 0.44 mm/s against 0.68, wobble
5.9); s1 g021_c04 (feet 0.83 against 0.64, 0.79 mm/s against 1.50; s1's reads predate the wobble read, so its v4 lacks that penalty). so the price does what it should on the data we have:
at the same speed it prefers the fly on his feet, and it does not prefer standing still (the file's standing arm 0.257 sits below all
three bests, 0.26-0.32).

**overconstraint, stated.** with the levers of s1-s6, support, stepping and speed trade against each other: among s6's candidates that
earn >= 0.85 of the step term, the most weight any has on its feet is 0.63; among s3's, 0.71. v4 will therefore pull the next search
toward fewer, better-supported steps unless the push levers make support and stepping compatible. that is the question the next round
should ask (section E), and v4 is built so that the answer shows: a push lever that lifts him off his hind tibiae raises M for every other
term at once.

**the alternative, if a softer price is wanted:** M = 0.6 + 0.4 x support (+0.1 of weight on the feet = +13 % at s6). do not go below a
floor of 0.4: at 0.4 the connectome standing still (0.257) and s6 (0.26-0.27) tie.

## D. the levers

by direct synapse count in `brain_cord.npz` (signed by the presynaptic cell; per target cell; the share of each pool's E or I input).
`review_levers.py` prints the full table.

**what each set reaches.**

| set | cells (E / I) | its main direct targets among the leg motor pools | onto the other sets (largest) |
|---|---|---|---|
| lift | 30 / 0 | levators +28 / +273 / +36 per cell (f / m / h; 11-15 % of their E), Ti flexors 8-10 % of E | subnet +2,581, levMN_m +4,908, **pushinh +3,196**, pushMN +1,965 |
| release | 0 / 24 | **depressors -124 / -129 per cell (m / h)**, promotors | **pushMN -2,911**, hold13A -1,551, pushexc -1,419 |
| hold13A | 0 / 18 | Ti flexors (5-7 % of their I) | **pushinh -4,138**, lift -3,050 |
| cmdinh | 0 / 12 | levators (3-4 % of I) | **pushinh -5,178**, subnet -2,690, lift -2,360 |
| levinh | 0 / 14 | levators (16-20 % of their I), remotors, depressors | levMN_m -4,884, **pushMN -2,808**, lift -1,441 |
| subnet | **18 / 18** | levators +10 / +77 / +6 per cell; Ti extensors +43-61; front promotors +84 | **pushinh +9,742 (E) / 3,586 (I)**, pushMN +3,409 / 1,577, levMN_m +3,304 / 1,916 |
| levMN_f / m / h | 21 / 18 / 18 MNs | (the levators' own excitability, through the size path: every input x g, E and I alike) | |
| pushexc | 92 / 0 | depressors 23-27 % of E, Ti extensors 15-27 %, promotors 3-6 % | pushMN +30,801, **levinh +5,773**, hold13A +2,126 |
| pushinh | 0 / 36 | Ti extensors 28-41 % of I, depressors 9-16 % | pushMN -17,803, pushexc -8,263 |
| pushMN | 73 MNs | (Ti extensors, depressors, remotors) | |

**the sets that work against each other:**

1. **release against the push.** the four releasers (IN14A008, IN13B013, IN13B006, IN13B004) inhibit the push motor neurons with 2,911
   synapses and the middle / hind depressors at 124-129 per cell. raising `release` to keep him standing turns the push down (ledger 35
   found this for IN13B006; it is the whole set). s1 pinned it at the bound (x0.26); s3 / s6 left it near x1.
2. **levinh against levMN, and against the push.** `levinh` is 4,884 synapses onto the middle levator motor neurons and 2,808 onto the push
   motor neurons. raising `levinh` and raising `levMN_*` are opposite moves on the same cells: a ridge in the search space. s6 walks it:
   levinh's CMA mean sits at genotype -0.86 (outside the cube; pycma's bound transform folds it back to x5-x10 in the samples), levMN x2.9-3.9,
   and levinh's spread over s6's top ten is the largest of any gain (u sd 0.19 against 0.02-0.08). (a logging bug beside it: `gen_NNN.json`'s
   `mean_params` decodes the genotype mean by clipping, so it reports levinh x0.25 while the population samples x4-x10.)
3. **subnet is half excitation, half inhibition, and feeds the push inhibitors.** Pugliese's six types include IN19A007 (I2), IN16B036 and
   IN09A002 (GABA / glutamate): one gain raises both halves. its net output onto `pushinh` is +9,742 E against 3,586 I. s3 and s6 raised it
   x4.5-4.7.
4. **cmdinh and hold13A hold the push inhibitors down.** `cmdinh` puts 5,178 inhibitory synapses onto `pushinh` cells and `hold13A` 4,138. s3
   cut them to x0.38 and x0.27. with (3), s3's three largest moves all point at more push inhibition: a wiring account of its silent
   extensors (0.86 Hz median across s3's evaluations). a count, not a rate: the push inhibitors were not logged in s3 / s6; s7 / s8 log
   them (they are in LOGGED_TYPES now) and can test it.
5. **lift drives the push inhibitors too** (+3,196 onto `pushinh`, +1,965 onto `pushMN`): row 28's "the same excitors drive the extensors",
   and their brakes.
6. **pushexc drives the levator inhibitors** (+5,773 onto `levinh`, +2,126 onto `hold13A`). that is a stance cell doing what a stance cell
   should (push on, lift off), and it means a pushexc gain will cost lift.

**coverage: which pools the fourteen sets reach.** the share of each pool's input carried by any set's interneurons: levators 18-25 % of E;
depressors 24-28 %; Ti extensors 19-30 %; **Ti flexors 8-11 %**; **promotors 5-7 %; remotors 3-6 %** (reached only by the pushMN gain
directly). the knee's flexion in swing (the replay's 46-72 deg range starts there) has no interneuron lever at all: only the plateau
(`pic_g`, which s3 pinned at the ceiling, 0.99) and nothing on IN21A004 (1,566-2,036 synapses onto the middle and hind Ti flexors, the
largest excitor outside every set). the levators' largest excitor outside every set is IN19B012 (Pugliese's E3: 3,125 synapses onto the
middle levators, 486-543 onto the others).

**coordination has no lever.** none of the ledger-26 coupling pathway (AN19B009, IN19B005, IN19A011 / 012 / 001 / 016, IN19B003) nor the 07B
intersegmental cells (IN07B001 / 002) is in a set. they reach the sets (IN19A001: 6,259 onto `subnet`; IN19A016: 10,670 onto `pushMN`;
IN07B002: 5,074 onto `cmdinh`), so coupling can only arrive second-hand. coord is 0.30 of v1-v3 and 0.20 of v4.

**are the fourteen the right ones?** for the lift, yes and then some (three sets on the levators plus lift, levinh, cmdinh, subnet). for the
push, `pushMN` is the only set that reaches all of the drive (the excitors carry a quarter of it, as ledger 35 says); `pushexc` will cost
lift through levinh, and `pushinh` is the release the push needs. for balance, the same three: support is the push side's work. what is
missing, in order: (1) the left-right coupling cells (ledger 26's set, as one gain) for coord; (2) the Ti flexors' excitors (IN21A004,
IN20A.22A009 / 010, IN03A031) for the knee's swing, if the knee does not come with the push; (3) splitting `subnet` into its E and I halves,
so one gain does not raise the levators' I2 with their E3. and the size path's MN gains scale inhibitory inputs with excitatory ones: on
the Ti extensors, which take 8-11 k inhibitory synapses per leg pair (30-42 % of it from the sets), `pushMN` raises the brake with the
drive; its net effect comes from the threshold and the noise. that is the doc's own caveat ("three terms at once"); on the push side it
matters more than on the levators, because the push side is where the inhibition is.

## E. run design

**what the three runs say about the budget.**

| run | generations | best within 0.02 by | within 0.005 by | CMA step (u) at the end | the two-seed mean's noise |
|---|---|---|---|---|---|
| s1 (v1, sigma0 0.2) | 263 | 29 | 133 | 0.009 | 0.034 |
| s3 (v2, 0.35) | 95 | 60 | 79 | 0.022 | 0.016 |
| s6 (v3, 0.25, from s3) | 42 (running) | 12 | 35 | 0.049 | 0.015 |

every run found its basin inside 12-60 generations and then refined it by less than its own noise. popsize 8 is under pycma's default for
11-14 dimensions (11) and CMA's step collapses by generation ~40-90. four hours (~40 generations at sixteen single-thread processes) is
enough to answer one question from one start; sixteen hours is not four times better.

**recommendations, in order.**

1. **a lever probe before any search (the cheapest decisive experiment).** at s6's best vector, one gain at a time, two seeds each: `pushMN`
   x2 / x4 / x8, `pushexc` x2 / x4 / x8, `pushinh` x0.5 / x0.25, and `subnet` back to x1 (finding 7), `levinh` back to x1: 13 arms, 26 body
   runs, two waves of sixteen, ~15 minutes. the reads that answer it: weight on the feet and on the hind tibiae, thorax height, Ti extensor
   and depressor rates, the knee's range, speed, wobble. if no arm moves the weight onto the feet, no objective will, and the next thing
   is a lever, not a search.
2. **then a search under v4, seeded from the probe's best (or from s6's best), 4 hours, sigma0 0.2, popsize 8, CMA seed new.** s6's basin is
   the one to start from: the only best inside v3's wobble free zone (4.1-5.4 deg) and with the centre of mass inside 93 %. per-coordinate steps (pycma's
   `CMA_stds`: 0.3 on the three push gains, 0.1 on the eleven that s6 settled) would spend the budget on the new dimensions; `run.py` does
   not pass options through yet.
3. **a wide throw under v4 from the file's vector, popsize 16 (two waves per generation), sigma0 0.4, 4 hours.** eight samples in fourteen
   dimensions is a random walk at that width; sixteen is pycma's default plus margin for the noise. it answers whether a supported basin
   exists that does not inherit s3's cuts (cmdinh x0.38, hold13A x0.27, subnet x4.5: finding 7).
4. **stop rules instead of hours:** stop (and restart with a new CMA seed and a doubled popsize) when the best has not moved by more than
   2 x the two-seed noise (0.03 at s3 / s6's scale) in 15 generations, or when CMA's step falls under 0.05. s1 would have stopped near
   generation 45 and saved ~8 hours (218 generations at ~135 s).
5. **re-evaluate before believing a best:** the top three of a run on seeds 13-15 before rendering; report the five-seed mean. s1's 0.584
   against 0.568 and s3's 0.477 against its neighbours are inside the noise.
6. **what the queue as it stands will answer.** s7 (v3, from s1's best, with the push levers) starts in the lurch: release at the bound,
   13-20 deg of rocking, a quarter of the time on fewer than three feet. v3 prices support at 0.10 linear, so if the push levers first
   buy support (the likeliest first effect: the extensors and depressors hold the body up before they push), v3 pays ~0.03 for all of it,
   two noise sds. s7 and s8 under v3 can find a push that makes speed; they are unlikely to find the one that makes him stand. recommend s8
   under v4, and s7 left as it is as v3's control, not extended.

## F. what could not be verified, and why

- **the push inhibitors' rates in s3 / s6.** finding 7 and D.4 are synapse counts; `pushinh`'s types were not in the logged set before
  ledger 35, so whether s3's cuts really raised them is unmeasured. s7 / s8 log them.
- **"the unnatural pose in the last seconds" of the replay.** the saved arrays end at the replay's 12 s with nothing held; no read here
  distinguishes the last seconds from the middle (speed, height, rocking, feet down per 0.5 s all periodic with the 1.873 s loop). if the
  owner saw it in the video, it may be the render's tail or the loop's seam (a 16.7 deg rms crossfade every 1.873 s); the window above
  avoids neither seam (they are part of every loop) and says so.
- **the replay's own reads are a body's, not a fly's.** the hind legs lift 15-18 ms with 61-376 um clearance, the right middle coxa is 9.4 deg
  off the recording (median), and the fly was circling (-81 deg/s). the constants above lean on the front and middle legs where the
  replay is exact. one clip, one fly.
- **foot heights and the COM margin per evaluation.** computed here by forward kinematics on the 60 kept runs and the bests only; the
  3,200 stored evaluations carry the per-seed reads, not the joints. v4 is built from reads that every evaluation has.
- **s1's wobble and v4.** s1's reads predate `pitch_sd` / `roll_sd`; its v4 rescoring has no wobble penalty (its bests would take the full
  0.30).
- **the drive behind the counts.** section D is synapse counts, not rates x counts. which sets actually move which pools under s6's vector
  needs the listening rig or a logged run, not arithmetic on the file.
- **whether the probe's gains are physiological.** a push gain through the size path moves threshold and noise with the inputs; x8 on 73
  motor neurons is a large move with no measurement behind it (ledger 35's caveat carries over).
- **the MN penalty's intent.** dropping the silent half assumes the 0.5 Hz floor was meant to catch a dead cord, which the prefilter
  already does (pooled 0.5-60 Hz); if it was meant to demand that every leg motor neuron fires, 69-84 % silence in every evaluation says
  that demand has never been close to met by anything, the file included.
