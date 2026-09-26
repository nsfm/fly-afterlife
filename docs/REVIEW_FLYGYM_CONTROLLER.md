# flygym's walking fly, and what it means for ours (review, 09-25)

nate: *"flygym has a working embodied fly....? is it a different kind of model? are we crazy for trying to reverse engineer ours?"*

sources read: the installed flygym 2.1.0 (`.venv/lib/python3.12/site-packages/flygym/`) and its demo package
`flygym_demo/complex_terrain/` (the controllers live there, not in `flygym/`); the NeuroMechFly v2 paper (Wang-Chen et al. 2024,
Nature Methods 21:2353; the EPFL postprint, methods and supplementary tables); the neuromechfly.org tutorials 4a-4d. three short runs
of flygym's own fly (1.5 s each, `fg_walk.py` in the session scratchpad, not in the repo). nothing in the repo was edited.

## 1. what flygym's walking fly is

**no neurons, no connectome.** it is a phenomenological controller: six phase oscillators, one per leg, with fixed phase offsets that
write the tripod down, each oscillator's phase used as an index into one recorded step per leg, played back as joint-angle targets by
position servos, with the adhesion switched on and off by the same phase. two corrective rules on top (the "hybrid" controller) bend
the played-back angles when a foot is too low or hits something. the paper's own word for the CPG is "adapting those used to model limb
actuation in salamanders".

### the CPG (`flygym_demo/complex_terrain/cpg_controller.py`)

| item | value | where |
|---|---|---|
| equations | dθi/dt = 2πνi + Σj rj wij sin(θj - θi - φij); dri/dt = αi (Ri - ri); Euler at the physics step | cpg_controller.py:12-27, 82-94; paper Supp. Note 4 |
| intrinsic frequency νi | 12 Hz, every leg | :170, paper Supp. Table 2 |
| amplitude Ri, convergence αi | 1, 20 | :171-173 |
| coupling wij | 10 wherever the phase bias is nonzero (tripod: only between the two tripods) | :182 |
| phase biases | tripod: 0 or π (legs lf lm lh rf rm rh; lf, lh, rm one tripod); tetrapod and wave also defined | :120-164 |
| initial phases | uniform random (seed 0); magnitudes start at 0 and rise at α = 20/s | :72-80 |
| sensory input | **none.** the oscillators never read the body | |

### the preprogrammed steps (`preprogrammed.py`, asset `single_steps_untethered.pkl`)

| item | value |
|---|---|
| source | one female PR fly, untethered, straight walking in a 12 x 4 x 2 mm prism chamber, filmed at 360 Hz, downsampled to 120 Hz, five keypoints per leg **annotated by hand** over 0.3 s, inverse kinematics to NeuroMechFly's skeleton (paper, "Stepping pattern"; the pickle's meta: `data/3D_pose_alfie/clean_3d_best_ventral_best_side.csv`) |
| what is stored | one step per leg position, 45 samples at 3 ms = **0.135 s** (7.41 Hz as recorded); 16 steps segmented, 7 discarded as not closed, the rest time-warped to the median 0.135 s, closed by linear interpolation over the last 10 %, mirrored left-right, and the combination of 30 that went straightest kept |
| joints | 7 per leg, 42 in all: thorax-coxa pitch / roll / yaw, coxa-trochanter pitch / roll, femur-tibia pitch, tibia-tarsus1 pitch (preprogrammed.py:19-37). tarsi 2-5 passive springs (common.py:56-60) |
| phase to angle | periodic cubic spline over phase 0-2π (:78-95); angle = neutral + r x (spline(θ) - neutral), neutral = the spline at θ = π (:97-100, 138-139). phase 0 = swing onset |
| swing / stance | swing = phase 0 to 2π x (swing time / 0.135 s): front 0.378, middle 0.356, hind 0.311 of the cycle (the pickle's `swing_stance_time`, read at :102-116) |
| adhesion | on outside the swing window (:144-147) |
| played at | **12 Hz**, so the recorded step runs 1.62x faster than it was recorded (0.083 s a step) |
| a second set | `FlyBodyPreprogrammedSteps` (:194-315): steps cut from a 1 s tethered ball-walking clip (100 frames at 100 fps), 200 phase bins, swing fractions 0.40 / 0.31 / 0.46; for the FlyBody model, not ours |

### the hybrid controller's rules (`hybrid_controller.py`)

the task brief listed Cruse's rules, an unloading / lift-off rule, a retraction-triggered swing and a load-dependent stance extension.
**flygym has none of those in its hybrid controller.** it has two rules, and neither touches a phase:

| rule | what it reads | trigger | what it does |
|---|---|---|---|
| **overstretch** ("retraction" in the code) | thorax z minus each tarsus5 z, from `get_body_positions` (:74-82) | the lowest foot sits > 0.05 mm below the third-lowest (:230-236); one leg at a time | a correction counter rises at 800/s while triggered and falls at 700/s after (:255-270); once above 20 it holds for 20 physics steps (2 ms) (:158-165, 242-248) |
| **stumbling** | ground contact force on tibia, tarsus1, tarsus2, world frame, from `get_bodysegment_contact_forces(..., ground_only=True)` (:84-89), projected on the thorax's heading (:238-240) | the projection < -1 force unit (against the heading) on any of the three (:110, 240) | counter rises at 2200/s, falls at 1800/s (:272-282); overstretch wins when both fire (:178-182) |

the counter (capped at 80, :114, 190) multiplies a fixed per-leg joint vector (:20-25: front coxa pitch -0.03, trochanter -0.03, tibia
+0.03, tarsus +0.03 rad per unit; middle and hind similar; paper Supp. Table 5) and a phase gain that is 0 at swing onset, **0.8 at
mid-swing**, 0 at swing end + π/4, **-0.1 at mid-stance**, 0 at cycle end (:285-299). so a triggered leg lifts higher in swing (up to
80 x 0.8 x 0.03 = 1.9 rad on the front coxa pitch at the cap) and extends slightly in stance, and the swing (adhesion off) window is
stretched by π/4 (:250-253). the CPG phase, frequency and coupling are untouched: **the rhythm stays sense-blind; the senses only
reshape the stroke.**

Cruse's rules are elsewhere, in `rule_based_controller.py` (Walknet rules 1-3 only; weights -10, 2.5 / 1.0 ipsi / contra, 3.0 / 2.0,
:370-376). there the "sense" each rule reads is the neighbouring leg's phase in the controller's own bookkeeping (swinging or not,
stance progress 0-1: :455-495), never the body. no load, no unloading, no position at the posterior extreme, no rule 4-6.

### the body, compared with ours

| | flygym's locomotion fly (`common.py:234-282`, paper) | ours (`experiments/body_loop.py:274-279`) |
|---|---|---|
| model | NeuroMechFly v2, flygym 2.1.0, MuJoCo 3.9.0 | the same package and MuJoCo |
| joints | LEGS_ONLY, 42 actuated (LEGS_ACTIVE_ONLY) | the same 42 |
| axis order | YAW_PITCH_ROLL | PITCH_ROLL_YAW (kin_replay refits the clip into it) |
| actuator | **position servo**, kp 45, force +-65 | **torque (MOTOR)**, +-60, set from motor-neuron spikes through a twitch kernel; kin_replay / `--kin-drive` use a position law with kp 150 |
| joint spring / damping | 0.05 / 0.06 (tarsi 7.5 / 0.01) | flygym default 10 / 0.5, or the sourced 20 |
| adhesion | gain **40** (four body weights), switched by the CPG phase | gain **1** (a tenth of the body weight), switched by contact (ledger 15) |
| ground contacts | LEGS_THORAX_ABDOMEN_HEAD on flat; **TIBIA_TARSUS_ONLY** on terrain, sensors off | LEGS_THORAX_ABDOMEN_HEAD everywhere |
| timestep | 1e-4 s | 1e-4 s |

the body is the same mesh on the same physics, but flygym's fly is a stiff position servo with near-free joints and a sticky foot; ours
is springs and spike-driven torques with a weak pad. flygym never asks muscles to do anything: kp 45 against a spring of 0.05 means the
servo owns the joint. (the paper labels forces "mN"; in the model's units, the ones this repo calls uN, the fly weighs ~10, so the
adhesion is 4 body weights and the stumbling threshold is 0.1 of one.)

## 2. what it achieves

| read | number | source |
|---|---|---|
| CPG, flat, 2 s | 27.3 mm, 13.7 mm/s | tutorial 4a |
| CPG, flat, 1.5 s (ours, seed 0) | +14.1 mm/s, 4.6 mm lateral drift; feet on 70-73 % (front / middle), 91 % (hind) | `fg_walk.py flat cpg 1.5` |
| hybrid, mixed terrain, 2 s | 15.3 mm, 7.7 mm/s | tutorial 4c |
| CPG, blocks, 1.5 s (ours) | +5.7 mm/s (flat's 14.1); the right middle foot down 39 % of the time | `fg_walk.py blocks cpg 1.5` |
| hybrid, blocks, 1.5 s (ours) | -4.4 mm/s. **not representative**: my script skipped the tutorial's initial pose and `sim.warmup()` and dropped him from 1.2 mm while stepping; one run, not repeated (the run budget) | `fg_walk.py blocks hybrid 1.5` |
| the benchmark | 20 runs x 1.5 s per controller x terrain; flat: CPG = hybrid (U = 346, p = 1.0), rule-based slower (U = 0); gapped / blocks / mixed: hybrid faster than CPG (p 1e-5 to 4e-7) and than rule-based (p 5e-5 to 4e-7) | paper Fig. 2f, Supp. Table 1 (the speeds themselves are only in the figure) |
| climbing | with adhesion, slopes beyond 90 deg; without it, slips at 30 | paper Fig. 2c |
| terrains | gapped: 1.0 mm blocks, 0.3 mm gaps, 2 mm deep; blocks: 1.3 x 1.3 mm checkerboard, half 0.35 mm higher (base 0.1, so tops at 0.1 / 0.45), boxes 1.1x oversized to overlap; mixed: 3 blocks, a gap, flat, repeated along x | complex_terrain.py:85-243; paper |
| tethered mode | `TetheredWorld`: root as a mocap body, legs free (tethered_world.py:72-106) | |
| turning | a two-number descending signal: per side, the oscillators' amplitude = abs(DN) and the frequency's sign flips when DN < 0 (turning_controller.py:14-36; paper eq. 1) | |

what it cannot do, by design: the gait is written in the phase biases (it does not emerge); the step is one recorded step per leg,
scaled, never re-planned; speed changes by amplitude and frequency only; turning is the hand-written amplitude asymmetry; there is no
load feedback, no timing feedback, no learning; the corrections are two hand-set joint vectors. it is a well-built test rig for a body,
not a claim about how a fly makes a step. the paper says so in its own terms: the controllers are there "to demonstrate that
NeuroMechFly can serve as a test bed".

## 3. are we crazy?

no, but it is a different question, and the difference matters.

| | flygym | this project |
|---|---|---|
| the question | can this body walk, and on what terrain, under a designed controller | does the animal's wiring, run, make the walk |
| where the step comes from | a recording, replayed by phase | must emerge from 373 motor neurons' spikes |
| where the gait comes from | written into φij | must emerge from the cord's interneurons |
| where the force comes from | a kp-45 servo, a sticky foot | spike-driven torque on springs |
| what a success proves | the body and physics can support that gait on that ground | the wiring (plus the ledger's gaps) contains a walk |
| what a failure proves | the controller is wrong (redesign it) | something about the wiring, the gaps, or the body; hard to tell which |

**what flygym can answer that we cannot:** whether this body can walk at all under ideal control (yes, 14 mm/s; our kin replay says
the same with a real fly's angles, 10.4); which designed feedback terrain needs; body-level questions (adhesion, slopes) cheaply.
**what we can answer that flygym cannot:** whether the rhythm, the tripod, the phase switching and the reflexes are in the wiring;
which cells carry them (the 13A arc, the swing-locked excitors, the hind promotors' sense-driven lock); what the file is missing. flygym
has no cell to point at, so it has nothing to say about a fly's nervous system.

**where our difficulty is intrinsic:** the cord's weights are synapse counts, not strengths; no time constants, thresholds, plateaus,
gap junctions or modulators per cell (the campaign's line); the senses are labelled constructions at chosen rates (ledger 10-14, 40);
the muscle path is a summed twitch that cannot carry 11 Hz (ledger 27). any of these can hide a walk that is really there, and nobody
has run a connectome cord to a walking body before us, so there is no known-good to diff against. that is hard, not crazy.

**where it is self-inflicted, and fixable:**

1. **the floor.** every objective so far runs on glass. flygym's own benchmark shows the consequence: on flat, the controller with no
   senses is as fast as the one with them (U = 346, p = 1.0). our S2 / `probe_s12sense` result (the deaf twin walks as well or better,
   every standing vector sense-blind) is the same fact seen from the other side. the solver found the cheaper rhythm because nothing
   asked for the expensive one. that is our choice of test, not the fly's wiring.
2. **the torque path at the fly's step rate.** the puppet and tripod2 show the muscle model tops out near 8 Hz; a fly steps at 11-12.
   flygym dodges this with a servo. we can keep the honest path and still say plainly that the body cannot yet carry the real step.
3. **the weak pad.** gain 1 against flygym's 40. a foot that slips cannot push, and our forward speed is the one number that is off
   by 10x. the pad is a labelled stand-in anyway (ledger 15); its gain is ours to bracket.
4. **scoring a rhythm, not a stroke.** the feet lift and land mid-stroke (lift percentile 0.46-0.48 against the replay's 0.09-0.27).
   flygym gets that timing for free from the recording; we have to earn it, and no term pays for it directly.

## 4. what to take from flygym

### (a) their rules as a spec of which couplings a walking fly needs

their spec is thin: two couplings, both on the stroke, none on the phase. set beside our graph (`docs/PROPOSAL_SENSORY_PLAN.md`, the
class-to-pool table):

| flygym rule | a fly's version | in our cord's graph | what we have seen |
|---|---|---|---|
| overstretch: foot lower than expected -> lift higher in swing, extend in stance | a load / position signal reshaping the stroke | no named load path (the 13 named campaniforms reach 0-6 synapses a pool); SNppxx is the load door and pushes pro over rem (+3,650), lev over dep +118 | untested: a flat floor never makes a foot drop |
| stumbling: tibia / tarsus hit from the front in swing -> lift higher | the tactile avoidance / elevator reflex | tactile one hop: dep +1,212 against lev +444; **lev - dep -1,592**: touch as tallied (all 1,924 cells, mostly ground-contact tarsal bristles) favours pressing down, not lifting. the tibial-bristle subset alone is not split out | untested: glass has no obstacle |
| (none) phase coupling from the senses | Cruse / Dallmann: unloading permits swing, PEP triggers swing | the listening cord locks the hind promotors early in swing through the senses, no single class carrying it (S3) | the standing cord ignores it (S2 tonic control, the deaf twin) |

so our cord already shows more than flygym asks for (a sense-timed promotor phase, distributed across classes: the shape a
terrain-robust reflex should have), and we have not yet shown the one thing flygym relies on, a stumble-lift. the read to add: the
tibia and tarsus bristle cells alone (not the whole tactile class) onto the levators and tibia flexors, direct and one hop.

### (b) the CPG fly as a third yardstick

beside the puppet (scripted motor-neuron bursts) and the kin replay (a real fly's angles, flat only), a CPG + hybrid fly is the one
yardstick that walks **on terrain with its senses shaping the stroke**. it is cheap to run on our body as a position-controlled driver
(the same way `--kin-drive` works): the CPG and the spline give the targets; the two rules read what `seg_forces()` and the tarsus
positions already give us. caveats: its step is another fly's hand-annotated 0.135 s step played at 12 Hz; it needs its stiff servo
and its sticky foot to walk (kp 45, adhesion 40); on our springs (10-20 against 0.05) the kp has to rise (kin_replay's 150 works for
the real clip). use it as a yardstick and a driver, not as a model of the fly.

### (c) the terrain setup, and the crash

**why it crashed.** not a flygym bug in the strict sense; a documented limitation with a poor error:

- `_GroundContactMixin._add_ground_contact_sensors` sets `legpos_to_groundcontactsensors_by_fly = None` whenever the world has more than
  one ground geom (`flygym/compose/world/base_world.py:316-318`); the blocks world has 837 box geoms.
- `Simulation._map_internal_groundcontactsensor_ids` then sets `_intern_groundcontactsensorids_by_fly = None` (`simulation.py:650-652`).
- `get_ground_contact_info` indexes it (`simulation.py:249`): `TypeError: 'NoneType' object is not subscriptable`.
- the class docstring says so (`complex_terrain.py:26-37`) and names the workaround: `get_bodysegment_contact_forces`.
- flygym's own hybrid tutorial never calls it: it passes `add_ground_contact_sensors=False` and reads forces from the segment list.

**the fix** (for whoever edits `body_loop.py`; I did not): make `leg_forces()` (body_loop.py:409-412) sum `seg_forces()` over each
leg's segments instead of reading the sensor. `seg_forces()` already exists (:418), is flygym's own `get_bodysegment_contact_forces`
bit for bit, and its ground-geom table comes from `sim._internal_ground_geom_ids`, which includes every terrain geom. checked on flat
with flygym's fly for 1.3 s: max |sensor norm - segment-sum norm| = 1.4e-14 against forces of ~40 units, so the flat runs of record
would not move. sketch:

```python
_LEGROWS = [np.array([i for i, s in enumerate(segs) if s.startswith(l + "_")]) for l in LEG6]
def leg_forces():
    if args.tethered: return np.zeros(6)
    F = seg_forces(); return np.array([np.linalg.norm(F[r].sum(0)) for r in _LEGROWS])
```

(the sensor is a netforce contact sensor on the leg's most proximal contact body's subtree, i.e. the whole leg against the ground; the
sum of the leg's segment force vectors, then the norm, is the same quantity.) `kin_replay.py:117` has the same call and needs the same
change for terrain. also pass `add_ground_contact_sensors=False` on terrain, so nothing half-built is left in the model.

**the rest of their setup:** spawn at z = 1.2 on terrain (ours: 0.5 + 0.1 + hmax = 0.95 on blocks); `TIBIA_TARSUS_ONLY` contacts,
because the world adds one explicit contact pair per fly geom per ground geom (base_world.py:299-311): with our
LEGS_THORAX_ABDOMEN_HEAD that is every leg, thorax, abdomen and head geom times 837 boxes. a compile-only check of that world
(`add_fly` with the full preset, then `compile()`) had not finished after 12 minutes on a loaded machine and was killed; with
TIBIA_TARSUS_ONLY the same world built and ran 1.5 s of hybrid walking in 36 s wall. we need the coxa and thorax contacts for the
kneeling read, so either pick a middle preset (LEGS_ONLY, or tarsi + coxae + thorax as an explicit segment list) or add the pairs only
for the boxes near the fly; time the build before any long run.
their benchmark ran 1.5 s from a settled pose (initial angles held, `sim.warmup()` 0.05 s) with adhesion on.

### (d) can the listening rig run on terrain?

only as a perturbation test, not as a walk. what breaks: the clip is joint angles from a fly on a flat floor, so on blocks a stance
foot meets a 0.35 mm step (a third of the thorax height) early or finds nothing; the servo (kp 150, clip +-60) drives the joints to the
recorded angles anyway, so the body is shoved, tilted or dragged and the feet slide, and over a gap the stance leg pushes air. and
because position control pins the angles, the claw and hook rows keep reporting the clip, not the terrain; only load and touch would
carry the ground. that does make one clean experiment: the same imposed angles, flat vs blocks, asks whether the cord's lock moves
with load and touch alone. it cannot ask the cord to adapt a step, because the step is not the cord's.

a CPG + hybrid driver can stand in, partly: its stroke does change with the ground (lift higher after a stumble or a drop), so the
senses see a terrain-adapted leg, and it keeps walking where the clip would jam. but its adaptations are two designed rules, so the
cord would be listening to flygym's reflexes, not a fly's, and its step is not the real fly's. better than nothing for "does the cord
lock differently on rough ground"; not a replacement for real-fly kinematics on terrain (which would be the real yardstick, if such a
recording exists: worth a literature check).

## 5. the answer, plain

flygym's walking fly is a good puppet, not a nervous system: six oscillators with the tripod written into them replay one
hand-annotated real step at 12 Hz through stiff position servos and a foot that sticks at four body weights, and two corrective rules
lift a leg higher when a foot drops or stumbles. there are no neurons and no connectome anywhere in it, and its rhythm never listens to
the body; its own benchmark finds that on flat ground the controller without senses walks as fast as the one with them. that is the
same thing we just found, from the other end: our deaf twin walks best on glass because glass never asks the senses anything. so
we are not crazy. we are asking a harder question (is the walk in the wiring) that flygym never asks, on the same body, and our
biggest self-inflicted handicaps are fixable: a flat floor, a pad a fortieth of theirs, and a muscle path that cannot yet carry an
11 Hz step. take their terrain (with the contact fix above), their CPG fly as a third yardstick on rough ground, and their lesson that
flat ground cannot tell a sense-blind rhythm from a sense-driven one.
