# proposal: the leg senses as the solver's phase lever (09-25)

read-only. nothing was simulated, nothing committed, no existing code edited. three new read-only scripts, every number below from them
or from a file named beside it:

    uv run python experiments/solver/review_senses_wiring.py     # section 1: each sense class onto its own leg's pools, direct and one hop; the locked interneurons' sensory input
    uv run python experiments/solver/review_senses_phase.py      # section 2: every sense row rebuilt from the saved arrays, in the step cycle, listening vs standing (~30 s)
    uv run python experiments/solver/review_senses_probe.py NAME # section 3: the phase reads for a probe directory beside its v5 (tested on probe_timing)

## the plan, in five lines

1. two of the body loop's sense encodings turn a standing leg into its own positive feedback: the hair plates fire on either side of the
   coxa's neutral, so a retracted coxa drives SNpp45, whose 3,333 direct synapses go to its own remotors; and the load row drives SNppxx,
   whose output pushes promotion over remotion (+3,650 effective synapses), for the whole stance.
2. the position and movement senses carry the real step's phase in the listening cord (claw VS 0.16-0.86, hooks 0.26-0.66) and none in
   the standing vectors (claw <= 0.22, hooks <= 0.29, hair plates <= 0.05); the middle coxae sit at +46 / +48 deg, past the +-45 limit.
3. probe tomorrow with flags that already exist (hp, load, dF/dt lead / lag, hooks off, touch off, claw scale; 10 candidates x 2 seeds on
   s11's best), and the listening rig at s11's gains with one sense class removed at a time.
4. then five small body_loop flags (hair plates split by side, the untyped cells on unloading, a per-pair sense gain, a sensory latency,
   a tonic-senses control), probed the same way, and only then a search with the passing sense scales beside three motor gains.
5. objective: take the stance-path review's per-leg sweep term, normalised per leg pair and capped at twice the speed term (v6), once a
   probe shows the sweep moving; the phase reads (promotor phase, lift / land percentile) stay reads, not scores.

## 1. the senses as they are

### what the body loop drives (`--senses v2`, `experiments/body_loop.py` lines 169-191 for the rows, 484-496 for the rates; the solver's BODY_STACK)

| body row | cell class (types) | cells lf lm lh rf rm rh | reads | rate, Hz per cell | constants and provenance | ledger |
|---|---|---|---|---|---|---|
| `claw_e` | claw_50 (SNpp50: flexion-tuned under `50flex`) | 1 14 18 0 12 17 | femur-tibia angle | 100 x clip(k / 60 deg), k = flexion past 90 deg | the null at 90 deg is Mamiya 2018's (sourced shape); 100 Hz over 60 deg chosen; the label pinned at 85-90 % from wiring | 1, 11 |
| `claw_f` | claw_51 (SNpp51) | 3 9 5 1 6 8 | the same, extension side | 100 x clip(-k / 60) | as above | 1, 11 |
| `hook_f` | hook_39 (SNpp39) | 3 8 7 5 9 7 | knee velocity | 100 x clip(w / 300 deg/s) | chosen; direction from MANC's reflex sign; not gated in walking (Dallmann 2025: hook axons presynaptically suppressed during walking) | 12 |
| `hook_e` | hook_41 (SNpp41) | 1 3 3 2 8 5 | knee velocity | 100 x clip(-w / 300) | as above | 12 |
| `hp` | hair plates (SNpp45 + SNpp52 + xx, one row) | 11 22 14 8 22 20 | thorax-coxa pitch | 30 x \|pitch - neutral\| / 45 deg, **both sides, every type** | 30 Hz chosen; life: 0 inside the working range, 20-60 Hz near the limits (Pratt 2026); the linear ramp is ours | 13 |
| `load` | campaniform (SNpp53, SNpp63; 13) + untyped (SNppxx 79, SNxxxx 10, SNpp55 7, SNta21 2) | 12 24 23 7 27 18 | vertical tarsal force net of the pad (`--load-from tarsi`) | 15 x clip(F / F_stand, 0, 2), F_stand = 10.05 / 6 uN; `--load-deriv` 0 | the rate chosen (no adult CS rate); the CS brief's dF/dt bursts (100-300 Hz, Zill 2024) not used | 3, 6, 10 |
| `tact` | a seeded quarter of the leg's tactile cells | 42 93 97 39 106 103 | contact, F > 0.05 uN | 20, and 100 for 30 ms after each touchdown | chosen; the burst restarts on every chatter (review R5) | 4, 14 |
| `floor_leg_quiet` | club 208, co_unclassified 41 | | nothing | held at 0 | club has no motor connectivity (Lee 2025) | 6 |
| `floor_leg_proprio` | campaniform + untyped (111) | | nothing | 15 tonic, overridden by `load` | | 6, 6a |

- no encoding latency: the rows are computed from the body each ms and enter the graph at the engine's 1.8 ms synaptic delay
  (`flysim.Params.syn_delay_ms`). life: 5-15 ms sensory delay (Karashchuk 2025, `docs/physiology/mechanosensation.md` section 2).
- the cord prefilter (`CORD_STACK`) holds SNpp50 at 40 Hz (ledger 7); no body sense knob reaches it.
- on the ledger: rows 6 / 6a / 7 are the floor and the cord's standing senses; **row 22 is the size CSV, not a sense.** the body's
  encodings are rows 10-14 (with 1, 3, 4). every rate in the table is a construction; the shapes with a source are the claw's 90 deg null
  and the hook's direction.

### which classes reach which pools (`review_senses_wiring.py`, `brain_cord.npz`)

every sensory cell here is cholinergic (sign +1); the sign below is the interneuron's. direct = synapses onto the same leg's pool. one hop
= sum over interneurons of syn(class -> I) x sign(I) x syn(I -> pool) / out(I): the class's synapses onto I, weighted by the share of I's
output that lands on the pool. summed over the six legs:

| class | cells | out syn | direct lev / dep / pro / rem | one hop lev / dep / pro / rem | pro - rem | lev - dep |
|---|---|---|---|---|---|---|
| claw_50 | 62 | 24,615 | 119 / 0 / 0 / 169 | +33 / -121 / -124 / +93 | -386 | +272 |
| claw_51 | 32 | 14,849 | 0 / 395 / 147 / 232 | -163 / +54 / +25 / +55 | -116 | -612 |
| hook_39 | 39 | 14,050 | 27 / 0 / 0 / 0 | -80 / -3 / -4 / -7 | +3 | -49 |
| hook_41 | 22 | 7,380 | 10 / 379 / 10 / 112 | -25 / +72 / -1 / +14 | -117 | -466 |
| club | 208 | 106,052 | 8 / 0 / 0 / 0 | +28 / -27 / +19 / +65 | -45 | +63 |
| co_unclassified | 41 | 16,844 | 0 / 37 / 5 / 5 | +14 / -86 / -28 / -2 | -26 | +63 |
| **hair_plate_45** | 53 | 31,654 | 0 / 0 / 22 / **3,333** | -28 / +134 / **-911** / -433 | **-3,789** | -162 |
| hair_plate_52 | 43 | 26,131 | 361 / 1,097 / 281 / 304 | -141 / -119 / -294 / +62 | -379 | -758 |
| campaniform (named) | 13 | 2,362 | 0 / 5 / 0 / 0 | ~0 on every pool | 0 | -7 |
| **untyped** | 98 | 68,080 | 147 / 185 / **1,566** / 268 | -13 / -169 / -181 / **-2,533** | **+3,650** | +118 |
| tactile | 1,924 | 597,994 | 0 / 824 / 466 / 1,015 | +444 / +1,212 / -147 / -202 | -494 | -1,592 |

- **the fore-aft axis has two big sensory doors and they point opposite ways.** SNpp45 excites the remotors (every leg: 194-1,066 direct)
  and, through IN08A006 (-382) and IN03B042 (-129), inhibits the promotors. the untyped cells excite the promotors (1,306 of their 1,566
  direct synapses are SNppxx, the MANC bin that holds most leg campaniforms and extra hair plates) and inhibit the remotors through
  IN19A016 (-629; a `swing` set cell), IN13A062 (-503), IN19A003 (-263).
- **the named campaniforms reach nothing**: 13 cells, 0-6 synapses onto any pool. whatever load reflex the graph has, it is in SNppxx.
- **SNpp52 is not a clean promotor door**: its largest target is the depressors (1,097); pro and rem direct are 281 / 304.
- **the direct share is small**: sensory cells are 1.3 % of the levators' excitatory input, 3.2 % of the depressors', 2.7 % of the
  promotors' (untyped 1.7) and 4.4 % of the remotors' (SNpp45 2.7). a trigger does not need to be large, but a sense scale of x2-x4
  moves a pool's excitation by a few percent, not by half.

the listening cord's locked interneurons (SEAM 09-23 15:00-16:09) and their sensory input (synapses, all legs; share of their excitation):

| type | lock (listening) | main sensory input | sensory share |
|---|---|---|---|
| IN21A022 | swing | hook_39 824 | 0.19 |
| IN03A004 | swing | claw_51 422, tactile 197, SNpp52 179, untyped 103 | 0.04 |
| IN01A025 | swing | claw_51 397, untyped 144 | 0.16 |
| IN13A006 | swing | claw_51 894, SNpp52 233, untyped 210 | 0.10 |
| IN01A007 (in coordI) | swing | tactile 1,248, untyped 703, SNpp45 423, SNpp52 201 | 0.62 |
| IN14A008 / IN13B009 / IN13B004 | swing | tactile 1,384 / 1,017 / 3,211 | 0.36 / 0.14 / 0.16 |
| IN13B013 | swing | claw_50 737, tactile 557, co_unclassified 390 | 0.57 |
| IN21A010, IN17A028, IN17A052, IN19B004, IN01A015 | swing | under 110 synapses from any class | <= 0.02 |
| IN13A002 | stance | claw_50 4,612, co_unclassified 1,624, tactile 887 | 0.72 |
| IN03A007 / IN03A024 | stance | tactile 3,301 / 1,147 | 0.36 / 0.74 |
| IN21A017 | stance | claw_50 756 | 0.10 |

the swing-locked cells hear the step through the claw (claw_51), the hooks, touch and the untyped cells; the cells the solver leans on for
the lift (IN21A010, IN17A028, IN17A052) take almost nothing from the senses, so their lock is second-hand.

### the literature's walking reflexes, the graph, and what the body loop delivers

| reflex (source) | in the graph | delivered by the body loop |
|---|---|---|
| **load -> stance, unloading -> swing.** campaniform load excites depressors and retractors and holds off swing; the unloading of a leg permits its swing (stick insect and cockroach: Zill; Akay & Büschges 2006; Dallmann, Hoinville, Dürr & Schmitz 2017 for the interleg form, from memory, not in the repo's sources; Harris 2022: an unloading-sensitive CS subgroup) | the named CS: absent (0-6 synapses). SNppxx: pro over rem +3,650, lev over dep +118, **the opposite sign on the fore-aft axis** (and SEAM 09-23 12:42: loading the cord raised the middle promotors from 0.1-0.8 to 5.6-7.2 Hz) | tonic F on campaniform + untyped all stance long; no dF/dt. so the stance itself pushes the coxa forward |
| **position -> swing at the posterior extreme** (the swing-triggering reflex: coxal hair plates and the fCO signal the PEP; Cruse's rules, `docs/physiology/interleg.md`) | no clean PEP -> promotor / levator path. SNpp45 -> remotors is the anterior-limit resistance (Pratt 2026: CxHP8 excites posterior movers) | every plate on \|angle\|, both sides: at a retracted coxa SNpp45 fires and drives its own remotors. **positive feedback at the posterior extreme, where life puts the swing trigger** |
| **claw: joint position, the resistance reflex** (Mamiya 2018; Lee 2025's rule; claw -> 13A / 13B / 19A / 8A, Agrawal 2020, Chen 2021) | present: SNpp50 -> IN13A002 4,612, -> Ti extensors 470 (`claw_and_13A.md`) | from the femur-tibia angle; sourced null |
| **hook: movement direction** (Mamiya 2018; suppressed in walking by 9A, Dallmann 2025) | hook_39 -> IN21A022 824; hook_41 -> depressors 379 | ungated: full rate while walking, which life does not do |
| **club: vibration** (no motor synapses, Lee 2025; club -> 10Bα makes flies pause, Agrawal 2020) | 8 synapses onto the pools in all | 0 |
| **reflex reversal** (the active reaction: Bässler; Driesang & Büschges 1996; Akay & Büschges 2006; Hellekes 2012; reviewed in Bidaye, Bockemühl & Büschges 2018) | a state switch, not a wire; not shown in Drosophila (`walking_review.md` section 6) | not deliverable by a rate: the sign is the wiring's |
| **touch** (bristles, 3 ms monosynaptic, gated by proprioceptors: Tuthill & Wilson 2016) | tactile -> depressors +1,212 one hop; lev - dep -1,592 | a quarter of the cells on contact |

Tuthill & Azim 2018 is the review behind the fly's rows. so the graph holds the claw's resistance reflex, the hooks' velocity paths, the
anterior-limit hair plate reflex and a large SNppxx door onto the promotors; it does not hold a named load -> stance reflex. the body loop
delivers the claw honestly, the hooks without their walking gate, and the hair plates and SNppxx with encodings that drive the stance
the wrong way.

## 2. what the listening cord says

the body loop logs no sensory spikes in these runs, but every v2 row is a deterministic rate from the body, so
`review_senses_phase.py` rebuilds them from the saved arrays with body_loop's own formulas. listening = `kd_ex_walk` (the real fly's steps
imposed, the cord at the file's weights under DNg100 100 Hz; `kd_a_walk` and `kd_rel_walk` are the same seed and give identical pools, so
the listening cord is two seeds, 11 and 12); standing = 12 runs (s11's best on seeds 11 / 12, s10's best, the s10 re-test's nine), medians.
phase 0 = lift-off (the imposed swing; in standing, the objective's fine rule on the tarsal force).

### each sense in the step: swing Hz / stance Hz, phase deg (vector strength)

| row | run | lf | lm | lh | rf | rm | rh |
|---|---|---|---|---|---|---|---|
| claw_50 | listening | 8.9 / 8.3, 351 (0.71) | 16.3 / 19.4, 174 (0.25) | 13.4 / 16.1, 177 (0.49) | 11.7 / 8.2, 352 (0.80) | 17.5 / 24.7, 237 (0.16) | 26.3 / 32.4, 167 (0.40) |
| | standing | **0.0 / 0.0** | 0.4 / 0.8, 284 (0.22) | 8.9 / 6.2, 14 (0.08) | **0.0 / 0.0** | 7.1 / 7.4, 298 (0.04) | 3.8 / 4.4, 299 (0.10) |
| claw_51 | listening | 18.9 / 19.9, 160 (0.55) | 8.1 / 3.6, 6 (0.69) | 10.2 / 12.4, 339 (0.47) | 21.1 / 23.2, 153 (0.47) | 3.8 / 1.2, 96 (0.51) | 3.8 / 2.5, 359 (0.86) |
| | standing | **48.4 / 40.6, 77 (0.05)** | 35.8 / 23.8, 91 (0.13) | 1.3 / 1.8, 159 (0.15) | **38.2 / 33.7, 81 (0.04)** | 3.1 / 2.2, 104 (0.12) | 5.6 / 4.5, 100 (0.22) |
| hook_39 | listening | 11.0 / 83.1, 251 (0.47) | 66.0 / 27.1, 90 (0.42) | 75.7 / 12.0, 83 (0.45) | 7.0 / 83.8, 251 (0.43) | 26.3 / 36.9, 154 (0.36) | 87.4 / 6.3, 75 (0.66) |
| | standing | 37.1 / 31.6, 141 (0.12) | 42.7 / 49.9, 180 (0.18) | 24.6 / 18.2, 12 (0.05) | 28.0 / 23.6, 139 (0.11) | 31.8 / 24.0, 135 (0.06) | 23.0 / 23.3, 161 (0.05) |
| hook_41 | listening | 80.3 / 8.2, 82 (0.63) | 22.7 / 57.4, 270 (0.35) | 14.2 / 77.7, 265 (0.34) | 89.7 / 8.9, 74 (0.65) | 52.8 / 41.6, 349 (0.26) | 4.4 / 81.5, 264 (0.52) |
| | standing | 33.5 / 20.2, 7 (0.24) | 41.3 / 27.6, 13 (0.26) | 18.0 / 16.5, 67 (0.07) | 30.8 / 14.9, 14 (0.29) | 25.4 / 18.9, 24 (0.13) | 34.5 / 16.4, 32 (0.17) |
| hp | listening | 5.5 / 6.0 (0.13) | 21.0 / 16.0 (0.18) | 4.3 / 5.4 (0.09) | 5.6 / 3.6 (0.19) | 16.1 / 16.1 (0.02) | 8.7 / 10.0 (0.13) |
| | standing | 4.9 / 4.9 (0.03) | **20.7 / 21.9 (0.01)** | 18.0 / 16.1 (0.04) | 3.8 / 3.9 (0.03) | **28.2 / 28.7 (0.01)** | 12.5 / 11.0 (0.05) |
| load | listening | 2.3 / 14.1, 274 (0.52) | 3.8 / 11.2, 277 (0.44) | 10.6 / 20.1, 253 (0.20) | 1.8 / 17.2, 265 (0.48) | 4.9 / 13.3, 262 (0.39) | 11.8 / 21.1, 240 (0.20) |
| | standing | 0.0 / 16.8, 223 (0.22) | 0.0 / 13.5, 244 (0.36) | 0.0 / 17.9, 210 (0.16) | 0.0 / 16.0, 229 (0.25) | 0.0 / 16.3, 242 (0.29) | 0.0 / 17.3, 206 (0.17) |
| tact | listening | 11.1 / 63.2, 272 (0.50) | 17.5 / 50.5, 275 (0.46) | 50.4 / 79.2, 265 (0.15) | 6.7 / 69.9, 263 (0.47) | 18.8 / 52.7, 261 (0.38) | 61.0 / 80.3, 258 (0.09) |
| | standing | 0.1 / 82.0, 225 (0.19) | 0.0 / 77.3, 248 (0.34) | 0.0 / 72.6, 219 (0.12) | 0.1 / 81.8, 235 (0.24) | 0.0 / 80.7, 246 (0.27) | 0.0 / 75.2, 213 (0.12) |

the coxa pitch against its neutral (p5..p95, median; + = retracted, the foot back; limits +-45 deg):

| | lf | lm | lh | rf | rm | rh |
|---|---|---|---|---|---|---|
| listening (the replay's angles) | -16..+13 (-7) | -40..-3 (-30) | -4..+15 (+7) | -10..+18 (+1) | -33..+39 (+24) | -26..-5 (-14) |
| s11's best, seed 11 | -11..+13 (-1) | **+21..+59 (+46)** | +14..+48 (+31) | -10..+14 (0) | **+39..+65 (+48)** | +6..+30 (+16) |
| s10's best, seed 11 | -8..+41 (+4) | +25..+62 (+47) | +15..+50 (+34) | -7..+18 (+4) | +44..+68 (+48) | +7..+35 (+19) |

the step and the promotors (phase in the leg's cycle, deg; Hz per cell):

| | lf | lm | lh | rf | rm | rh |
|---|---|---|---|---|---|---|
| listening, steps/s (swing fraction) | 11.9 (0.42) | 9.6 (0.35) | 11.8 (0.42) | 10.3 (0.36) | 13.5 (0.36) | 11.8 (0.39) |
| listening pro, seeds 11 / 12 | 143 / 4 | 2 / 346 | **19 / 27, 7.2-8.2 Hz** | 280 / 324 | 355 / 11 | **29 / 44, 9.1-9.5 Hz** |
| deaf pro (VS) | 282 (0.02) | 131 (0.03) | 130 (0.02) | 204 (0.06) | 237 (0.02) | 262 (0.02) |
| standing, steps/s (swing fraction) | 5.5 (0.20) | 7.9 (0.40) | 3.8 (0.16) | 6.5 (0.26) | 7.4 (0.34) | 4.1 (0.14) |
| standing pro, median (range over 12) | 344 | 24, 0.4-2.0 Hz | **223 (47-258)**, 0.5-4.1 Hz | 337 | 3, 0.2-0.9 Hz | **193 (129-232)**, 0.6-2.3 Hz |
| standing rem Hz per cell | 8.7 | **18.5** | 11.3 | 10.0 | **35.6** | 7.9 |

- **the position and movement senses carry the step when there is a step, and carry none in the standing body.** listening, the claws lock
  at VS 0.16-0.86 and the hooks at 0.26-0.66 with swing / stance ratios up to 14; standing, the claws sit at VS <= 0.22 and the hooks at
  <= 0.29, their swing / stance ratios at 0.5-2.1. the front legs' flexion claw is silent (0.0 Hz) and their extension claw tonic at 34-48 Hz: the front
  knees never cross 90 deg (the stance-path review: 10-18 deg within a stance against the replay's 37-43).
- **the hair plates are tonic and pinned.** the middle coxae sit at +46 / +48 deg, over the +-45 limit, and the hind at +16 / +31: the plates
  fire 11-28 Hz with VS 0.01-0.05, all on the retracted side, and under the body loop's encoding that includes SNpp45 onto the remotors.
  the middle remotors fire 18.5 / 35.6 Hz and the middle promotors 0.2-2.0. a retracted leg holding itself retracted.
- **load and touch are phased in both** (they are the contact itself) and they are not the gap. what they drive is: the load row reaches
  the promotors through SNppxx, and in the standing hind legs the promotors fire where the load does (load 206 / 210 deg, promotors
  193 / 223), in stance; in the listening cord the hind promotors fire at 19-44 deg, 126-164 deg after the load's mean phase. the stance
  review's "hind promotors 170-200 deg off" sits exactly on the load row.
- **what a single-class cross-correlation cannot say**: in the listening cord every pool-against-class r is <= 0.18 at any lag, and in
  the standing runs the largest ones (remotors against the retracted hair plates, +0.39 to +0.50) have the pool LEADING the sense by 30-40
  ms: the motor moves the coxa, the plate reports it. the arrays show which senses are phased and which are not; which class times the
  listening cord's promotor lock is a question only an ablation on the listening rig answers (S3 below).

so the case: the solver has tuned a posture in which the senses that would time a step (claw, hooks, hair plates) have nothing to report,
and two encodings (the plates, the load row) actively hold the wrong phase. the owner's reading fits the arrays: the sensory signals are
present and phase-correct in the listening cord and absent or wrong-signed in the standing one.

## 3. the plan

### (a) what to expose, and how

**a sense knob is not a gain set.** the size path skips sensory cells (`src/fly_afterlife/size.py`: `_neur` excludes the sensory
superclasses) and every sensory cell is driven Poisson at its row's rate, so a set of SN types in `GAIN_SETS` would change nothing. a
sense knob is the encoder's scale (or shape), passed to body_loop as a flag.

flags that exist (global, every leg alike): `--claw-hz`, `--hook-hz`, `--hook-vel`, `--hp-hz`, `--leg-load-hz`, `--load-deriv` (G: the load
rate is 15 x clip(F / F_stand + G x dF/dt x 50 ms / F_stand): F(t) + 50 ms x G x F'(t) is F(t + 50 G ms), so G = +1 leads the load by
~50 ms and G = -1 lags it; at a 4-7 Hz step that is 70-130 deg of phase), `--tactile-hz`, `--tactile-frac`, `--claw-labels`, `--loop`.

flags to add (defaults bit for bit; ~35 lines in `body_loop.py`):

| flag | what | why | size |
|---|---|---|---|
| `--hp-side both\|split` | split: the `hp` row becomes `hp45` (SNpp45, rate only on the protraction side of neutral) and `hp52` (SNpp52 + xx, only on the retraction side); `--hp-thr F`: 0 inside the inner F of the half-range (Pratt's shape) | Pratt 2026 (CxHP8's anterior limit excites the posterior movers); the pairing of SNpp52 to the posterior limit is inferred from its targets (E) | ~8 lines |
| `--untyped-enc load\|unload\|off` | the load row split into `cs` (the 13 named campaniforms, F as now) and `untyped`: unload = 15 x clip(-dF/dt x 50 ms / F_stand, 0, 2) | Harris 2022's unloading subgroup cannot be identified in the file; SNppxx's promotor drive is the swing's if it fires at unloading | ~8 lines |
| `--sense-gain ROW[:PAIR]:G,...` | multiply a row's per-leg rate (ROW in claw_e claw_f hook_f hook_e hp hp45 hp52 load cs untyped tact; PAIR f / m / h) | per pair: the front legs carry 48 / 31 proprioceptors against ~130 (the map's front deficit), the middle coxae sit at the limit | ~4 lines |
| `--sense-delay MS` | every row's rate read from MS ms ago (a ring buffer on the state) | life 5-15 ms (Karashchuk 2025); now 0 | ~6 lines |
| `--sense-tonic FILE` | every row held at its own mean rate from a json (`review_senses_phase.py --tonic RUN --out FILE`, written) | the tonic-senses control, the sense analogue of `--mn-poisson` | ~5 lines |

and `probe.py --flags "tag:--x v --y w;tag2:..."`: each tag is the base vector plus raw body flags (~3 lines; argparse takes the last
value, so they override nothing in BODY_STACK). the params.py shape for the search, a second kind of knob beside the gain sets:

```python
# the sense knobs (ledger 40): a body row's encoder, not a size-path gain; uniform on [lo, hi] in the unit cube; body_flags appends "flag value"
SENSE_KNOBS = [   # name,      flag,            file value, lo,   hi,    bound's source
    ("s_hp",     "--hp-hz",        30.0,  0.0,  60.0, "Pratt 2026: 20-60 Hz near the limits"),
    ("s_load",   "--leg-load-hz",  15.0,  0.0,  30.0, "none (row 10): x2 at most"),
    ("s_lderiv", "--load-deriv",    0.0, -1.0,   1.0, "+-50 ms lead / lag; CS report dF/dt (Zill 2024)"),
    ("s_hook",   "--hook-hz",     100.0,  0.0, 100.0, "Dallmann 2025: suppressed in walking, so down only"),
    ("s_tact",   "--tactile-hz",   20.0,  0.0,  40.0, "none (row 14)"),
    ("s_delay",  "--sense-delay",   0.0,  0.0,  15.0, "Karashchuk 2025: 5-15 ms (new flag)"),
]
NAMES = [s[0] for s in GAIN_SETS] + ["pic_g", "dng100_hz"] + [k[0] for k in SENSE_KNOBS]   # 25; u_file puts each at its file value
```

the encodings' shapes (`--hp-side`, `--untyped-enc`) are switches chosen by a probe, not searched. a knob's sign is never searched.

### (b) the probe to run first (existing flags; on s11's best, v5, seeds 11 / 12)

| candidate | flag | the question | the read that answers it |
|---|---|---|---|
| base | | | s11 best: v5 0.530, fwd 0.94 / 1.00 mm/s |
| hp 0 | `--hp-hz 0` | is the middle legs' retraction held by the plates? | middle coxa median off +46 / +48; middle promotors above 2 Hz (from 0.2-2.0); rem down from 18.5 / 35.6 |
| hp 60 | `--hp-hz 60` | the other side of it | the reverse, or a fall |
| load 0 | `--leg-load-hz 0` | are the hind promotors in stance because of SNppxx? | hind pro phase out of 193-223 deg |
| load 30 | `--leg-load-hz 30` | | hind pro deeper into stance |
| lead | `--load-deriv 1` | a load that leads by ~50 ms: does the promotor burst move with it? | hind pro phase moves earlier by ~70-130 deg |
| lag | `--load-deriv -1` | the unloading side | hind pro phase toward lift-off (0-60 deg) |
| hooks off | `--hook-hz 0` | the sourced gate (Dallmann 2025); IN21A022 loses its main input | step rate, lift pct |
| touch off | `--tactile-hz 0` | touch feeds the release cells (IN14A008, 13B) | lift pct, v5 |
| claw half | `--claw-hz 50` | the claw sets IN13A002's hold | knee range, v5 |

20 runs, two waves at 16 concurrent (probe_timing's 10 x 2 took 211 s). read with `review_senses_probe.py probe_senses --legs`.

**pass**, in the objective's own terms plus the phase read: v5 not below base by more than the seed noise (0.03) and no fall on either
seed, AND one of: forward >= 1.24 mm/s (base + 0.3, the sequence review's rule); the hind promotor phase <= 90 deg on both hind legs and both
seeds (base 178-210 on s11's best, and 331 on rh seed 12; the listening cord 19-44); the mean lift percentile <= 0.40 (base 0.45-0.49; replay 0.09-0.27) with the
land percentile >= 0.64 (base 0.64-0.71; replay 0.61-0.94); the mean sweep >= 1.0 mm/s (base 0.55 / 0.61; replay 4.30). a knob that passes
enters the search; one that moves nothing is frozen at the file's value.

### (c) the objective

the stance-path review's term, taken with two changes. its argument holds: speed is the achievement, but at 0.9 mm/s it has no gradient
toward the phase, and the per-leg backward sweep while loaded is speed decomposed by leg (equal to it when the feet grip), blind to how a
step looks, and it charges a leg that pushes forward. the changes: normalise per leg pair by the replay's own sweep (a flat 4.3 mm/s
scores the replay's own hind legs at 0.60-0.67), and cap by twice the speed term, so a foot sliding back under a still body earns at most
twice what the body achieves.

    s    = clip(forward speed / 8 mm/s, 0, 1)                                     (v5's progress)
    w    = mean over the six legs of clip(sweep_leg / ref_pair, -1, 1)
           sweep_leg = the net backward thorax-frame travel of the foot while loaded, per second (review_paths_feet.py's sweep_rate)
           ref_pair  = the replay's pair mean: front 6.04, middle 4.14, hind 2.74 mm/s
    prog = 0.5 s + 0.5 min(w, 2 s)                                                (v6; replaces v5's s, weight 0.30 x M unchanged)

the replay: s 1.0, w 0.94, prog 0.97 (v5 1.0), so its total drops from 0.972 by about 0.009. s11's best: s 0.118 / 0.125, w 0.140 / 0.150,
prog 0.129 / 0.138 against 0.118 / 0.125: +0.003 to +0.004 on the total today, and 1 mm/s more sweep on one middle leg is worth +0.006.
the objective needs the feet's forward kinematics per run (review_paths_feet.py does it in seconds). **add it when a probe shows the sweep
moving without the speed** (then CMA needs it to see the phase); if sweep and speed move together, v5 already sees it. the lift and land
percentiles and the useful share stay reads: they score the cycle's shape, which the owner would rather not.

### (d) the risks

- **every encoding is a construction** (rows 10-14): the claw's 60 deg span, the hooks' 300 deg/s, the plates' 30 Hz ramp, the load's
  15 Hz, touch's 20 Hz. only the claw's 90 deg null and the hooks' direction have sources. the file has no sensory rate at all.
- **a sense knob can be a puppet string in a way a gain cannot.** a gain scales what the wiring does with a cell's own inputs. an encoder
  chooses what signal enters: with a free threshold, lead and latency per leg, the solver could build "fire the promotors when the coxa
  passes x" out of a sensory row with a strong synapse, which is a controller written in the body's variables. the guards: one scale per
  class (per pair at most, never per leg or cell); the shape fixed by a source or by a switch chosen in a probe, never searched; the sign
  never searched (the wiring's); bounds from measured ranges where they exist (plates 20-60 Hz, hooks down only, latency 5-15 ms); and the
  listening rig as the check, as for rows 28 and 31: an adopted sense vector must keep the listening cord's locks (IN13A002 in stance,
  IN03A004 in swing, the hind promotors at 19-44 deg).
- the two encoding fixes rest on inferences: SNpp45's anterior side is Pratt's CxHP8 (sourced for one plate, assumed for the type);
  SNpp52's posterior side is from its targets (E); SNppxx is a bin of mixed cells and "unloading" is a guess at which of them fire when.
- the listening numbers are at the file's weights (the kd arms predate the solver); at s11's gains the lock may differ (S3 checks).
- hooks off is sourced for walking and removes IN21A022's main input (824 synapses, 19 % of its excitation), one of the swing-locked excitors.

the ledger row, proposed:

| 40 | 09-25 | **the solver's sense knobs** (`SENSE_KNOBS`: the hair plates', load's, hooks' and touch's rates, the load's dF/dt lead, a sensory latency; and two encoding switches, `--hp-side split`, `--untyped-enc unload`) | the standing vectors' claw, hook and plate rows carry no step phase (VS <= 0.05-0.29 against the listening cord's 0.16-0.86); the plates on both sides drive SNpp45 -> remotors at a retracted coxa (3,333 synapses), and the load row drives SNppxx -> promotors in stance (+3,650) | `review_senses_*.py`; one scale per class, per pair at most; bounds from Pratt 2026, Dallmann 2025, Karashchuk 2025 where they exist | every rate is a construction (rows 10-14); an encoder can write a controller in the body's variables, so the shape is chosen in a probe and never searched, and every adopted vector is checked on the listening rig | drop the knobs; the file's rows |

### (e) what would falsify it

the hypothesis: the senses, not an interneuron gain, set the phase of each leg's step. in two probes:

1. **the listening rig at s11's gains (S3).** if the imposed real step does not lock the hind promotors (vector strength at or under the
   rolled null, as in the deaf twin's 0.02) at the gains that stand him, those gains have closed the sensory route to the promotors, and
   no encoding will time them without undoing the posture. if the lock is there, the ablations say which class carries it.
2. **the phase-correct encodings on the standing body (S2).** if the hair plates split by side and the untyped cells on unloading (alone,
   together, and with a 10 ms latency) leave the hind promotors in stance (phase 150-260 deg) and the mean lift percentile at or above
   0.40 on both seeds, the senses as this body can deliver them do not set the phase, and the question goes back to the cord (the premotor
   timing the stance review mapped). the tonic-senses arm beside it says what the present senses time: if holding every row at its mean
   changes none of the phase reads, today's senses time nothing, which is what the vector strengths predict.

## 4. the sequence for tomorrow

a body run is ~100-200 s at sixteen single-thread processes; a 20 s kin-drive run ~200 s (kd_a_walk: 30 s in 303 s).

**S1: the sense scales, one at a time (no body_loop change; the 3-line `probe.py --flags`; 20 runs, ~4-7 min).**

    uv run python experiments/solver/probe.py --from s11 --objective v5 --name probe_senses --flags \
      "hp_0:--hp-hz 0;hp_60:--hp-hz 60;load_0:--leg-load-hz 0;load_30:--leg-load-hz 30;lead:--load-deriv 1;lag:--load-deriv -1;hook_0:--hook-hz 0;tact_0:--tactile-hz 0;claw_50:--claw-hz 50"
    uv run python experiments/solver/review_senses_probe.py probe_senses --legs

question: does any sense scale move the step's phase? the number: the hind promotor phase (base 178-210 on s11's best, rh seed 12 at 331) and the mean lift
percentile (base 0.45-0.49), at v5 within 0.03 of 0.530 and no fall. the pass rule of (b).

**S3: the listening rig at s11's gains (no body_loop change; 7 runs, one wave, ~4 min).** s11's CSV and flags plus `--kin-drive spotlight`,
seed 11, 20 s: the full senses, the deaf twin (`--loop off`), and one class off at a time (`--hp-hz 0`, `--leg-load-hz 0`, `--tactile-hz 0`,
`--claw-hz 0`, `--hook-hz 0`). the command lines are `params.body_flags(p, "experiments/solver/runs/s11/SOLVER_s11_best.csv", 11, 20, out) +
["--kin-drive", "spotlight"] + extra`, out = `world/body/loop/kd11_*`. read:

    uv run python experiments/solver/review_senses_phase.py --runs "kd11=world/body/loop/kd11:kd,kd11_deaf=world/body/loop/kd11_deaf:deaf,..."

question: at the gains that stand him, does the real step still lock the hind promotors, and which class's removal breaks it? the number:
the hind promotors' phase in the imposed cycle and its vector strength against the deaf twin (file weights: 19-44 deg, VS 0.11-0.22
against 0.02). falsifier 1 of (e).

**S2: the encodings (the five flags; ~35 lines; oracle bit for bit with them off; 16-20 runs).** on s11's best: `--hp-side split`;
split with `--hp-thr 0.7`; `--untyped-enc unload`; `--untyped-enc off`; split + unload; split + unload + `--sense-delay 10`;
`--sense-tonic` (from `review_senses_phase.py --tonic world/body/loop/solver_best_s11_g008_c07 --out ...`). question: does a phase-correct
encoding move the promotor burst out of stance and the lift to the back of the range? the number: hind promotor phase <= 90 deg and mean
lift percentile <= 0.40 on both seeds, at v5 >= 0.50; the middle coxa median under +40 deg. falsifier 2 of (e), with the tonic arm as its
control.

**S4: the objective, if S1 / S2 moved the sweep (mean over legs, base 0.55 / 0.61 mm/s) by more than 0.3 mm/s without the speed moving by
0.3:** v6 as in (c), the replay and s11's best rescored offline first (expect 0.963 and +0.003).

**S5: the search (only if S1 or S2 passed a knob).** CMA from s11's best with the passing sense knobs and the encodings S2 chose, beside
lift, pushMN and coordI (the three motor gains that moved speed in P3-P5); every other gain frozen at s11's values; sigma0 0.06, popsize
16, stall 12:0.03, three hours, v5 (or v6 per S4); the top three re-run on seeds 13-15 before any is called best, and the best checked on
the listening rig (the locks of (d)). the question: can the senses turn his steps into distance? the number: forward >= 2 mm/s at lean
< 10 and wobble < 8, the mean lift percentile <= 0.35, the mean sweep >= 1.5 mm/s. if S5 stalls under 1.5 mm/s with the phase reads
moved, the phase is fixed and the amplitude (the stance-path review's second factor, 3.4x) is next; if it stalls with the phase unmoved,
falsifier 2 has answered.
