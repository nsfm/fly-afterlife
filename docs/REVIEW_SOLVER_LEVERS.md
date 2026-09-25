# review: the wiring behind the solver's levers (09-24, late)

three questions about the fourteen gain sets (`experiments/solver/params.py`), answered from the graph (`brain_cord.npz`) and the saved
arrays of tonight's push probe (`experiments/solver/runs/probe_push`), s3's best (`runs/s3/evals/g079_c00`, body and cord-alone) and the
probe's base (s6's best). nothing was simulated, no code of record was edited. every number below is printed by one of four read-only
scripts:

    uv run python experiments/solver/review_levers_coord.py     # question 1 (the graph; a shuffle null, 200 draws; ~15 s)
    uv run python experiments/solver/review_levers_turn.py      # question 2 (the graph + 8 body runs + 1 cord run)
    uv run python experiments/solver/review_levers_runaway.py   # question 3 (the graph + the probe's pushexc / pushMN arms)
    experiments/solver/review_levers_common.py                  # shared reads: MNs by leg and pool, leg-local premotor cells, phase

## the findings, first

1. **the middle pair has no coupling at pushexc x4, and the graph has cells for it.** x4's coordination gain (0.26 -> 0.46) came from the
   front legs planting (front both-off 0.68 -> 0.06-0.11 of independence, front lifts halved), not from alternation: the middle pair stays at
   independence (both-off 0.86-0.99, antiphase share 0.49-0.50, chance). by a signed phase-transfer measure (section 1) the file's strongest
   left-right antiphase carriers on the scored pairs are IN04B018, IN07B006, AN19B014 (middle) and AN19B004, IN08A010, IN08A003, AN06B004
   (front), each outside its shuffle null (p < 0.005). **proposed `coordC`: those seven types, 27 cells, -835 antiphase units on lf-rf + lm-rm,
   none in a set today.**
2. **the literature's named left-right cells are not what the graph says couples.** AN19B009 is phase-neutral (+20, inside its null);
   IN19B005 is weakly antiphase, front pair only (-59, p 0.02); the census's top contralateral types (IN19B021, IN18B021, IN19B004, IN18B006)
   are *in phase* on the hind pair, which the objective does not score; the 13B cells are commissural by soma but leg-local by wiring (K
   -12 to +4). the ipsilateral side is better supported: IN02A003 (caudal -> rostral, glutamate), IN01A007 / 010 / 009 and IN03A001, and
   **IN19A010, already in `pushexc`, the second-largest ipsilateral antiphase carrier in the file (-575)**. proposed `coordI` (20 cells),
   with the caveat that the objective scores no ipsilateral pair, so it would be invisible to v4.
3. **the turn is per leg, and "+39 deg" is -321.** `body_loop.py` prints the net turn wrapped to [-180, 180): pushexc x4 s11 turned
   **-321 deg** (a near full clockwise circle, -17.8 deg/s), s12 +3. the yaw rate follows the hind pair's stance share: rate ~ +49.5 x
   (off lh - off rh), r 0.49 over 180 windows, and that line predicts both seeds' means (-18.4 / +0.8 deg/s against -17.8 / +0.1): in s11 the
   right hind is off the ground 61 % of the time (left hind 27 %). not a neural bias (the left-minus-right push drive tracks yaw at r
   +0.06 / +0.07, and both seeds carry the same neural asymmetry and turn -321 and +3), not the body map or the start pose (both symmetric
   to 1e-4). s3's -77 / -36 is a slow steady drift (-4.2 / -2.1 deg/s) with the right middle leg pinned up (off 0.79-0.80) on both seeds,
   and that pin is cord-side: the right middle leg's depressors are silent (0.0 Hz) in the cord alone too.
4. **the runaway is not a loop, it is the size path's threshold.** pushexc's recurrence is 4.5 % of its own excitatory input; at x8 its
   cells fire 80-95 Hz in the first 100 ms, before the command's ramp has brought anything up, and *slower* afterwards (61-83). the rate is
   a switch in the gain: 20A/22A cells 0 / 2.4 / 24.7 / 60.6 / 105.7 Hz at x1 / 2 / 4 / 8 / 16, and the depressors and extensors follow
   it one to one (31-32 Hz at x4, 74-77 at x8). the inhibition does not scale with it: `pushinh` is silent or falling (IN16B020 0 Hz at
   every gain), and from x4 to x8 the extensors' rate-weighted inhibition from the logged sets grows 6.3 -> 10.7 while their excitation
   grows 18.4 -> 46.8.
   the first type the gain pushes past 100 Hz is not a push cell: it is IN19A008 (`levinh`, 59 -> 162 Hz at x4, 200 at x8), which pushexc
   drives with 5,773 synapses, and the levators fall 6.2 -> 1.9 -> 1.2 Hz with it.
5. **split pushexc by target, not by hemilineage.** 20A/22A carries both joints (17.2 % of the depressors' E, 11.5 % of the extensors'),
   so the lineage split does not separate them. by type: **`pushdep`** = IN20A.22A001, IN20A.22A028, IN19A010, IN17A017 (34 cells; 19.1 % of
   the depressors' E, 1.5 % of the extensors'); **`pushext`** = IN20A.22A007 / 004 / 005 / 036, IN04B031, IN04B027, IN12A001 (58 cells;
   20.6 % of the extensors' E, 5.9 % of the depressors'). the extensor side saturates first (IN04B031 104 Hz at x8, the first pushexc type
   past 100). and narrow the push gains' bounds to [1, 8]: the usable band (x2.5-x6) is 21 % of today's [0.25, 16] axis and 42 % of [1, 8].

## 1. coordination levers

**the measure.** a synapse count cannot say whether a cell alternates two legs or locks them; the sign of the path does. for each
intrinsic or ascending cell X (not a MN, not sensory), with swing = levators + promotors and stance = depressors + remotors (the body's
own role map, `--hind-map v2` names included) and the census's leg-local premotor cells (>= 10 synapses onto leg MNs, >= 80 % on one leg):

- `sP(P, leg)`: a premotor cell's own signed (swing - stance) share of its leg-MN output, in [-1, 1]
- `pout(X, leg)`: X's signed push toward swing on that leg: sign(X) x [(swing - stance MN synapses) + sum over its premotor targets of w x sP]
- `pin(X, leg)`: the swing phase of that leg arriving at X: sum over its premotor inputs of w x sign(P) x sP, as a share of X's whole input
- `K(a -> b) = pin(a) x pout(b)`: X's crossed coupling, in synapses; **< 0 antiphase** (a in swing pushes b to stance), > 0 in phase

a null: the premotor cells' phase rows shuffled among the premotor cells of the same leg, 200 draws. whole file: contralateral K
+3,500 net (antiphase part -9,097, in-phase part +12,597), ipsilateral +1,475 net (antiphase part -17,378). the file is not an alternator
by default; it has both kinds, and a gain has to pick one.

**what x4 did to the scored pairs** (`objective.PAIRS`: lm-rm and lf-rf only; `ratio` = both-off / independence, `anti` = antiphase share):

| arm | lm-rm ratio | lm-rm anti | lf-rf ratio | lf-rf anti | lifts lf / rf | coord |
|---|---|---|---|---|---|---|
| base s11 / s12 | 1.10 / 1.11 | 0.43 / 0.45 | 0.68 / 0.70 | 0.61 / 0.61 | 142-151 / 126-127 | 0.27 / 0.26 |
| pushexc x4 s11 / s12 | 0.86 / 0.99 | 0.49 / 0.50 | **0.06 / 0.11** | 0.69 / 0.66 | **69-81 / 83-108** | 0.50 / 0.42 |
| pushMN x2 s11 / s12 | 0.96 / 1.16 | 0.65 / 0.46 | 0.50 / 0.49 | 0.57 / 0.57 | 98-120 / 78-92 | 0.49 / 0.32 |

**the contralateral antiphase carriers on the scored pairs** (K summed over both directions and all cells of the type; p = share of null
draws at least as antiphase):

| type | n | sign | pair | K lf-rf + lm-rm | null 2.5-97.5 % | p | soma L/R | MN syn | premotor syn | cross |
|---|---|---|---|---|---|---|---|---|---|---|
| AN19B004 | 2 | + ACh (ascending) | front | -248 | -88 .. +57 | 0.000 | 1/1 | 1,277 | 3,882 | 0.94 |
| IN08A010 | 2 | - | front | -175 | -86 .. +32 | 0.000 | 1/1 | 898 | 797 | 0.00 |
| IN04B018 | 11 | + | **middle** (-121) | -121 | -63 .. +36 | 0.000 | 5/6 | 730 | 5,229 | 0.08 |
| AN06B004 | 2 | - (ascending) | front | -82 | -15 .. +11 | 0.000 | 1/1 | 0 | 1,600 | 0.48 |
| IN07B006 | 6 | + | **middle** (-78) | -81 | -30 .. +25 | 0.000 | 3/3 | 3,080 | 15,888 | 0.83 |
| IN01A041 | 6 | + | front | -79 | -47 .. +39 | 0.000 | 3/3 | 93 | 1,553 | 0.42 |
| IN19A002 | 6 | - | front | -78 | -35 .. +17 | 0.000 | 3/3 | 536 | 51,291 | 0.01 |
| IN08A003 | 2 | - | front | -75 | -15 .. +7 | 0.000 | 1/1 | 495 | 3,631 | 0.04 |
| IN19B005 | 2 | + | front | -59 | -49 .. +47 | 0.020 | 1/1 | 243 | 3,144 | 0.88 |
| AN19B014 | 2 | + (ascending) | **middle** (-50) | -54 | -20 .. +18 | 0.000 | 1/1 | 695 | 492 | 1.00 |
| IN14B011 | 5 | - | front | -131 | -132 .. +96 | 0.030 | 2/3 | 154 | 3,834 | 0.99 |

(cross = the share of a cell's leg output on the side opposite its soma: a commissural cell by wiring.) the middle pair's in-phase
carriers, for the other direction: AN12B008 (+140 on lm-rm), IN06B015 (+156), IN08A026 (+117, 24 cells), IN07B009 (+109), IN01A023 (+87);
38 cells, 34 of them inhibitory, +608 on lm-rm; they also inhibit `pushMN` with 8,523 synapses, so turning them down would release the
push as a side effect. the front pair's largest in-phase carrier is ANXXX006 (+462, outside its null the other way, p(anti) 1.000).

**the ipsilateral antiphase carriers** (f -> m and m -> h are rostral to caudal; h -> m and m -> f caudal to rostral):

| type | n | sign | K ipsi | null | p | f->m | m->f | m->h | h->m | census ipsi flow |
|---|---|---|---|---|---|---|---|---|---|---|
| IN02A003 | 4 | - Glu | -824 | -88 .. +95 | 0.000 | +1 | -131 | -12 | **-682** | 10,586 |
| IN19A010 (pushexc) | 4 | + ACh* | -575 | -254 .. +155 | 0.000 | -207 | 0 | -380 | +12 | 11,195 |
| IN01A007 | 4 | + | -493 | -67 .. +113 | 0.000 | -205 | 0 | -288 | 0 | 5,963 |
| IN01A010 | 4 | + | -402 | -74 .. +73 | 0.000 | -130 | +2 | -264 | -10 | 8,954 |
| IN01A009 | 4 | + | -366 | -169 .. +100 | 0.000 | -126 | +2 | -228 | -14 | 11,844 |
| IN03A001 | 4 | + | -235 | -96 .. +68 | 0.000 | +1 | **-294** | -9 | +66 | 9,275 |
| IN19A009 | 4 | + ACh* | -15 | -110 .. +112 | 0.415 | -203 | 0 | +185 | +3 | 8,392 |

the in-phase ipsilateral side is IN19A003 (+688), IN04B074 (+555, 23 cells), IN21A001, IN21A017, IN01A015, and `levinh`'s IN19A008 (+461).
IN02A003 is the one caudal-to-rostral inhibitor, DeAngelis 2019's "constant posterior-to-anterior ipsilateral inhibition" and Cruse's
rule 1 in shape; it is glutamatergic, so its sign is the GluCl assumption.

**the literature and the census against the graph** (`docs/physiology/interleg.md`):

| named cell | source | graph says | K contra (scored pairs) | K ipsi |
|---|---|---|---|---|
| AN19B009 | Sapkal 2026, left-right | **not supported**: phase-neutral | +20 (null -68 .. +92) | +3 |
| IN19B005 | Sapkal 2026, left-right | weakly antiphase, front pair only | -59 (p 0.02) | -1 |
| IN19A011 / 012 / 001 / 016 | Sapkal's 19A targets | no contralateral phase (K -50 to +52, mostly hind); IN19A016 / 001 ipsi antiphase -171 / -93 | | |
| IN19B003 | the census's 19B -> 19A hub | leg-local (cross 0.99), K -10 | -10 | +32 |
| IN19B021, IN18B021, IN19B004, IN18B006 | the census's top contralateral flow | **in phase**, hind pair only (+130, +92, +124, +251) | 0 to +1 | |
| IN14B005 | census contra | mixed: front -44, hind +48 | -44 | -3 |
| IN12A001 (pushexc) | census m <-> m contra (4,167) | phase-neutral | +16 (null -60 .. +34) | +27 |
| IN07B001 / 002 | census top interleg | phase-neutral by K; IN07B002 is the file's largest one-side-swing, other-side-stance output (1,063), hind pair | +7 / -19 | +7 / +18 |
| IN07B006 | census top interleg | **supported**, middle pair antiphase | -81 | +21 |
| IN13B013 / 006 / 004, IN13B001 | "13B commissural" | commissural by soma (cross 0.90-1.00), leg-local by wiring: IN13B013 / 006 / 004 K -12 to +4, IN13B001 -37; IN13B006 is ipsi in-phase (m->h +201) | ~0 | |
| IN19A006 / 012 | Sapkal's "19A intersegmental" | not antiphase (+38 / +14 ipsi) | | |
| IN02A003, IN01A009 / 010, IN03A001, IN19A010 | the census's ipsi top 12 | **supported**, ipsilateral antiphase | | -235 to -824 |

**proposed sets.**

| set | types | cells (E / I) | what it carries | up should | down should |
|---|---|---|---|---|---|
| **coordC** | IN04B018, IN07B006, AN19B014 (middle); AN19B004, IN08A010, IN08A003, AN06B004 (front) | 27 (21 / 6), soma 13 L / 14 R | K lf-rf -579, lm-rm -256, hind +40; ipsi -108 | drive the scored pairs toward antiphase and away from both-off (lift one side, stance the other); every cell pushes the same way by K, E and I alike, unlike `subnet` | drift the pairs toward independence |
| **coordI** | IN02A003, IN01A007, IN01A010, IN01A009, IN03A001 | 20 (16 / 4), soma 10 / 10 | K ipsi -2,320 (f->m -459, m->f -420, m->h -801, h->m -640); contra ~0 | ipsilateral neighbours antiphase (the tripod's other half) | toward independence |

cautions. (a) none of these types is logged: their rates in the probe are unknown, and a gain on a silent cell does nothing until the size
path's threshold (7 / g mV) lets it fire, as pushexc was silent at x1 and 25-35 Hz at x4. add both sets' types to `--log-x` before a run.
(b) coordC is a count-and-sign argument; ledger 26 found Sapkal's pathway couples nothing at x30, but then there was no per-leg stance and
swing to couple; at pushexc x4 every leg steps (step 0.97), so the premise has changed, not the evidence. (c) coordI has no term in the
objective (the pairs are lm-rm and lf-rf): it would pay only through step, stance and speed. (d) coordC touches the sets: +3,844 onto
`pushMN`, +2,040 onto `pushexc`, +906 onto `levinh`. (e) IN19A010 would be the fifth-largest coordI member; it stays in pushexc (or pushdep,
section 3) because a cell in two sets takes both gains. held back from coordC: IN19A002 (-78, p < 0.005, but 51,291 premotor synapses:
a gain on it moves most of the cord) and IN01A041 (-79, front, 6 cells; a reasonable eighth member); IN14B011 and IN19B005 sit at the
null's edge (p 0.03 / 0.02).

## 2. the turn

**the sets, per side.** by soma every set is exactly symmetric (lift 15 / 15, release 12 / 12, hold13A 9 / 9, cmdinh 6 / 6, levinh 7 / 7,
subnet 18 / 18, pushexc 46 / 46, pushinh 18 / 18; levMN_f 11 / 10, levMN_m 9 / 9, levMN_h 9 / 9, pushMN 37 / 36 MNs). by signed synapses
onto the leg MNs:

| set | onto left legs' MNs | onto right | L / R | lf / lm / lh | rf / rm / rh |
|---|---|---|---|---|---|
| lift | +6,748 | +6,591 | 1.02 | +1,576 / +4,143 / +1,029 | +732 / +4,333 / +1,526 |
| release | -2,448 | -2,543 | 0.96 | -310 / -960 / -1,178 | -361 / -834 / -1,348 |
| hold13A | -1,738 | -1,351 | 1.29 | -597 / -733 / -408 | -255 / -515 / -581 |
| **cmdinh** | -608 | -1,182 | **0.51** | -148 / **-399** / -61 | -77 / **-839** / -266 |
| levinh | -6,023 | -6,477 | 0.93 | -1,475 / -3,765 / -783 | -876 / -4,006 / -1,595 |
| subnet | +1,709 | +1,427 | 1.20 | +909 / +481 / +319 | +588 / +460 / +379 |
| **pushexc** | +24,370 | +23,697 | 1.03 | **+7,182 / +9,150** / +8,038 | +5,047 / +6,679 / **+11,971** |
| pushinh | -12,501 | -10,964 | 1.14 | -5,188 / -4,922 / -2,391 | -3,237 / -3,572 / -4,155 |

one set is lopsided in total: cmdinh, twice on the right, all of it on the middle pair (rm 839 against lm 399). pushexc is balanced in
total and diagonal by pair: L / R 1.42 front, 1.37 middle, 0.67 hind; pushinh follows the same diagonal (1.60 / 1.38 / 0.58), and so do the
push pools' own excitatory inputs per MN (Ti extensors L / R 2.76 / 1.51 / 0.51, depressors 1.20 / 1.85 / 0.63). the size path divides
each cell's input by its size, which damps these count differences; the rates below are what reaches the muscles.

**the runs** (after the 2 s warm-up; yaw unwrapped at 1 ms, + = counterclockwise from above; off = off-ground fraction, fine rule):

| run | net yaw | log prints | off lf lm lh / rf rm rh | tarsal uN lf lm lh / rf rm rh |
|---|---|---|---|---|
| pushexc x4 s11 | **-321** | +39 | 0.12 0.35 0.27 / 0.17 0.30 **0.61** | 2.69 1.37 1.63 / 2.01 1.50 **0.78** |
| pushexc x4 s12 | +3 | +3 | 0.17 0.26 0.45 / 0.23 0.23 0.41 | 2.48 1.63 1.20 / 1.81 1.62 1.22 |
| s3 best s11 | -77 | -77 | 0.23 0.39 0.27 / 0.20 **0.80 0.06** | 1.35 0.97 0.93 / 1.01 **0.22 2.32** |
| s3 best s12 | -36 | -36 | 0.32 0.36 0.35 / 0.22 **0.79 0.07** | 0.98 1.03 0.79 / 1.01 **0.26 2.06** |
| base (s6) s11 / s12 | +20 / +71 | same | rh 0.06 / 0.08, rm 0.47 / 0.50 | |
| pushMN x2 s11 / s12 | +6 / +46 | same | | |

**neural left-right, at pushexc x4 (Hz per MN, s11 / s12):** Ti extensors lm 53 / 53 vs rm 73 / 80, lh 12 / 7 vs rh 24 / 27; depressors
lh 41 / 25 vs rh 39 / 47. the right side pushes harder in *both* seeds (the f_w-weighted depressor-minus-levator drive is larger on the
right by 53 / 62 in the middle pair and 36 / 146 in the hind), and the two seeds turn -321 and +3. the tibia flexors of lf and lm sit at 0.0 Hz in every run, the cord alone
included, against 7-14 on the right: the firing flexors are the plateau's small third (`--pic smallflex`), and lf / lm have none of it
(the thirds are taken over all 37 cells); under `--mn-force azevedo` those cells carry 0.0013 of a fast cell's force, so the torque is
unaffected (drive 0.0-0.4).

**what the yaw rate follows**, 200 ms windows, 90 per seed, pearson r:

| run | L-R push drive | L-R lift drive | L-R tarsal load | off lh | off rh | load lh | load rh |
|---|---|---|---|---|---|---|---|
| pushexc x4 s11 | +0.06 | -0.42 | -0.38 | +0.32 | **-0.38** | -0.37 | +0.34 |
| pushexc x4 s12 | +0.07 | -0.22 | -0.47 | **+0.49** | -0.46 | **-0.61** | +0.49 |
| s3 best s11 / s12 | -0.21 / -0.14 | +0.00 / -0.15 | +0.01 / -0.23 | -0.32 / -0.02 | +0.01 / -0.12 | | |

fitting yaw rate = b0 + b1 (off lh - off rh) on both pushexc x4 seeds: b1 = +49.5 deg/s per unit, b0 -1.6, r 0.49; mean (off lh - off rh)
is -0.34 in s11 and +0.05 in s12, and the line predicts -18.4 and +0.8 deg/s against the measured -17.8 and +0.1. the same fit on the middle
or front pair predicts -8.8 / -8.8 (it cannot tell the seeds apart). for s3, base and pushMN x2 no pair's fit exceeds |r| 0.39, and their
drifts are 1-4 deg/s.

**body side, ruled out.** the hind map's coxa DOFs are the same to 1e-4 on lh and rh (`results/body_dof_signs.json`: fwd -0.36717 /
-0.36720, up +0.50543 / +0.50549); the start pose settles to the same load per side (tarsi 1.32 / 1.28 / 2.26 uN on both). the force map
(f_w) is per leg from the file's counts and not symmetric (depressor capacity lh 1.86 vs rh 3.91, levators lh 3.98 vs rh 2.19), but it is
identical in both seeds, as the neural asymmetry is, and the seeds turn differently.

**verdict.** pushexc x4: **a per-leg turn, the hind pair's stance share**, which accounts for all of the between-seed difference (-18 vs
+1 deg/s). it is dynamic (the same vector, a different seed, no turn), so the solver sees it as noise unless the objective penalises
curvature; progress = speed along the heading does not (0.41 mm/s either way). s3: a per-leg turn with a **cord-side cause**: the right
middle leg pinned up (off 0.79-0.80, 0.22-0.26 uN) on both seeds, because its push pool is silent (depressors 0.0 Hz, Ti extensors 0.1,
while its levators run 12.8-13.3), and in s3's cord-alone run the same pool is silent without a body (rm depressors 0.0 vs lm 0.7, Ti
extensors 0.5 vs 6.8): the 09-23 "lean, cord-side", now on the push side. -2 to -4 deg/s.

**the speed.** the 4.7 mm/s is mostly millisecond jitter: on 100 ms steps pushexc x4 moves 1.9-2.0 mm/s, +0.31 / +0.39 along the heading
and 1.34-1.37 across it; s11's path is 34.8 mm long and ends 3.0 mm from its start (s12: 36.3 mm, 9.8 mm).

## 3. the runaway

**the loops are small.** pushexc -> pushexc is 4,236 synapses, 4.5 % of pushexc's own excitatory input (per type 1.4-17.3 %, the largest
IN20A.22A028). two-step loops through the push pools' other 1,091 excitors (196,200 synapses onto the push pools against pushexc's
33,605): pushexc -> them 10,729, them -> pushexc 33,374, loop weight sum(min) 4,293 through 175 cells. the largest relay is IN19B003
(2,120 in from pushexc, 1,152 back). the negative loop: pushexc -> pushinh 2,794 (2.0 % of pushinh's E), pushinh -> pushexc 8,263 (9.1 % of
pushexc's I). pushexc's own input is balanced by count, E 95,168 / I 90,405.

**intrinsic, not recurrent.** pushexc's rate in the first 100 ms (the DNg100 ramp has barely begun) against its mean after the warm-up,
Hz per cell:

| gain | 20A/22A early -> late | 04B | 12A / 19A010 / 17A017 |
|---|---|---|---|
| x1 (base) | 0.0 -> 0.0 | 0.0 -> 0.0 | 0.4 -> 1.3 |
| x2 | 3.6 -> 2.4 | 2.0 -> 0.6 | 6.1 -> 6.9 |
| x4 | 37.5 -> 24.7 | 42.7 -> 29.7 | 23.2 -> 15.5 |
| x8 | **79.9 -> 60.6** | **94.7 -> 83.4** | 45.7 -> 28.0 |
| x16 | 127.5 -> 105.7 | 151.7 -> 117.4 | 78.9 -> 71.5 |

they are fastest before the network is up and slow down after it: a recurrent runaway would build. the size path scales the cells'
inputs x g, their threshold to 7 / g mV (0.875 mV at x8) and their membrane noise x g, so from x4 up the cells fire on their own noise.
the lever is a switch: silent at x1, 1-4 Hz at x2, 25-30 at x4, 60-83 at x8.

**the push pools follow one to one** (mean Hz per MN, both seeds):

| type / pool | base | x2 | x4 | x8 | x16 | pushMN x2 | pushMN x4 |
|---|---|---|---|---|---|---|---|
| IN20A.22A001 | 0.0 | 3.9 | 32.5 | 80.6 | 128.0 | 0.0 | 0.0 |
| IN20A.22A004 / 005 | 0.0 | 0.6-0.8 | 29.0-29.4 | 86.2-91.6 | 123.7-129.5 | 0.0 | 0.0 |
| IN04B031 | 0.0 | 0.1 | 27.6 | **104.1** | 147.8 | 0.0 | 0.0 |
| IN12A001 | 0.0 | 0.0 | 2.2 | 10.3 | 77.2 | 0.0 | 0.0 |
| IN19A010 | 4.5 | 23.0 | 34.8 | 29.3 | 71.2 | 3.7 | 2.2 |
| IN13A006 (pushinh) | 0.1 | 0.2 | 9.6 | 37.0 | 108.9 | 1.4 | 5.5 |
| IN16B020 (pushinh) | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| **IN19A008 (levinh)** | 59.2 | 81.9 | **162.2** | **200.0** | 221.6 | 68.8 | 86.3 |
| MN depressors | 0.2 | 3.7 | 31.8 | 77.0 | 111.7 | 4.9 | 23.4 |
| MN Ti extensors | 0.4 | 1.6 | 31.3 | 73.6 | 88.9 | 9.5 | 33.6 |
| MN levators | 6.2 | 5.0 | 1.9 | 1.2 | 1.4 | 5.1 | 4.1 |
| MN promotors | 4.4 | 4.9 | 8.1 | 16.8 | 27.7 | 4.4 | 3.0 |

**the balance.** by count, scaling pushexc's outgoing weights (a proxy; the size path scales inputs, not outputs) takes the depressors'
E / I from 1.17-1.50 at x1 to 1.98-2.60 at x4 and 3.07-4.06 at x8; the Ti extensors' from 1.26-1.59 to 1.83-2.86 and 2.61-4.55. pushexc is
23-27 % of the depressors' E and 15-27 % of the extensors'. by rate (synapses x the logged presynaptic Hz, per target MN, the logged sets
only):

| per MN | x1 | x2 | x4 | x8 | x16 |
|---|---|---|---|---|---|
| depressors: pushexc E | +0.5 | +4.0 | +22.0 | +51.5 | +89.2 |
| depressors: levinh + pushinh I | -5.8 | -5.9 | -5.5 | -5.4 | -6.5 |
| Ti extensors: pushexc E | +0.1 | +1.2 | +18.4 | +46.8 | +82.9 |
| Ti extensors: pushinh + levinh I | -3.5 | -3.7 | -6.3 | -10.7 | -23.6 |

the brake on the depressors does not move at all; on the extensors it grows at a sixth of the drive's rate (x4 -> x8: +4.4 against +28.4). the push inhibitors are
mostly asleep (IN16B020 0 Hz at every gain; IN19A005, IN08A007, IN08A002, IN13A014 2-9 Hz and *falling* with the gain); only IN13A006
follows (0.1 -> 109 Hz). that is why `pushinh` did nothing at any gain in the probe.

**the order.** at x4 no pushexc type averages above 35 Hz, and the types over 100 Hz from the first 200 ms are IN16B016 (187 Hz already at
x1, gain-independent) and IN19A008 (`levinh`, 162, driven by pushexc: IN20A.22A007 1,958 synapses, IN17A017 1,582, IN19A010 661,
IN20A.22A028 634, IN20A.22A001 520). at x8 the first pushexc types past 100 Hz (200 ms mean) are IN04B031, IN20A.22A004 and 005 (within
the first 200 ms), then IN20A.22A001 (0.4-2.4 s); the depressor and extensor pools pass 60 Hz at once (max 92-97); IN13A006 passes 60 at
2.0 s and IN12A001 100 at 18 s (s12). the fall (body force > 3 uN, 200 ms mean) comes at 7.0 s in s12; s11 stays under that line with
0.64 of the weight on the feet. what fails at x8 is two things at once: the push pools above the 60 Hz MN band, and the levators at 1.2 Hz
under IN19A008 at 200 (step 0.58, stance 0.37 in the probe).

**the sub-sets, by target** (synapses per target MN, and the share of the pool's excitatory input):

| sub-set | cells | depressors | Ti extensors | promotors | onto levinh |
|---|---|---|---|---|---|
| 20A/22A (six types) | 63 | 565 (17.2 %) | 382 (11.5 %) | 83 (1.9 %) | 3,399 |
| 04B (two types) | 15 | 12 (0.4 %) | 214 (6.4 %) | 4 (0.1 %) | 11 |
| 12A001 / 19A010 / 17A017 | 14 | 240 (7.3 %) | 137 (4.1 %) | 97 (2.2 %) | 2,363 |
| **pushdep**: IN20A.22A001, 22A028, IN19A010, IN17A017 | 34 | **19.1 %** | 1.5 % | | 3,397 |
| **pushext**: IN20A.22A007 / 004 / 005 / 036, IN04B031, IN04B027, IN12A001 | 58 | 5.9 % | **20.6 %** | | 2,376 |

per type: IN20A.22A001 328 per depressor MN and 2 per extensor; IN20A.22A028 87 / 0; IN19A010 112 / 13; IN17A017 99 / 32; against
IN20A.22A007 95 / 148, IN20A.22A004 27 / 74, IN20A.22A005 28 / 77, IN20A.22A036 0 / 80, IN04B031 10 / 129, IN04B027 3 / 84, IN12A001 29 / 92.
IN12A001 also puts 1,282 synapses onto `pushinh` (most of pushexc's drive onto the push inhibitors), so it is the extensor side's own brake.

**recommendations for the window.**

1. **split pushexc into pushdep and pushext** as above. the hemilineage split does not separate the joints (20A/22A carries 17 % of the
   depressors and 12 % of the extensors); the target split does (19 / 2 % and 6 / 21 %). the extensor side saturates first (IN04B031 104 Hz
   and IN20A.22A004 / 005 86-92 at x8, while the depressor carriers IN19A010 / IN17A017 sit at 29-39), so one shared gain overdrives the
   knee before the trochanter is where it wants to be, the same shape as the levMN split of ledger 33.
2. **narrow the push gains' bounds to [1, 8]** (params.py has one GAIN_LO / GAIN_HI for every set; this would be per set). the rate is 0
   at x1, 25-30 at x4 and 60-83 at x8; the usable band is roughly x2.5-x6, 21 % of the log axis on [0.25, 16] and 42 % on [1, 8].
3. **a scaling brake.** the push side has no inhibition that follows its drive except IN13A006; `pushinh` as defined is five silent or
   falling cells and one follower. a gain on IN13A006 alone, or on IN12A001's pushinh targets, would be a brake that tracks the push.
4. **the cost to lift** (pushexc -> IN19A008 -> levators) comes mostly from IN20A.22A007 and IN17A017 (3,540 of the 5,773); in the split
   they land in different sets, so the solver can trade it per joint.
5. the size path makes every gain above ~x4 a noise generator (threshold 7 / g, noise x g). an input-only gain on the push sets (no
   threshold or noise scaling) would let the rate follow the drive instead of the gain; that is a change to the stack, for nate, not made here.

## what could not be verified

- no candidate coupling type is logged in any probe or solver run, so section 1 is wiring and sign; whether the cells fire, and at what
  gain they would, is unknown.
- the phase measure uses the premotor cells' swing / stance split by the body's role map; tibia muscles are left out of the phase axis
  (their role changes by leg in forward walking), and glutamate is taken as inhibitory throughout, as the file does.
- the ipsilateral 19A cells' ACh sign (IN19A010, IN19A009; 0.95-0.97 predicted, no ground truth) carries into their K.
- the turn regressions are correlational on 90 windows per seed, two seeds per vector; the per-leg stance share could be the turn's
  effect as well as its cause. that the fit reproduces both seeds' means from one line is the strongest evidence here.
- the "net turn" print in `experiments/body_loop.py` wraps at +-180; any record quoting it for a run that turned more than half a circle is
  wrong by 360 (pushexc x4 s11: +39 printed, -321 turned). not fixed here.
