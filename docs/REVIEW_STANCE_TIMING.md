# review: the stance timing (what ties the lift to the fore-aft swing)

09-24, late. read-only. nothing was simulated and no code of record was edited. every number below comes from one of six new read-only
scripts, run on saved arrays and on `brain_cord.npz`:

    uv run python experiments/solver/review_timing_phase.py --json /tmp/phase.json   # q1, q3: per run (~15 min, FK)
    uv run python experiments/solver/review_timing_summary.py /tmp/phase.json        # q1, q3: the group medians quoted below
    uv run python experiments/solver/review_timing_wiring.py     # q2: who co-targets which pools, the within-leg transfer, the proposed sets
    uv run python experiments/solver/review_timing_activity.py   # q2: the candidates' rates and locks where they are logged
    uv run python experiments/solver/review_timing_drive.py      # q2: what the logged drive onto each pool is made of, standing
    uv run python experiments/solver/review_timing_dng100.py     # q3: DNg100's paths to the two axes
    experiments/solver/review_timing_common.py                   # shared: pools per leg from .cells.npz, xcorr, band-passed phase

runs. "standing" = s10's best at seed 11 (`world/body/loop/solver_best_s10_g001_c04`) plus the re-test's three vectors on seeds 13-15
(`runs/retest_s10`), ten runs, medians. "the replay's cord" = the kin-drive listening arms (`world/body/loop/kd_a_walk`, `kd_ex_walk`
seeds 11 / 12, `kd_rel_walk`; the deaf controls `kd_e_walk_deaf`, `kd_ex_deaf`, `kd_rel_deaf`): the real fly's steps imposed on the body,
the cord under DNg100 100 Hz at the file's weights, its output logged and not applied. `kin_replay.cells.npz` itself is empty (no cord ran
in the replay). pools are the body's role map (`review_levers_common.POOLS`): lev = Tr flexor + Acc. tr flexor; dep = Tr extensor +
Sternotrochanter (+ MNhl01/02); pro = Tergopleural/Pleural promotor + Sternal anterior rotator (+ MNhl62); rem = Pleural remotor/abductor +
Sternal posterior rotator (+ MNhl29); tiflex = Ti flexor + Acc. ti flexor. 10 ms frames, 2 s warm-up cut.

## the lever

**the lift axis and the fore-aft axis each alternate; nothing ties them, and the file's direct wiring ties them the wrong way round.**

- in every standing run, in every leg, levators and depressors are in antiphase (10 / 10 runs, -155 to +168 deg). the fore-aft axis
  alternates in the middle and hind legs. but promotion starts before the lift: the front promotors burst with the levators *and the
  remotors* just before lift-off (co-contraction). the hind promotors fire in stance (swing / stance rate 0.19-0.32) and the hind remotors
  at lift-off. the middle promotors barely fire (0.4-0.9 Hz per cell).
- the feet show the same thing. the standing foot is still loaded for 77-109 deg of its forward movement; the real fly's is loaded for
  about 45.
- the graph: of the interneurons that excite or inhibit two of the four pools, the **wrong pairings** (lev with rem, dep with pro) outweigh
  the right ones (lev with pro, dep with rem) **45,005 to 30,839 synapses**. 68 % of the levators' interneuron excitation comes from cells
  that also excite the remotors more than the promotors, and 20 % from the reverse. every set the solver gains leans the wrong way (purity 0.13-0.42), except coordC (0.68).
- DNg100 cannot set the phase. it reaches the promotors and remotors in one hop and the levators and depressors in two, it inhibits the
  promotors net in every leg, and 49 / 75 / 100 Hz leaves the lift-promotion relation where it was.

**the lever is a `swing` set**: the cells whose input follows the lift and whose output pushes promotion over remotion. mostly remotor
inhibitors, plus the one clean excitatory lev + pro co-driver. then a pure `stancegate` (inhibits lev + pro together, nothing else), and
a `stance` co-driver (dep + rem), in that order. exact lists in section 2.

## 1. the phase relation, per leg

### pool against pool (cross-correlation over -150..+150 ms; the phase of the first pool's spikes in the second pool's 2-15 Hz cycle, vector strength against a rolled null)

r0 = correlation at lag 0. verdict counts are over the 10 standing runs (the rolled null is random: counts move by 1 between draws): in phase |phase| <= 60 deg with VS above the null; antiphase
>= 120; unlocked = VS at or under the null.

| pair | run | lf | lm | lh | rf | rm | rh |
|---|---|---|---|---|---|---|---|
| **lev vs pro** | standing | **+0.56, +7 deg, in phase 10/10** | -0.02, unlocked 7/10 | +0.07, unlocked 9/10 | **+0.38, +14 deg, in phase 10/10** | -0.00, unlocked 10/10 | -0.02, unlocked 8, anti 2 |
| | replay's cord (a) | lev silent (0.0 Hz) | +0.04, unlocked | lev silent | lev silent | +0.02, unlocked | lev silent (0.1 Hz) |
| lev vs rem | standing | +0.37, +22 deg, in phase 10/10 | +0.22, offset +67 (8/10) | +0.04, unlocked 8/10 | +0.31, +23 deg, in phase 10/10 | +0.13, offset +95 (10/10) | +0.26, in phase 3, unlocked 7 |
| pro vs rem | standing | **+0.41, in phase 10/10** | -0.06, anti 5 (silent 2) | +0.06, unlocked 7 | **+0.56, in phase 10/10** | -0.08, anti 4 (silent 6) | -0.03, anti 7 |
| | replay's cord (a) | +0.24, unlocked | antiphase | antiphase | +0.31, in phase | antiphase | antiphase |
| | deaf control | +0.30 | antiphase | antiphase | +0.41, in phase | antiphase | antiphase |
| dep vs rem | standing | -0.03, **anti -170, 9/10** | +0.08, offset -95 | +0.09, unlocked 9 | -0.06, **anti -172, 10/10** | +0.02, in phase 5, offset 5 | +0.02, unlocked 8 |
| lev vs dep | standing | anti 10/10 | anti 10/10 | anti 10/10 | anti 10/10 | anti 10/10 | anti 10/10 |
| tiflex vs pro | standing | tiflex silent | tiflex silent | unlocked 8 | anti 4, unlocked 6 (r0 -0.01) | unlocked 6 | unlocked 7 |

- **front legs: lift and promotion are "in phase", and so are lift and remotion.** the coxa co-contracts. the promotor-remotor
  co-burst is there in the deaf cord too (+0.30 / +0.41), so it is the cord's, not the body's.
- **middle legs: unlocked.** the promotors are 2 cells per leg at 0.4-0.9 Hz, the remotors 14-35 Hz.
- **hind legs: unlocked**, and the promotors run backward (next table).
- **the replay's cord cannot show the lev-pro relation.** its levators are silent in four legs (0.0-0.1 Hz) and unlocked in the other
  two (VS 0.08-0.11). so the target comes from the fore-aft side, where the cord does lock to the real step (next table), and from the
  feet.
- the tibia flexors are tonic everywhere. the cells that fire are 2-5 plateau cells per leg at 46-50 Hz, with step-cycle VS <= 0.04
  standing and <= 0.07 listening. **none of lf's 15 or lm's 11 fire (0.0 Hz)**, standing and listening alike. that left-right hole is
  worth a look for the turn.

### each pool in the leg's own step cycle (0 deg = lift-off; the replay's swing is 0 to 120-150 deg)

sw/st = rate in swing / rate in stance. phase = where the pool's spikes sit in the cycle (circular mean). fwd/back = rate while the foot
moves forward in the thorax frame / rate while it moves back.

| pool | run | lf | lm | lh | rf | rm | rh |
|---|---|---|---|---|---|---|---|
| lev | standing | 1.06, 349 deg | 0.47, 342 | 1.39, 360 (VS 0.08) | 1.06, 349 | 0.53, 336 | 1.01, 342 |
| **pro** | standing | 0.72, 341 (fwd/back 1.46) | **3.47, 25 (6.2)** | **0.19, 229 (0.90)** | 0.66, 335 (0.93) | **2.59, 14 (7.1)** | **0.32, 190 (0.95)** |
| **pro** | replay's cord (a / ex s11-s12) | unlocked | **1.37 / 1.16, 2 / 352 deg** | **1.44 / 1.48, 21 / 23** | 0.76 / 0.84, 280 / 302 | 1.01 / 1.23, 337 / 354 | **1.68 / 1.87, 26 / 33** |
| pro | deaf control | VS 0.02-0.06 in every leg, none locked | | | | | |
| rem | standing | 0.59, 317 | 0.56, 247 | 1.10, **1** | 0.61, 317 | 0.67, 228 | 1.00, **356** |
| rem | replay's cord (a) | 0.85, 277 | 1.04, 341 | 0.85, 170 | 0.94, 320 | 0.81, 181 | 1.08, 148 |
| dep | standing | 1.17, 143 | 1.20, 161 | 0.62, 170 | 1.24, 147 | 0.90, 165 | 0.55, 143 |

- **what the correct relation looks like in this cord's own cells:** the middle and hind promotors fire in early swing (2-33 deg,
  swing / stance 1.2-1.9, fwd/back 1.3-1.9) when the real step is imposed. the lock is sensory: it is gone in the deaf cord.
- **the standing hind legs are the inverse.** their promotors fire in mid-stance (190-229 deg, swing / stance 0.19-0.32) and their
  remotors at lift-off (356-1 deg): **about 170-200 deg from the replay's cord.** the middle legs have the right phase (14-25 deg, within
  10-25 deg of the replay's cord) at a rate too small to matter. the front promotors, remotors and levators all sit at 317-349 deg,
  together, just before lift-off.

### the feet: lift-off and touchdown in the foot's fore-aft cycle

foot x in the thorax frame, 2-15 Hz band, 0 = front of the range, +-180 = back; -180 to 0 = moving forward. circular mean (vector strength).

| run | lf | lm | lh | rf | rm | rh |
|---|---|---|---|---|---|---|
| replay (imposed), lift / land | -135 / +3 (0.66) | -133 / -18 (0.93) | -140 / +1 (0.65) | -131 / -5 (0.92) | -136 / -17 (0.61) | -142 / +2 (0.73) |
| standing, lift / land | -87 / +8 (0.32) | -100 / +59 (0.40) | -71 / +10 (0.28) | -101 / -0 (0.27) | -103 / +58 (0.48) | -72 / +15 (0.36) |
| standing minus replay, lift | +48 | +33 | **+69** | +30 | +33 | **+70** |
| standing minus replay, land | +5 | **+77** | +9 | +5 | **+75** | +13 |

every standing foot stays down through the first 77-109 deg of its forward movement; the replay's through about 45. the hind feet are
worst (+70 deg), which is where the promotors fire in stance. the middle feet also land 75 deg late, after their backward movement has
begun. timing locks at 0.27-0.48 standing against 0.61-0.93 in the replay.

## 2. the wiring between the two axes

sign is per presynaptic cell, so no single cell can inhibit the levators and excite the remotors. the stance gate has to be one of two
things: an inhibitor of lev + pro together, or an excitor of dep + rem together. per cell and leg, a coupling is right when its two
targets are {lev, pro} or {dep, rem}, and wrong when they are {lev, rem} or {dep, pro}. each pairing is scored min(synapses onto the two
pools) and summed over legs.

**the whole file** (intrinsic + ascending cells): right 30,839, wrong 45,005. excitatory cells: right 20,426, wrong 29,045. inhibitory
cells: right 10,413, wrong 15,960.

| pool | its interneuron excitation | share from cells that also excite the right partner more | from cells that also excite the wrong partner more |
|---|---|---|---|
| lev | 46,290 | 20 % (pro > rem) | **68 %** (rem > pro) |
| dep | 87,223 | 29 % (rem > pro) | **51 %** (pro > rem) |
| pro | 84,188 | 19 % (lev > dep) | 32 % (dep > lev) |
| rem | 112,574 | 36 % (dep > lev) | 27 % (lev > dep) |

**the solver's sets** (purity = right / (right + wrong)): lift 0.25, release 0.42, hold13A 0.13, cmdinh 0.33, levinh 0.40, subnet
0.36, pushdep 0.26, pushext 0.32, coordC 0.68, coordI 0.38. `lift`'s IN21A010 excites lev 4,798 / rem 1,105 / pro 126. `subnet`'s
INXXX464 excites lev 2,572 / rem 1,699 / pro 715, and fires in late stance standing (20 Hz, swing / stance 0.42, phase 0.85). so the lift
the solver found starts from cells that co-drive the remotors.

the logged drive onto the pools, standing (Hz x synapses x sign, median of 10 runs): lev -621k from wrong couplers against -53k from
right ones. IN19A008 (72 Hz), IN16B016 (165 Hz, unlocked, VS 0.04) and IN19A007 (100 Hz) are the brakes. IN16B016 alone is -119k onto
the promotors. most inputs are unlogged, so this sum is partial.

### the candidates

"standing": not logged in any of the 10 runs (the body logs only the gained sets' types). "listening": `kd_ex_walk`, the file's weights,
against its deaf control.

| set | type | cells | sign | L/R | lev | dep | pro | rem | right / wrong | lift -> promote K | listening |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **swing** | IN17A052 | 12 | + | 6/6 | 632 | 0 | 4,946 | 6 | 632 / 6 | +143 | 5.8 Hz, swing 1.26, phase 0.02, VS 0.12 / null 0.06 (deaf 0.03) |
| | IN17A061 | 11 | + | 6/5 | 1,502 | 37 | 432 | 159 | 226 / 166 | -5 | 0.3 Hz, weak lock |
| | IN19A016 | 12 | - | 6/6 | 119 | 617 | 36 | 10,684 | 617 / 152 | +180 | not logged |
| | IN08A043 | 20 | - | 10/10 | 14 | 59 | 0 | 4,963 | 59 / 14 | +234 | not logged |
| | IN16B061 | 9 | - | 5/4 | 0 | 713 | 65 | 353 | 339 / 65 | +4 | not logged |
| | IN08A036 | 28 | - | 14/14 | 0 | 450 | 31 | 390 | 178 / 20 | +4 | not logged |
| **stancegate** | IN12B002 | 6 | - | 3/3 | 425 | 0 | 342 | 0 | 212 / 0 | +8 | not logged |
| | IN16B014 | 2 | - | 1/1 | 292 | 0 | 430 | 0 | 269 / 0 | -6 | not logged |
| | IN08A012 | 2 | - | 1/1 | 219 | 0 | 670 | 0 | 219 / 0 | +10 | not logged |
| | IN16B098 | 6 | - | 3/3 | 102 | 0 | 428 | 0 | 102 / 0 | +6 | not logged |
| | IN16B074 | 6 | - | 3/3 | 263 | 0 | 350 | 0 | 101 / 0 | -20 | not logged |
| | IN13B033 | 8 | - | 4/4 | 321 | 13 | 184 | 0 | 83 / 13 | +36 | not logged |
| **stance** | IN21A017 | 8 | + | 4/4 | 19 | 683 | 29 | 4,365 | 683 / 48 | +1 | 1.1 Hz, **stance 0.16, VS 0.57** / 0.29 |
| | IN01A011 | 6 | + | 3/3 | 42 | 763 | 14 | 746 | 233 / 56 | +57 | 2.6 Hz, stance 0.71, phase 0.79 |
| | IN01A020 | 2 | + | 1/1 | 24 | 552 | 0 | 543 | 520 / 24 | -34 | silent |
| | IN18B006 | 2 | + | 1/1 | 11 | 1,184 | 8 | 1,252 | 392 / 19 | +1 | silent |
| | INXXX032 | 6 | + | 3/3 | 0 | 684 | 28 | 865 | 361 / 28 | -2 | silent |
| | IN18B038 | 10 | + | 5/5 | 5 | 178 | 0 | 1,773 | 172 / 5 | -6 | silent |
| | IN12A027 | 6 | + | 3/3 | 0 | 172 | 41 | 965 | 167 / 0 | +10 | silent |

K is the within-leg transfer through the leg-local premotor layer (`review_timing_wiring.py`): the lift phase arriving at the cell
times its signed push toward promotion over remotion. > 0 means lift -> promote. whole file: +10,845 / -9,285.

| set | types | cells | E / I | soma L / R | purity | K | share of the pools' interneuron input | right synapses per leg (lf lm lh rf rm rh) |
|---|---|---|---|---|---|---|---|---|
| swing | 6 | 92 | 23 / 69 | 47 / 45 | 0.83 | +559 | rem 7.8 %, pro 3.7 %, lev 2.8 %, dep 1.2 % | 399 324 164 292 522 350 |
| stancegate | 6 | 30 | 0 / 30 | 15 / 15 | 0.99 | +33 | lev 2.0 %, pro 1.6 % | 204 254 0 83 431 14 |
| stance | 7 | 40 | 40 / 0 | 20 / 20 | 0.93 | +28 | rem 4.9 %, dep 2.8 % | 215 540 608 206 336 623 |

no set shares a cell with an existing set. soma sides are balanced. the output is not symmetric by leg. IN17A052 puts 183 right synapses
on lm and 421 on rm. stancegate reaches no hind leg (lh 0, rh 14). IN16B061 and IN08A036 reach only the front pair. IN08A043 reaches only
the hind pair.

**predictions** (x2 then x4, each alone on s10's best, logged with `--log-x` on its own types):

- **swing up.** the remotors pause during the lift: IN19A016 and IN08A043 take lift-phase input (K +180 / +234) and inhibit rem
  (10,684 / 4,963 synapses). IN17A052 adds a promotor push at lift-off (it locks to the imposed swing at phase 0.02). expected: front
  pro-rem r0 goes from +0.41 / +0.56 toward antiphase, front lev-rem from +0.37 / +0.31 toward 0, hind pro swing / stance rises from
  0.19-0.32 toward the replay cord's 1.4-1.9, and the lift phase in the fore-aft cycle moves from -71..-103 toward -130..-140. the risk:
  if the inhibitors fire tonically, it cuts the stance sweep (amplitude). pushMN's x2.7 on the remotors is the headroom. the right-middle
  bias (IN17A052) may steer him.
- **stancegate up.** lev and pro are held down together. that helps only if the cells fire in stance, which no array shows (none is
  logged). tonic firing would lower both, and the middle promotors are already near silent. probe at x2 and at x0.5.
- **stance up.** dep and rem are driven together: front dep-rem moves from antiphase (-170) toward in phase, and lift-promotion does
  not move. risk: the same door as pushMN / pushdep. left out on purpose: IN01A015 (the largest dep + rem co-driver, 1,393 right, and
  DNg100's main remotor path) and IN01A016. in the listening cord they fire in the imposed *swing* (swing / stance 1.33 / 2.83).
- a gain down worth one probe arm: `subnet` is x5.9 and carries INXXX464, which co-drives lev and rem in late stance, and IN09A002,
  which is DNg100's main promotor brake (-85k two-step). splitting subnet would take them out.

## 3. the descending command

| pool | DNg100 direct synapses | two-step signed drive, net (E / I) | hops (edges >= 5 syn) | main intermediates |
|---|---|---|---|---|
| lev | 65 | +99k (+304k / -205k); net + only in lm, rm | 2 (1-3) | INXXX464 +161k, AN07B003 +77k, IN16B016 -75k, IN09A002 -42k |
| dep | 157 | +224k | 2 (1-2) | IN01A015 +236k, IN13B006 -119k, IN19B004 +76k |
| pro | 476 | **-165k, net - in every leg** | 1 (1-2) | IN09A002 -85k, IN21A001 -72k, INXXX464 +69k, IN19A005 -54k, IN16B016 -51k |
| rem | 621 | **+398k** | 1 (1-2) | IN01A015 +539k, IN19A016 -358k, IN01A023 +163k, IN09A002 -154k |

- the paths differ. the command reaches the fore-aft pools in one hop and the lift pools in two. it presses toward the stance sweep
  (+rem, +dep, -pro). its lift drive runs through wrong couplers (+148k of lev's two-step drive, against -20k through right ones).
  path overlap between the lev and pro drives is 0.28; between lev and rem it is 0.49.
- a tonic rate can scale these paths but not order them in time. only a phasic element on one path could, and the only phasic ones
  here (IN01A015, IN19A016) lock through the senses, not through the command.
- the probe arms (`runs/probe_p3`, 2 seeds each, on P2's standing base):

| DNg100 | lev-pro r0 lf / rf | pro-rem r0 lf / rf | lift phase lf / lm / rm | land phase lm / rm | rem Hz lf | tiext Hz rh | lf steps/s |
|---|---|---|---|---|---|---|---|
| 49 Hz (base) | +0.57 / +0.32 | +0.31 / +0.47 | -86 / -155 / -110 | +87 / +64 | 29 | 25 | 3.3 |
| 75 Hz | +0.55 / +0.27 | +0.25 / +0.41 | -88 / -153 / -133 | +97 / +98 | 41 | 36 | 2.6 |
| 100 Hz | +0.55 / +0.29 | +0.28 / +0.38 | -95 / -147 / -132 | +105 / +91 | 44 | 51 | 1.8 |

  the lev-pro relation does not change with rate (front in phase, middle and hind unlocked at every rate). the rate raises the remotors
  and the tibia extensors (tonic stance drive), slows the front stepping, and makes the middle landings later (+87 -> +105). **the rate
  is not the phase knob.** the plateau (`--pic`) sits on tibia flexor cells that fire tonically at 46-50 Hz and lock to nothing, so it is
  not one either.

## caveats

- the pools are the body's role map. "Pleural remotor/abductor" is partly an abductor, and in the middle and hind legs much of the foot's
  fore-aft motion is coxa rotation. if the map is wrong, "wrong coupling" belongs to the map as much as to the file. the promotors' fwd/back
  ratio in the middle legs (6-7) says the map moves the foot the right way there.
- the replay's cord ran at the file's weights under DNg100 100 Hz, not at s10's gains, and one clip loops (steps not independent).
- the inhibitory candidates have never been logged, so their rates and phases are unknown. log them in the first probe.
- the band-passed phase needs a rhythmic reference. where the reference pool is sparse (middle promotors), "unlocked" also means "too few
  spikes to say".
