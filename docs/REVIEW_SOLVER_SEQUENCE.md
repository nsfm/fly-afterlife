# review: the solver's next knobs and runs, after the push probe (09-24, ~21:15, second pass)

scope: the push probe (`experiments/solver/runs/probe_push/`, 16 candidates x 2 seeds on s6's best), s9's first generations (on v4:
`runs/s9_v4_1gen`; on v5: `runs/s9`), the replay, `brain_cord.npz`. every score below is **v5** (`objective.py`, version "v5": v4 plus
0.30 x clip((max(|pitch mean|, |roll mean|) - 10) / 20, 0, 1)). no simulation was run; nothing was committed; no existing file was changed.
one new read-only script, and the three from the first review:

    uv run python experiments/solver/review_probe.py          # the probe's motion: thorax velocity in its own frame, each foot's stroke
                                                              # and fore-aft velocity in stance (forward kinematics), the motor pools by leg
    uv run python experiments/solver/review_probe.py --lean   # every standing probe run: the mean pitch against the loads, the hind feet, the pools
    uv run python experiments/solver/review_probe.py --sides  # the fourteen sets by side: cells, and signed synapses onto left / right leg MNs

## the findings, first

1. **stop s9 now.** it is repeating the v4 attempt's generation 0 exactly (the same CMA seed, the same start, the same eight vectors):
   7 of 8 fell on at least one seed, the best is 0.157 against its start's 0.356. sigma0 0.2 puts the samples 2.8-5.1 octaves (in log2 gain,
   over the twelve gains) from the start, and the window the probe found is about one octave wide (pushexc x2-x4; pushMN x2 good, x4 falls).
   CMA's next mean is drawn toward the two survivors (subnet x8-16, levinh x2-8), away from the probe's vector. four hours of this is four
   hours in the fall zone.
2. **the lean is a gain, and it is the hind leg's promotors.** pushexc x4 stands at +37 / +33 deg pitch with the hind feet pulled 0.6 mm
   forward under the body (stance foot x -1.4 / -1.5 mm against -2.2 in pushMN x2 and -2.1 in the replay), the hind promotors at 8-11 Hz
   (2.5-4.6 in pushMN x2), the hind remotors at 0.2 (3.7-4.6), and the middle tibia extensors at 63-67 Hz (15-16), the hind depressors at
   39-44 (7-11): the rear is jacked up behind the middle legs and he tips onto his face. the wiring says why: the eleven pushexc cells put
   1,908 synapses onto the hind promotor pools and 239 onto the hind remotors (8 to 1), most of it from IN12A001 (646), IN20A.22A007 (383),
   IN19A010 (342) and IN20A.22A001 (263). pushMN raises the remotors with the extensors and does not lean (3.7 / 0.7 deg).
3. **the forward problem is thrust, not heading.** in stance the replay's feet sweep back at 6.5-12.8 mm/s (front and middle; hind 1.8-2.1).
   every probe arm's feet sweep back at 0.1-1.1 mm/s, and under pushexc x4 the hind feet move forward in stance (+0.5 to +1.8 mm/s: they
   brake). the turn is not a set asymmetry (the sets are split 15 / 15, 46 / 46 ...; their synapses onto left and right leg MNs are within
   0.93-1.14 of each other for every set with more than 2,000) and not a steady one (pushexc x4 turns -315 deg on seed 11 and +1 deg on
   seed 12). the objective's forward read is not fooled by it: along the instantaneous heading (1 ms) and along the window-mean heading
   (0.1, 0.5, 1 s windows) agree within 0.1 mm/s on every probe arm. **no heading term.**
4. **pushinh is dead.** 0.25-16, the extensors stay at 0.0 Hz at every gain and the score moves only down (0.30 -> 0.23). drop it from the
   vector (freeze at x1).
5. **v5 is the right shape; keep it and add nothing yet.** the lean it charges is a direct, unfakeable read; a front / hind load share
   would read the same axis less well (front share 0.43-0.47 at +33 to +37 deg AND 0.44 at -29 deg: it rises with the lean in either
   direction, and the replay's own 0.30 / 0.26 / 0.44 is not a target). under v5 the best vector in hand is **pushMN x2 (0.451)**, not
   pushexc x4 (0.356).

## 1. the next probes, in order

a body run is ~190 s at sixteen single-thread processes; up to 32 runs is two waves, ~7 minutes. every probe: two seeds (11, 12), v5, and
these reads beside the score (all in `review_probe.py` / `probe.py` already or one line away): the lean, the hind stance foot x, the stance
foot velocity per leg (thrust), the hind promotor and remotor rates, the middle Ti extensor rate, forward speed, M.

**which pairs matter, argued from the wiring and the probe:**

| pair | verdict | why |
|---|---|---|
| pushexc x pushMN | **the one that matters** | complementary on the leg: pushexc gives the knee (tibia range 18-62 deg at x4, from 3-9) and the support (M 1.00), and the hind promotors (the lean); pushMN gives the remotors (middle 11-29 Hz, hind 3.7-4.6) and the coxa sweep (middle coxa range 34-50 deg, from 7-18). they compound on the same extensor MNs (pushexc -> pushMN cells: 30,801 synapses), so the grid must go down in pushexc as it goes up in pushMN |
| pushexc x levinh | second | s6's levinh is x7.6, pushexc drives levinh further (+5,773 synapses), and at pushexc x4 the middle levators fall to 0.2-0.8 Hz: the swing's lid. levinh also brakes the push MNs (-2,808) |
| pushexc x subnet | third, one-at-a-time | subnet's route to the push ran through pushinh (+9,742), which the probe shows is dead; what is left is the levators (+77 per middle cell) and a direct +43-61 per Ti extensor cell. s9's candidate with subnet x10.5 at pushexc x4.04 fell |
| pushexc x DNg100 | one-at-a-time | s6 chose 49 Hz, the low end, under the kneeling posture; the command's own inhibitor (IN19A004, in cmdinh) rises with it |
| pushexc x pic G | one-at-a-time | the twitch is co-contraction (extensors 21-31 Hz against flexors 7-10 in the same legs); G is the small flexors' plateau (0.75 in s6) |
| pushexc x lift | last | lift's targets are the levators (11-15 % of their E) and pushinh (dead); levinh is the bigger lid on the same cells |
| pushexc x pushinh | redundant | pushinh does nothing (finding 4) |

**P2: support x thrust (20 runs, 2 waves).** on s6's best (the probe's base), pushexc x pushMN:

| pushexc \ pushMN | 1.4 | 2 | 2.8 |
|---|---|---|---|
| 1 | new | (probe: 0.451) | new |
| 2 | new | new | new |
| 2.8 | new | new | new |
| 4 | new | new | - (runaway expected) |

ten new candidates, 20 runs. the answer is a cell with lean < 10 deg, M >= 0.9, the hind stance foot at <= -2.0 mm and the middle feet
sweeping back faster than -1.5 mm/s. the number that says it worked: v5 above 0.48 (pushMN x2's 0.451 plus three two-seed noise sds; the
probe's own seed noise on the mean is 0.009). if no cell beats pushMN x2 alone, pushexc's support cannot be had without its lean from
these sets, and the next lever is a split (below).

**P3: the swing side and the command, one at a time on P2's best (20 runs).** levinh x1, x2.8 (from 7.6); subnet x1, x2.3 (from 4.7);
DNg100 75, 100 Hz (from 49); pic G 0.4, 1.0 (from 0.75); lift x0.5, x2 (from 1.22). ten candidates. a knob that moves v5 by more than 0.03
(or forward speed by more than 0.3 mm/s) either way enters the search; one that does not is frozen at P2's value.

**P4 (conditional, 8-12 runs): the best two of P3 crossed, 2 x 2**, only if both moved the score the same way (a check that they add).

**P5 (only if P2-P4 leave forward speed under 1 mm/s): a thrust lever.** needs a code change in `params.py` (not made here): split `pushMN`
into `extMN` (Ti extensor + Tr extensor + sternotrochanter, 37 cells) and `remMN` (pleural remotor / abductor + sternal posterior rotator +
MNhl29 on the hind legs, ~36-40 cells), and add `remexc`, the remotors' top excitors outside every set: IN21A012 (1,178 / 2,003 / 1,687 synapses onto the
front / middle / hind remotors), IN03A047 (2,201 middle), IN03A036 (2,746 hind), IN21A017 (2,570 hind), IN03A064, IN03A010, IN03A066,
IN01A015. probe `remMN` x1.4 / 2 / 2.8 and `remexc` x2 / 4 on P4's best (10 runs). this is the lever that should turn a stance into a stroke.

## 2. heading: do nothing to the objective

| run | forward mm/s (1 ms, the objective's) | along the mean heading, 0.1 / 0.5 / 1 s windows | net straight line | yaw rate deg/s (net turn over 18 s) |
|---|---|---|---|---|
| the replay | 10.63 | 10.55 / 9.65 / 7.18 | 0.33 | -81 (-760) |
| base (s6 best) s11 / s12 | 0.48 / 0.48 | 0.49-0.47 | 0.48 / 0.43 | +1.2 / +4.0 |
| pushexc x4 s11 / s12 | 0.41 / 0.42 | 0.38-0.33 / 0.43-0.44 | 0.16 / 0.54 | -17.6 (-315) / +0.1 (+1) |
| pushMN x2 s11 / s12 | 0.68 / 0.67 | 0.66-0.67 / 0.65-0.67 | 0.69 / 0.66 | +0.5 / +2.5 |

the living fly turns four times harder than anything the solver makes and walks 10 mm/s along its heading while going nowhere in a
straight line (0.33 mm/s). a displacement or straightness term would score the replay near zero. a turn-rate penalty would charge the fly
for being a fly. the forward read along the instantaneous heading already pays only for going the way he faces, and it agrees with the
window reads on every arm. the motion that is not forward is oscillation: at 50 ms the thorax's fore-aft velocity has sd 2.2-2.5 mm/s
around a mean of 0.4 under pushexc x4 (the replay: sd 5.9 around 10.6), which is the twitch, and the wobble term already charges it.

the sets are symmetric (`review_probe.py --sides`): cells per side 15 / 15, 12 / 12, 9 / 9, 6 / 6, 7 / 7, 18 / 18, 46 / 46, 18 / 18, 37 / 36;
signed synapses onto left / right leg MNs 1.02 (lift), 0.96 (release), 0.93 (levinh), 1.20 (subnet), 1.03 (pushexc), 1.14 (pushinh);
hold13A 1.29 and cmdinh 0.51 are on small totals (-1,738 / -1,351, -608 / -1,182). the leg MNs are 189 left, 184 right (the right front
has 4 remotors to the left front's 6). the body's own right-side fault (the right hind barely lifts under the replay and the puppet) is
the likelier source of any steady bias; none shows as a steady turn here.

## 3. the search sequence (tonight, then tomorrow)

**what to freeze and what to search.** from P3's verdicts: search at most eight numbers: pushexc, pushMN (or extMN / remMN after P5),
levinh, subnet, levMN_m, dng100_hz, pic_g, plus any P3 knob that moved the score. freeze at s6's values the gains s6's top ten agreed on
and that have no path to the lean or the thrust: hold13A (x0.66), cmdinh (x1.44), release (x0.99), levMN_f (x3.86), levMN_h (x3.80),
lift (x1.22, unless P3 moves it). drop pushinh. with eight dimensions pycma's default popsize is 10, so popsize 8 (one wave) is close
enough; with fourteen it is not.

**sigma0 from the window.** the good region is about one octave wide in the push gains (0.17 in the cube). a CMA sample lands about
sigma0 x sqrt(n) from the mean; for that to stay inside ~1 octave, sigma0 = 0.17 / sqrt(8) = **0.06** (0.36 octave per gain) on eight
dimensions, 0.045 on fourteen. s9's 0.2 on fourteen is 4.5 octaves.

**the stall rule.** the v5 seed noise on a two-seed mean near these vectors is 0.009 (the probe's eleven standing arms); on the s3 / s6
data it was 0.015. stop a run when the best-so-far has not risen by more than 0.03 in 12 generations, or when CMA's step falls under
0.02 in the cube, or at its hour cap, whichever is first. then re-run its top three on seeds 13, 14, 15 before calling any of them best.

**the ordered list** (each needs the code changes flagged; a run's question and the number that answers it):

| # | when | what | settings | the question | the number that answers it |
|---|---|---|---|---|---|
| 0 | now | stop s9 | - | - | (generation 0: 7 of 8 fell, best 0.157) |
| 1 | tonight, ~7 min | P2 (support x thrust grid) | 10 candidates x 2 seeds, v5 | can support come without the lean | a cell > 0.48 with lean < 10, M >= 0.9 |
| 2 | ~7 min | P3 (one at a time on P2's best) | 10 x 2 | which swing / command knobs matter | \|delta v5\| > 0.03 or \|delta fwd\| > 0.3 mm/s |
| 3 | ~5 min, if two P3 knobs moved | P4 (2 x 2) | 4 x 2 | do they add | the cross above both singles by > 0.03 |
| 4 | code | `--freeze` (names held at the start's values), per-set bounds (pushexc, pushMN in [0.5, 6]), `--sigma0-per` or pycma `CMA_stds` | - | - | - |
| 5 | tonight, 3 h cap | **s10**: CMA from P2-P4's best, the <= 8 searched gains, v5 | sigma0 0.06, popsize 8, CMA seed new, the stall rule | can the free gains turn support into distance | forward >= 1.5 mm/s at lean < 10, wobble < 8, M >= 0.9 (v5 >= ~0.55); if the stall comes with forward < 1 mm/s, distance is not in these levers |
| 6 | after s10 | re-evaluate s10's top 3 on seeds 13-15 | 6 runs | is the best real | the five-seed mean within 0.02 of the two-seed |
| 7 | tomorrow, if s10's forward < 1 mm/s | P5 (the split: remMN, remexc) on s10's best | ~10 x 2 | is thrust a remotor lever | stance foot velocity (middle) <= -3 mm/s and forward > 1.5 |
| 8 | tomorrow | **s11**: CMA restart from the mean of s10's top 3 (or P5's best), popsize 16 (two waves), sigma0 0.08, the split vector if P5 moved it | stall rule, 4 h cap | the same question with the thrust lever | forward >= 3 mm/s (a third of the replay) at lean < 10 |
| 9 | tomorrow, in parallel if cores allow, else after | **s12**: a wide v5 throw from the file's vector with pushexc x2.8, pushMN x2 set, all fourteen (minus pushinh) searched | sigma0 0.12, popsize 16, 4 h cap | is there a supported basin that does not inherit s6's kneeling-era gains (levinh x7.6, subnet x4.7, DNg100 49) | a best within 0.03 of s10's with a different vector (more than 1 octave away on three or more gains) |
| 10 | when coord is the largest term left | a coupling set (ledger 26: AN19B009, IN19B005, IN19A011 / 012 / 001 / 016, IN19B003) as one gain, probed x2 / x4 / x8 | 6 runs | does any lever reach left-right coordination | coord above 0.6 (P2's best will be ~0.4-0.46) |

**parameters, added and dropped (the vector after tonight):** drop `pushinh`; freeze hold13A, cmdinh, release, levMN_f, levMN_h at s6's
values unless P3 moves one; split `pushMN` into `extMN` and `remMN` and add `remexc` only if P5 says the remotors carry thrust; add the
coupling set only at step 10. at most ten searched numbers at any time.

## 4. v5: keep it; one thing to log, nothing to add

v5 on the yardsticks and the probe (two-seed means):

| run | v5 | M | step | stance | coord | prog | wobble pen | lean pen | lean deg |
|---|---|---|---|---|---|---|---|---|---|
| the replay | 0.972 | 1.00 | 0.96 | 0.97 | 0.95 | 1.00 | 0 | 0 | 0.6 |
| base (s6 best) | 0.314 | 0.60 | 0.91 | 0.92 | 0.26 | 0.06 | 0.01 | 0 | 1.9-2.5 |
| pushexc x2 | 0.412 | 0.94 | 0.80 | 0.85 | 0.14 | 0.07 | 0.05 | 0 | 6.2-9.6 |
| pushexc x4 | 0.356 | 1.00 | 0.97 | 0.97 | 0.46 | 0.05 | 0.09 | 0.30 | 32.6-37.3 |
| pushexc x8 | 0.068 | 0.75 | 0.58 | 0.37 | 0.30 | 0.00 | 0.30 | 0.30 | 37.7 |
| **pushMN x2** | **0.451** | 0.91 | 0.85 | 0.91 | 0.41 | 0.08 | 0.09 | 0 | 0.7-3.7 |
| pushMN x16 | 0.082 | 0.92 | 0.65 | 0.68 | 0.08 | 0.00 | 0.30 | 0.28 | -28 to -30 |
| pushinh x0.25 .. x16 | 0.30 .. 0.23 | 0.50-0.65 | | | | 0.04-0.07 | | 0 | |

- **the lean term is the right shape.** its free zone (10 deg) sits above everything that walks or kneels (the replay 0.6; s6 1.9-2.5;
  pushMN x2 0.7-3.7; pushexc x2 6.2-9.6) and charges pushexc x4 in full. it reads a pose, which the first review argued against for the
  height; the difference is that 30+ deg of pitch is not a posture a fly holds, and nothing else in the score saw it.
- **the load-share alternative, measured and not recommended:** over the 25 standing probe runs, the mean pitch against the front load
  share has spearman -0.11 and against the hind share -0.48: the load moves forward with the lean in both directions (0.43-0.47 at +33-37
  deg, 0.44 at -29), so a load term would need an absolute value and a target, and the replay's shares are a body's, not a target.
- **heading: nothing** (section 2).
- **log, not score: the thrust.** each foot's fore-aft velocity in stance, from the forward kinematics of the saved joints (~1 s per run):
  the replay -12.8 / -10.7 / -2.1 / -9.5 / -6.5 / -1.8 mm/s (lf lm lh rf rm rh); every probe arm -0.1 to -1.1, and the hind feet of
  pushexc x4 +0.5 to +1.8 (braking). it is the read that says whether a speed is a stroke or a slide, and it should be printed with every
  evaluation from s10 on. scoring it would be a pattern term; speed already pays for it.
- **the co-contraction twitch** (extensors 21-31 Hz against flexors 7-10 in the same legs under pushexc x4): not a term. the wobble
  charges its effect on the thorax (8.2 deg, 0.09); a flexor-extensor term would dictate the pattern.

## what could not be verified

- **P2-P5's outcomes.** the grids are designed from the one-gain probe and the wiring; the compounding of pushexc and pushMN on the
  extensor MNs is a synapse count (30,801), and where it runs away is a guess (the table leaves out pushexc x4 with pushMN x2.8).
- **the promotor account of the lean** rests on rates and counts from two seeds of one vector; the test is P2 (pushexc x2.8 with pushMN
  x2 should lean less than pushexc x4 alone) and, directly, a promotor gain (down) at pushexc x4, which needs a `proMN` set.
- **s9 on v5 past generation 0.** read at 21:10; its generation 0 matches the v4 attempt's vector for vector.
- **the replay's hind legs** (15-18 ms swings, 61-376 um clearance) remain a weak yardstick for anything behind the middle legs,
  including the hind thrust numbers above.
