# review: the leg senses on the physics (what the body hands the cord, and how faithfully)

09-25, evening. read-only on the code of record: nothing committed, no existing code edited. two 5 s body runs (listening rig, pads
on / off, output in the session scratchpad, not in `world/`), one ~60 s cord-only run, everything else from saved arrays and from the
compiled model's kinematics. line numbers are `experiments/body_loop.py` at HEAD (2ffe3f7); the working tree carries an uncommitted
`--terrain` patch that shifts every line after 49 by +1 and after 286 by +9.

    uv run python experiments/solver/review_sensephys_signals.py     # sections 1-3: every contact / knee / hook / coxa read, rebuilt with body_loop's formulas, on s11's best, kd_ex_walk, kin_replay; alternatives (smoothing, debounce, hysteresis)
    uv run python experiments/solver/review_sensephys_coxa.py        # section 3: what the coxa PITCH means on this body (forward kinematics on the saved poses)
    uv run python experiments/solver/review_sensephys_limits.py      # section 3: the coxa limit's softness from the mass matrix
    NUMBA_NUM_THREADS=1 uv run python experiments/solver/review_sensephys_latency.py   # section 4: synaptic delivery and a sense-to-pool rate step, the cord alone at s11's settings
    # the pad control (section 3), 71 s each:
    uv run python experiments/body_loop.py --kin-drive spotlight --senses v2 --claw-labels 50flex --load-from tarsi --start-pose feet --stiffness sourced --adhesion {contact|off} --seconds 5 --seed 11 --no-video --out <scratch>/kd_adh_{contact|off}

runs read: s11's best (`world/body/loop/solver_best_s11_g008_c07`, standing, 18 s after warm-up), the listening rig (`kd_ex_walk`, the real
fly's angles imposed, 28 s), the replay with no cord (`kin_replay`, 10 s). "verified from arrays" below means the number was measured on
saved or freshly run arrays; "code only" means read from the code with no signal check.

## the findings, ranked by how much they matter

| # | finding | numbers | how known |
|---|---|---|---|
| 1 | **the contact read flickers, so every contact-timed sense (touch onset, unloading, dF/dt) fires on flicker, not on steps.** the pads are not the cause | 94-177 contact flips/s per leg standing, 97-162 in the real step (98-163 before); 47-89 "touchdowns"/s against 4.4-7.2 steps/s; touch spends 53-65 % of the run in its 30 ms x5 "onset" burst (mean 55-66 Hz for a 20 Hz plateau); pads off: 102-193 flips/s, pads on 92-154, same imposed step | arrays + the 5 s pad pair |
| 2 | **the unloading row (`--untyped-enc unload`) cannot see the lift-off**: it fires all stance | 12.4-13.2 Hz in the 50 ms before lift-off vs 9.4-10.6 in the rest of stance (contrast 1.23-1.37), only 32-53 % of its spikes near a lift-off, saturated (30 Hz) on 21-26 % of all ms; a 19.5 ms smoothing raises the contrast to 1.32-1.68 only | arrays |
| 3 | **the hair plates read a coordinate, not the coxa, on the middle legs**: the middle coxa's pitch and yaw hinges are 11 deg apart at the neutral pose (4-6 deg in s11's posture), near a gimbal lock | in the real step rm's pitch spans -32..+39 deg from neutral while the coxa itself turns 6-24 deg; left / right medians -30 / +24 for a symmetric walk; hind: + pitch moves the foot back at only 68-78 % of s11's poses | kinematics on saved poses |
| 4 | **the middle coxa at +46 is the cord's (its remotors, fed by the both-sides plates) pinned on a soft limit**, not the start pose | settled start -1.4 deg; +28 / +51 by the end of the warm-up with the cord driving; the listening rig on the same body and start never passes 45 (0 %); s11 past the limit 55 / 88 % of the time, p95 +59 / +65; the limit yields 6-11 deg per 60 nN.m (the torque clip) | arrays + mass matrix |
| 5 | **`--untyped-enc off` is not off**: the untyped cells stay on the standing floor at 15 Hz, tonic | `floor_leg_proprio` keeps campaniform + untyped (body_loop.py:184-187) and no later row overrides them (receptors.py:249-254); S2's `untyped_off` log shows the floor on 111 cells | code + S2's log |
| 6 | **the hooks are saturated direction bits in a real step, and ungated** | 300 deg/s full scale against real-step knee speeds of 411-1101 deg/s median, 1570-2678 p95: saturated on 60-87 % of ms; life: graded over 180-1440 deg/s and presynaptically suppressed in walking (Dallmann 2025) | arrays |
| 7 | **the load row is the raw per-ms force, tonic**; the 0.8 / 0.2 smoothing (tau 4.5 ms) feeds only dF | 21-33 % of the load row's variance above 25 Hz standing, 39-54 % in the replay; median per-ms change 11-25 % of the stance load standing, 24-46 % in the replay | code + arrays |
| 8 | the loop already has a 12-16 ms sensory-to-motor latency; the engine's synapse is 3 steps, not 1.8 ms | a spike drawn at step 3 moves its target at step 6; a 0 -> 30 Hz step on lm's SNpp45 (12 cells) raises the lm remotors 7.1 -> 20.5 Hz/cell with half-rise at 12 ms; + the twitch (half-rise 2.5 ms, peak 11.3) | cord-only run |
| 9 | signs, units and the claw's null are right | knee_neutral recovered from the arrays at 78.00 / 103.00 / 101.00 deg; femur-tibia 90 deg = model 90.0-90.4; + pitch moves the foot back at 91-100 % of front and middle poses; units uN, rad -> deg, deg/s consistent | arrays + kinematics |

the ranking is for accuracy. the S2 tonic control (SEAM 09-25 17:30) says s11's standing step does not use its senses at these gains,
so none of these fixes is expected to move s11's score; the listening rig (S3) says the senses can time the promotors when the leg
moves, and 1-4 are what would stand between a moving leg and a correct phase signal.

## 1. signal correctness, row by row

the timing, for every row. flygym's timestep is 1e-4 s (`flygym/.../mujoco_globals.yaml`), so 10 physics substeps per ms
(body_loop.py:375, 586). at ms t the loop reads the joints (`sim.get_joint_angles`, qpos, radians, :486) and the contacts (:487, :493)
after ms t-1's ten substeps, computes the rates (:498-516), draws the sensory spikes in the cord's step t (:531), and applies torque[t]
for the next ten substeps (:578, :586). so the senses are not a ms stale; the contact forces are one substep (0.1 ms) older than the
angles (MuJoCo's Euler step computes forces before integrating; code only), and each ms sees one instantaneous sample of ten, with no
averaging (code only).

| row | physical read | rate, units, sign | correct? | verified |
|---|---|---|---|---|
| claw_e / claw_f (SNpp50 / SNpp51) | femur-tibia hinge qpos (`<leg>_trochanterfemur->tibia:pitch`), deg; k = flexion from neutral + (knee_neutral - 90) (:299, :500) | 100 x clip(k / 60), + = flexion past 90; `50flex` gives SNpp50 the flexion side (:502) | yes. knee_neutral from the arrays 78.00 / 103.00 / 101.00 deg (tibia pitch - saved knee); femur-tibia from the model's geometry: model 0 / 45 / 90 / 120 deg -> 179.6-180.0 / 135.0-135.4 / 90.0-90.4 / 60.0-60.4 | arrays + kinematics. standing, the front knees never pass 90 (0 % of the time; median 113 / 109 deg), so front flexion claws are silent and the extension ones tonic at ~38 Hz; the replay's front knees pass 90 on 39-42 % |
| hook_f / hook_e (SNpp39 / SNpp41) | the same angle differenced per ms, deg/s (:486) | 100 x clip(+-w / 300) (:503) | the read is right (a 1 ms mean velocity); the scale saturates (finding 6). in the real step the sign of w flips 17-36 times/s at \|w\| > 30 deg/s (3-6 standing): the position-control tracking jitter | arrays |
| hp (both) / hp45 / hp52 | thorax-coxa pitch qpos, rad, against flygym's NEUTRAL (lf 28, lm -106, lh -154 deg) and limit_joints' +-45 (:264-270, :300-301) | 30 x \|pitch - neutral\| / 45 deg (:509); split: hp45 while pitch < neutral (:511) | the arithmetic is right and unit-consistent (all rad). the side is right where pitch means fore-aft: + pitch moves the foot back at 97-99 % (front) and 91-94 % (middle) of s11's poses, 98-100 % in the real step; at s11's hind poses only 68-78 %. on the middle legs pitch is not the coxa's position (finding 3) | kinematics |
| load (campaniform + untyped, or campaniform alone) | `--load-from tarsi`: vertical ground reaction summed over tarsus1-5 (`seg_forces`, :409-428, z of `mj_contactForce` rotated to world), minus the pad's gain while the pad is on, floored at 0 (:495), uN | 15 x clip(F / F_stand, 0, 2), F_stand = 10.05 / 6 = 1.675 uN (:370, :504) | yes: the load row is exactly the saved `tarsal_force` (:496-497). the pad subtraction is right on average: the six tarsi carry 10.01 uN with the pads, 10.06 without, of 10.05 (the 5 s pair). but it subtracts 1 uN whenever the pad is on, while the pad acts only through tarsus5's contacts (flygym base_fly.py:511-547): when only tarsus1-4 touch it under-reads by up to 1 uN (code only) | arrays + pad pair |
| untyped (unload) | dF = (Fsm - Fsm_prev) x 1000, uN/s, Fsm = 0.8 Fsm + 0.2 F (:498) | 15 x clip(-dF x 0.05 / F_stand, 0, 2) (:513) | as coded, yes; as a sense, no (finding 2). the low-pass has tau = -1 / ln 0.8 = 4.48 ms (63 % at 4.5 ms, 90 % at 10.3 ms, 4 ms group delay), and saturation needs only -67 uN/s: one 1 ms dropout of a 1.7 uN foot gives -340 | arrays |
| tact | F > 0.05 uN (3 % of F_stand) on the same F (:514) | 20 Hz, x5 for 30 ms after each rising edge (:516) | as coded, yes; the burst restarts on every flicker (finding 1) | arrays |

is the 5 ms smoothing intended? it is the only filter in the loop and it only reaches dF (and `--load-deriv`, 0 in every run of record);
nothing in the ledger or the help text gives it a source. it is too short to separate unloading from flicker and too long to be
transparent. treat it as unsourced (see R4).

## 2. biological fidelity

| row | life (the repo's sources) | the encoding has | lacks or gets backwards |
|---|---|---|---|
| claw | tonic position cells, non-adapting over seconds; flexion-tuned (<90) and extension-tuned (>90), each cell narrowly tuned (range fractionation); ~5-80 Hz (E); some active at any angle; ~20 % hysteresis between the extension and flexion pathways (Mamiya 2018; Agrawal 2020; `mechanosensation.md`:41, :208) | the 90 deg null, tonic, the two sides | every cell in a row at one rate (no fractionation); no rest rate near 90; no hysteresis; 100 Hz ceiling (77 Hz delivered, section 4) above the ~80 (E). small for step timing |
| hook | phasic, strictly directional, graded over 180-1440 deg/s, 0 during holds; axons presynaptically inhibited in walking and grooming, 57 % of their input from 9A (Mamiya 2018; Dallmann 2025; `mechanosensation.md`:42, :227-237) | direction, 0 at rest | full scale at 300 deg/s saturates a real step 60-87 % of the time; no walking gate (the `Gate` transducer exists, receptors.py:218, unused). backwards in walking: life turns them down exactly when the model runs them flat out |
| hair plates | tonic, 0 inside the working range, 20-60 Hz in the outer 10-15 % of the excursion, one plate per limit (CxHP8: the anterior limit, exciting the posterior movers) (Pratt 2026; `mechanosensation.md`:67-71) | tonic; with `--hp-side split`, one type per side; `--hp-thr` gives the dead band | the default fires from the neutral on both sides (backwards at a retracted coxa: SNpp45 drives its own remotors, the proposal's positive feedback); the "limit" is limit_joints' +-45 deg (E), 2.2 / 3.4 / 4.8x the fly's walking coxa excursion (40.9 / 26.5 / 18.6 deg front / middle / hind, `leg_biomech.md`:347); the null is flygym's neutral, not the working centre (the real step's medians: lf -7, lm -30, rm +24, rh -14 deg); on the middle legs the input is a coordinate (finding 3) |
| campaniforms (load) | rate-sensitive: discharge largely on rising force, adapting hard in the hold, ~0 unloaded, none in swing, hysteresis; a separate subgroup fires on force decrease (Zill 2024; Harris 2022; Szczecinski 2021; `mechanosensation.md`:54-61) | 0 in the air, rising with force | no dF/dt term by default (`--load-deriv` 0), no adaptation: a tonic force code for the whole stance, which the proposal showed drives SNppxx -> promotors in stance; 2-3 named campaniforms per leg carry it once the untyped leave |
| untyped (unload) | Harris 2022's unloading subgroup cannot be identified in the file; SNppxx holds most leg campaniforms and extra hair plates (`leg_senses_map.md`:46) | the sign of the idea | all 98 cells as unloaders is a guess; the signal is flicker (finding 2) |
| touch | slowly adapting bristles, onset burst ~100-300 Hz decaying with tau ~20-50 ms to a plateau, 3 ms monosynaptic (Corfas & Dudai 1990; Tuthill & Wilson 2016; `mechanosensation.md`:28-35) | onset burst and plateau | the burst is re-triggered 47-89 times/s: the row is a 55-66 Hz tonic contact code, not an onset code |
| latency | 5-15 ms sensory, 20-40 ms motor (Karashchuk 2025; `mechanosensation.md`:133-134) | 3 ms synaptic delivery per hop, ~12 ms sense to pool half-rise, twitch peak 11.3 ms | transduction and conduction (0 in the model): `--sense-delay` 2-12 ms would cover them |

the gaps ranked by what they could do to step timing (the feet lift and land mid-stroke; the hind promotors fire in stance, at 193-223
deg where the load row peaks at 206-210, `PROPOSAL_SENSORY_PLAN.md` section 2):

1. **the campaniforms' dynamics** (no dF/dt, no swing silence, no clean unloading event). the stance-long load code is what sits under
   the hind promotors' stance phase; the unloading event that should license a swing is not in the signal the physics gives (finding 2).
2. **the hair plates' sidedness, null and coordinate.** S1: the plates off moved lm's promotors 222 -> 13 deg and lh's 200 -> 88; S2:
   split moved lm 222 -> 7 and rm 353 -> 19. the remaining error is the input itself on the middle legs.
3. **touch as a tonic contact code.** the touch onset is the natural landing marker; it fires ~10x per step.
4. **the hooks' scale and gate.** a saturated, ungated direction bit phase-locks to the knee's velocity sign, and the real step's
   jitter flips it 17-36 times/s.
5. **latency.** the loop's 12-16 ms plus the 11 ms twitch sits at the fast end of life's 25-55 ms; 36-65 deg of a 140-230 ms step.
6. **the claw's details** (fractionation, hysteresis, rest). least.

## 3. the physics side

### the contact read

| per leg (lf lm lh rf rm rh) | s11 best (standing) | kd_ex_walk (real step, cord listening) | kin_replay (real step, no cord) |
|---|---|---|---|
| steps/s | 5.5 5.3 6.0 7.2 5.6 4.4 | 11.9 9.6 11.8 10.3 13.5 11.8 | 11.1 11.6 6.5 10.9 11.2 4.4 |
| contact flips/s at 0.05 uN | 121 177 94 110 124 101 | 99 105 161 108 97 162 | 98 103 157 103 98 162 |
| rising edges/s (touch restarts) | 60 89 47 55 62 50 | 49 53 80 54 48 81 | 49 52 78 52 49 81 |
| stance ms at F <= 0.05, % | 13.0 16.2 11.3 13.5 12.7 9.2 | 35.5 48.9 15.9 27.2 45.7 12.7 | 20.4 22.5 17.1 16.3 23.0 16.4 |
| median per-ms \|dF\| / stance F, % | 24 25 11 25 23 12 | 34 14 23 36 16 23 | 45 35 25 46 33 24 |
| unload row near lift-off / rest of stance | 1.23 1.23 1.32 1.28 1.26 1.37 | 3.87 3.99 1.11 2.50 3.85 1.30 | 1.18 1.45 1.32 1.58 1.60 1.28 |
| lift-off dF dip / mid-stance sd(dF) | 2.0 2.2 1.7 1.8 2.1 2.2 | 1.8 3.5 1.6 1.6 2.1 2.1 | 1.5 1.8 1.8 2.0 2.0 1.4 |

(kd's stance is the imposed foot motion, so its "stance" includes feet the body cannot keep down: 13-49 % of it at zero force; the
replay and s11 use the objective's fine rule. the unload contrast in kd is inflated by that definition.)

- **the pads do not make the flicker.** the same imposed step for 5 s: pads on 92 / 104 / 150 / 103 / 103 / 154 flips/s, pads off
  102 / 116 / 177 / 111 / 113 / 193; one-ms isolated contact states 32-64/s on, 39-92/s off. the flicker is MuJoCo's contact on these
  feet (soft contact, 0.1 ms steps, one sample per ms).
- **a debounce on the off side is not enough; a force hysteresis is.** touchdowns/s with a 10 ms off-debounce: 29-42 standing, 30-46
  in the replay. with "on above 0.5 uN, off after 10 ms at or below 0.05 uN": 4.7 / 5.8 / 6.8 / 7.4 / 6.2 / 4.7 standing (steps 4.4-7.2)
  and 5.9-12.7 in the replay (steps 4.4-11.6): one touchdown per step.
- **smoothing does not rescue the unloading row**: contrast 1.23-1.37 at tau 4.5 ms, 1.27-1.52 at 9.5, 1.32-1.68 at 19.5 (standing).
  the load itself wanders 11-25 % per ms in stance, so a rate on -dF/dt fires wherever the foot rocks.

### the coxa

| | lf | lm | lh | rf | rm | rh |
|---|---|---|---|---|---|---|
| neutral pitch / roll / yaw, deg | 28 / 26 / -18 | -106 / 101 / 113 | -154 / 45 / 176 | as lf | as lm | as lh |
| pitch and yaw hinge axes apart at neutral, deg | 64 | **11** | 45 | 64 | **11** | 45 |
| s11: pitch - neutral, median [p5, p95] | -0.5 [-11, 13] | 45.6 [21, 59] | 30.7 [14, 48] | 0.2 [-10, 14] | 47.8 [39, 65] | 15.6 [6, 29] |
| s11: the coxa's rotation from its neutral orientation | 4.9 | 46.2 | 32.8 | 5.2 | 48.3 | 17.8 |
| s11: past +-45, % of time (max past, deg) | 0.1 (0.5) | 54.8 (43.3) | 11.6 (16.0) | 0 | 88.3 (46.6) | 0 |
| real step: pitch - neutral, median [p5, p95] | -6.6 [-16, 13] | -29.6 [-40, -3] | 6.9 [-4, 16] | 0.8 [-10, 18] | 24.0 [-32, 39] | -14.0 [-26, -5] |
| real step: the coxa's rotation from neutral | 22.8 [12, 39] | 29.1 [21, 38] | 20.3 [13, 28] | 11.3 [6, 20] | 13.1 [6, 24] | 14.7 [9, 23] |
| + pitch moves the foot back, % of poses (s11 / real step) | 97 / 100 | 91 / 99 | 68 / 99 | 99 / 100 | 94 / 98 | 78 / 100 |

- **the pitch coordinate.** PITCH_ROLL_YAW with the middle coxa's roll at 101 deg puts the yaw hinge within 11 deg of the pitch hinge
  (4-6 deg in s11's posture). the recording's refit (`kin_clip.py`:47-80) then finds left and right solutions 54 deg apart in pitch for a
  symmetric walk, and rm's pitch sweeps 70 deg while the coxa turns 6-24. where the coxa really turns (s11: 46-48 deg), pitch agrees
  with the rotation; where it does not, pitch wanders. the right-leg roll / yaw flip in `kin_clip.py`:47-50 is flygym's own
  global-to-anatomical rule and leaves pitch alone, so it is not the cause.
- **the limits.** +-45 deg about flygym's neutral on every coxa axis (body_loop.py:264-271, labelled (E), "the brief's C gives measured
  ranges per joint from Karashchuk 2021"); the compiled model has them (lm pitch [-151, -61] deg, `jnt_limited` true). the limit is soft
  in MuJoCo's sense: static violation = (1 - d) / d x A x tau / k, with A the inverse inertia the limit sees (4.3e5-8.1e5 at these poses,
  set by the joints' armature 1e-6) and k = 1 / (0.999^2 x 0.002^2): **6.0-11.1 deg past the limit per 60 nN.m**, the torque clip.
  s11's p95 (14-20 deg past) is the clip plus contact; the 43-47 deg maxima are transients right after the warm-up.
- **whose +46?** the settle leaves the middle coxae at -1.4 deg (`--start-pose feet`); by the end of the warm-up, with the cord
  driving, they are at +28 (lm) and +51 (rm); the listening rig on the same body, start and limits holds them at -40..+39 and never past
  45. so the posture is the cord's (the middle remotors at 18.5 / 35.6 Hz standing, fed by SNpp45 at a retracted coxa under the default
  encoding), stopped by a limit that is (E) and soft; the start pose and `--hind-map v2` (hind legs only) are not it. whether a fly's
  middle coxa can reach 45 deg past this neutral at all is not in the repo (the walking excursion is 26.5 deg in total).

## 4. the loop's structure

| stage | what the code does | number | source |
|---|---|---|---|
| encode | a rate per row per ms, every cell in the row at that rate; no adaptation, no per-cell state (`Rate`, body_loop.py:166-168) | 0 ms | code |
| spike | Poisson per cell per ms: spike if uniform < hz x 1 ms, gated by the cell's refractory (fastlif.py:335-349) | first spike of a row after a step: mean 1 / (n R) = 1.3-3.3 ms for the rows below; 33 ms for 2 campaniforms at 15 Hz | code |
| refractory | 2.2 ms at 1 ms steps: not free for 3 steps (fastlif.py:81-88, flysim `refractory` 2.2) | 3 ms dead time: 100 Hz delivered as 76.9, 30 as 27.5, 15 as 14.4 | code, arithmetic |
| row noise | Poisson count over 10 ms, CV = 1 / sqrt(n R 10 ms) | tact lm 93 cells x 20 Hz: 0.23; load lm 24 x 15: 0.53; hp45 lm 12 x 30: 0.53; claw_e lm 14 x 50: 0.38; hook_e lf 1 x 100: 1.0; campaniform 2 x 15: 1.8 | arithmetic, cell counts from `leg_senses.npz` |
| synapse | a spike drawn at step t reaches its targets at step t + 3 (the 2-slot delay line pops before it appends, fastlif.py:446, :464; flysim `syn_delay_ms` 1.8 -> 2 slots) | measured: spike at step 3, target moves at step 6, PSP peak at step 11 (3.85 mV, 147 synapse units) | cord-only run |
| to the pool | lm SNpp45 (12 cells) 0 -> 30 Hz for 60 ms, 120 trials, s11's cord settings | lm remotors 7.1 -> 20.5 Hz/cell; half-rise 12 ms, first two 2 ms bins over 3 SE at 16 ms. hook_41 rm -> rm depressors (4.3 -> 5.7) and untyped lh -> lh promotors (1.1 -> 1.5) too small to time at 120 trials | cord-only run |
| motor | each spike adds f_w x K / sat to its DOF from the next ms (K[0] = 0), K = e^-t/20 - e^-t/7, peak-normalised, 120 ms (:345, :577); torque clipped at +-60 nN.m (:578) | 23 % of the peak 1 ms after the spike, half-rise 2.5 ms, peak 11.3 ms, half-decay 32.8 ms | code, arithmetic |

so a strong sense door reaches a motor pool's half-rise in ~12 ms and its torque peak ~11 ms later: ~25 ms sense to torque peak,
against life's 25-55 ms (5-15 sensory + 20-40 motor), and 11-18 % of a 140-230 ms step (36-65 deg). the proposal's "no encoding latency"
is right about transduction and conduction (0) and misses the 3 ms delivery; the loop is not instantaneous.

## 5. recommendations

### the hookups, for accuracy (ranked)

| # | change | size | source | how to verify |
|---|---|---|---|---|
| R1 | `--untyped-enc off` must silence the untyped cells: drop them from the floor's cells when the encoding is not `load` (body_loop.py:184-187), or add a Hold(0) row for them after the floor | 1-2 lines | the flag's own help ("off = not driven") | the REG table prints `floor_leg_proprio` on the 13 named campaniforms only under `off` (111 cells now: 13 campaniform + 98 untyped); defaults bit for bit (the `load` path untouched). relabel S2's `untyped_off` arm as "untyped tonic 15 Hz" in the record |
| R2 | a contact state with force hysteresis for touch and for the unloading row: on above ~0.3 F_stand (0.5 uN), off after 10 ms at or below 0.05 uN; touch's burst on that state's rising edge; the unloading row gated to the last part of a contact (e.g. the fall of a 10-20 ms smoothed F from its stance peak while the state is on) | ~8 lines, behind a flag | Corfas & Dudai 1990 (one onset per contact); Zill 2024 / Harris 2022 (unloading as an event) | `review_sensephys_signals.py` alternatives: touchdowns/s = steps/s (4.7-7.4 standing, 5.9-12.7 replay, measured); the unloading row's share of spikes in the 50 ms before lift-off from 32-53 % to > 80 % on kin_replay |
| R3 | the hair plates on the coxa's orientation, not the pitch qpos: the rotation of the coxa body (d.xmat, thorax frame) from its neutral about the thorax's lateral axis (or the fore-aft swing of the coxa's long axis), per ms | ~8 lines | Pratt 2026 (a plate reports its joint's limit, not a coordinate) | on kd_ex_walk: left / right medians symmetric (now -30 / +24 on pitch), range consistent with the geodesic rotation (6-38 deg), + = forward on 100 % of poses on every leg (now 68-78 % hind in s11); defaults bit for bit behind a flag |
| R4 | the load / campaniform row: rate = a x F_s + b x max(dF_s/dt, 0) with an adapting term, 0 when the contact state is off, F_s smoothed with a stated tau (10-20 ms), and the 0.8 / 0.2 constant named and sourced | ~6 lines, flag | Zill 2024 (rate-dominated, R^2 0.69-0.78 on dF/dt), Szczecinski 2021 | the row's power above 25 Hz from 21-54 % to < 5 %; its peak in the first third of stance on kin_replay |
| R5 | the hooks: full scale ~1000-1500 deg/s and a walking gate with the existing `Gate` transducer (receptors.py:218) keyed on the walk command | ~3 lines, flag | Mamiya 2018 (graded 180-1440 deg/s); Dallmann 2025 (suppressed in walking) | saturated ms on kd_ex_walk from 60-87 % to < 20 %; with the gate, hook rate under the command at the chosen factor |
| R6 | the hair plates' null and limit from the fly, not flygym: the working centre from the replay's medians and the dead band `--hp-thr` 0.7-0.85 | 2 lines, flag | Pratt 2026 (outer 10-15 %); `leg_biomech.md`:347 | hp rows 0 over >= 70 % of the real step's stance on every leg |
| R7 | the contact read averaged over the ms's 10 substeps (or the max), not the last one | ~4 lines | none needed: a sampling fix | flips/s on kin_replay before / after; stance load unchanged within 1 % |
| R8 | note in the ledger: 100 Hz rows deliver 77 Hz (the 3 ms dead time), and the engine's synapse is 3 ms | 0 lines | fastlif.py:81-88, :446-464 | the numbers above |

### the five new flags

| flag | verdict | why |
|---|---|---|
| `--hp-side split` | defensible as the default direction | Pratt 2026: one plate per limit; the SNpp52 pairing is inferred (E). on the middle legs it inherits the pitch coordinate (R3), and at s11's hind poses the side is right only 68-78 % of the time |
| `--hp-thr` | defensible at 0.7-0.85, not at 0 | Pratt's outer 10-15 %; but it is a fraction of an (E) +-45 deg range about a null that is not the fly's working centre (R6) |
| `--untyped-enc` | a probe | `unload` drives 98 mixed cells on a signal that is flicker (contrast 1.23-1.37); `off` is mislabelled (15 Hz tonic, R1) |
| `--sense-gain` | a probe | no source for any per-row scale |
| `--sense-delay` | defensible at 2-12 ms (5 as a default) | life's 5-15 ms includes the synapse, which the engine already charges 3 ms; the rest is transduction and conduction, 0 now |
| `--sense-tonic` | a control, not a sense | note: `review_senses_phase.py --tonic` (:130) writes keys for hp, load and the claw / hook / tact rows only, so with `--hp-side split` or `--untyped-enc unload` the hp45 / hp52 / untyped rows stay live under the "tonic" control (S2's tonic arm ran with both / load, so it was complete) |
