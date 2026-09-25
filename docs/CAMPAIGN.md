# the campaign: a body that stands up (opened 2026-09-22 22:35 PDT)

nate, tonight: *"we're not running a research lab. we're doing a task as honestly as we can for the love of curiosity. i'd like to see an
entity that i could reasonably call a fly; i wouldn't begrudge a fly an unusual motor neuron synapse. let's learn what we can, and more
importantly, let's play, and log our compromises as we do."*

so the line moves, on purpose, and this file is where it is written down. `docs/SEAM.md` stays the record of what was measured;
this is the plan and the ledger of what we changed on the fly to get there.

## the line, as of tonight

- **physics stays as accurate as we can make it.** gravity, springs, muscles, contacts: sourced, never tuned to the outcome.
- **biology is ours to fill in.** the connectome has wiring and nothing else: no time constants, no thresholds, no transmitter kinetics,
  no plateaus, no modulators, no gap junctions, no synapse under five. every one of those is a gap, and filling a gap is fair.
- **a signal is natural if there is a biological story for it,** unnatural if it is an algorithm wrapped around puppet neurons. a neuromodulator
  state driven by cells that exist is natural. a sine on the motor neurons is not.
- **per-type tuning to measured ranges is fair. per-neuron tuning is fair where somebody measured that neuron, and logged where nobody did.**
  a new connection needs a reason (a source, or a gap we can name), not a proof.
- **the objective is the line, not the knob.** a fitter may search inside the ranges above; its targets are measured things (Pugliese's
  7-15 Hz, Azevedo's rates, Sapkal's phases), never "did he walk."
- **every compromise gets a row in the ledger below,** with what it was, why, and what it would take to remove it. we revisit at the next
  connectome or the next paper that does this better.

## the action list, least to most drastic

1. **put the weak edges back.** DONE 09-22: the floor was ours (`--min-weight 5` in the build), the release has every edge; rebuilt as
   `brain_cord_all.npz` (3.5x the edges, 25 % more synapses); the cord baseline does not move on it. `docs/physiology/weak_edges.md`.
2. **synaptic kinetics per transmitter.** one decay for every synapse now. SOURCED 09-22 (`knobs.md`): ACh 4.5-6.7 ms and GABA-A 3.7-6 ms are the
   SAME speed in the fly; only glutamate (GluCl) has a slow number, ~300 ms, one larval trace, an upper bound. the term is built (agent C, oracle)
   and kept labelled; the "20 Hz drops to 7-15" bet is withdrawn before the test. a kinetics term must hold peak or charge and say which.
3. **intrinsic properties per type.** SOURCED 09-22: Azevedo 2020 gives the tibia flexor pool rest -48 / -60 / -68 mV and input resistance
   700 / 300 / 150 MOhm for slow / intermediate / fast, and **the slow cells fire ~30 Hz at rest** (ours 0.00). thresholds and taus unmeasured
   for any leg MN; extensors never recorded. RUN 09-22: every flexor at the slow rest (3 mV to threshold, x2.3 input): 0.14 Hz under the
   command, 2.7 with the load off (WITHDRAWN: those were the large, fast cells). DONE RIGHT 09-22 late: the graded labelling (small third
   slow), synapses AND membrane noise scaled by the resistance ratio (a new engine term), the standing senses: the small third fires at rest
   (1.2 Hz, three of three), the large third and the extensors do not. Azevedo's ordering; his 30 Hz is 25x away and is the cell's own (item 4).
2b. **reversal potentials.** LANDED 09-22 (44a16b8, dcfbf9f; `--syn-rev 70:-5:-5 --syn-rev-hold each`). the as-built `ach` hold loses inhibition
   fourteen-fold and runs the cord away; `each` holds every PSP at rest and shunts. it lifts the cells the winner held deep by 2-3 mV and halves
   the flexors when the senses are on; not the flexors' lever. **original note:** GABA-A and GluCl reverse near rest in the fly (`knobs.md`): inhibition is a shunt, not a current. the engine
   subtracts inhibitory current without limit, which is why fourteen-to-one inhibition parks the flexors where no threshold reaches them.
   an engine term: inhibitory (and excitatory) conductances to reversal potentials, off by default, oracle. NEXT, after item 2 lands.
4. **plateau potentials and rebound on named cells.** LANDED 09-23 (2aa78b7, `--pic`): a borrowed persistent inward current on the small tibia flexors
   gives 12 / 36 / 62 Hz at rest at three borrowed sizes with everything else at zero; Azevedo's 30 falls between the first two. ledger 9.
   the pair (09-23): plateaus + fatigue on both sides, with and without the shunt: the two sides fire TOGETHER (+0.2 to +0.4 at zero lag),
   no alternation at any lag to 2 s. the file's 13A / 13B pair is not a half-centre at its weights; the switch is not in its intrinsic properties.
5. **neuromodulation as a state.** DESIGNED AND PARKED 09-22 (`octopamine_state.md`): the leg octopamine cells EN00B008 get 62 synapses from
   DNg100 and 716 from DNp68; under DNg100 alone they are silent (0 Hz), so the state is zero in our arm. a DNp68 question; no fly magnitude.
6. **finish the senses.** MAPPED 09-22 (`world/leg_senses.npz`, `leg_senses_map.md`): every leg sensory cell by leg and modality. the floor and the
   body's load row were driving club / hook cells that are silent at rest (ledger 6). next: the floor by subtype; tactile on contact, hair plates
   from coxa angle, campaniform from rising load, clubs and hooks from motion, in the body loop.
7. **add connections.** OPENED 09-23 on the 19B -> 19A pathway (ledger 26): weight and drive sweeps on the cord and the honest body.
   also queued (nate): a puppet gait as a baseline, so the connectome's attempt has a "working" body to be measured against.
   nate (09-23): no full-brain runs until the cord steps on its own; "we know the body should have a walking reflex without the brain; we
   haven't provided it yet." the gap is the cord's. original: gap junctions; the flexor motor neurons' inputs where tracing is thin. a reason each time.
8. **the fitter,** bounded by 2-5's ranges, aimed at measured targets.

**the target, named 09-22 night (`docs/SEAM.md` "the campaign opens"):** the tibia flexors are silent because the 13A / 12B / 19A premotor
inhibitors, woken by the standing load and the command, hold the flexors and their excitors down and inhibit their own releasers (IN13A002
-> IN13B019, 2,279 synapses). the loser's side has no live excitation under tonic senses. so every item above is aimed at one thing: what
lets IN13B019 / IN13A006 / AN06B002 and the flexor excitors IN21A004 / IN03A004 win a half-cycle. read those cells, not the gait.

order: 1 tonight, 2 and 3 this week, then look. if the flexors wake and the 20 Hz drops toward 10 on sourced changes, the rest is earned.
if not, 4-7 are a claim about what the file is missing, and we say so.

## day two (09-23, opened 10:16 PDT)

nate, on the reversal clip: "still a bit twitchy but less chaotic, and he doesn't totally flip himself over. seems like progress." and on the
methods dig: "the field is less shy than we are." agreed, with the edit that the wrong answer still exists (fit until he walks). two threads:

- **4 (running).** the small flexors' own tone: a persistent inward current on the small third, borrowed parameters named, Azevedo's 30 Hz at
  rest as the check, three values of g reported and none tuned to hit it. engine term, oracle, one arm.
- **the command (running).** one tonic DN drives the extension side and knocks the honest body over. the walking command as a population,
  sourced (which DNs, what rates, tonic or phasic, which premotor side each favours); meanwhile the recorded whole-fly DN population
  (`--dn-playback world/record/dn_census_0922`) replayed on the honest body beside the tonic command and rest, both labellings.
- then both together on the body, both labellings, with clips.

**day two, closed (11:02 PDT).** item 4 landed (`--pic`): the small tibia flexors reach Azevedo's rate at a borrowed size, on the cord and on
the body, in his ordering, in both labellings; force per spike sourced (Azevedo 2020, eLife; tibia flexor only) and built (`--mn-force`); the
walking command sourced (tonic; no measured rates; DNg100 is the extension neuron) and its population arms switch nothing; the recorded
population and the five-DN population both stand the shunted body. **the switch is not in the premotor pair:** plateaus + fatigue on both
sides of the file's 13A / 13B pair, with and without the shunt, co-fire at every lag to 2 s. two withdrawals in place (the folded leg was
not the flexors' force; the fast-spike claim was wrong). **where the sourced moves end:** the two candidates left for a rhythm are (a) the
leg's movement senses closing on the body's own lifts, which is a read, not a term, and (b) stronger mutual inhibition than the file
has, which is item 7 and needs a source. nothing else on the list has a paper behind it.

**the lift read (09-23 afternoon):** done. lifts come in five-hertz bouts per leg, uncoupled across legs, present in every arm with an
unloaded leg including rest and the old fit; the hooks lead each lift because the leg is already moving, the subnet fires with the
unloading. **neural** (09-23, `--freeze-mn 15`: muscles frozen, every leg stops; the cord in the loop, the bouts continue). a per-leg reflex
oscillation at five hertz through the leg's senses, the first rhythm the connectome makes with its body and no fitted term. uncoupled
across legs (at most four legs lift; the right front and right hind never do); no gait yet.
**WITHDRAWN (09-23, review R1: the force was not read in the no-load arms; the no-senses arm steps too). the bouts need a NOISY MOTOR DRIVE at the cord's rates and nothing else: Poisson trains at each motor neuron's mean rate make the same bouts, three of three (`--mn-poisson`). the rhythm is the body's; the connectome sets the posture. was:** the load reflex. campaniform rows alone make the bouts; position and movement senses alone make none
(he holds all six feet up); no single sense is necessary, the load is sufficient. the stick insect's stance-swing transition on the fly's wiring.
the hinted middle-leg exclusion did not replicate (one seed); he leans right and the left legs co-lift. coupling: central in the fly
(Mendes 2013, Sapkal 2026's 19B commissurals onto 19A locals). LOGGED AND SILENCED: present, wired as described, nearly silent under
the recorded command (0.4 / 3.5 Hz), 3 / 12 Hz under DNg100 at 100; silencing them or their targets changes nothing. **item 7 now has a
named circuit and a source:** the 19B commissural -> 19A local pathway, underdriven at the file's weights. nate's call.

**the yardstick and the listening cord (14:45 PDT, 09-23).** nate on the kinematic replay: "a natural fly, walking at varied paces,
turning, pausing... the back legs genuinely do not lift much if at all, but do provide a push. the front legs... contribute a lot of the
pulling. the central legs are also pushing back and sweep a broad range... the fly is standing much more upright." on the refined puppet:
"no legs are providing enough backwards push, and he's hanging lower to the ground than the true fly." and his move: use the imposed
walking to drive the cord's senses and watch the motor neurons. built as `--kin-drive`: the living fly's kinematics move the body by
position control, every sense is computed from that moving body, the cord runs under its command, and its motor output is logged and
not applied. the read is phase-locking of each motor pool and each cited premotor cell to the imposed step, against a deaf control.
RESULT: the 13A inhibitors phase-lock to the imposed stance (and to the swing when the claw labels flip), vanish when the cord is
deaf; the levators, the tibia flexors and IN21A010 do not lock. the cord shapes a step's inhibition and not its excitation.

**the night of 09-23 (15:33 PDT):** three reads. the imbalance is by pool, not by size; the claw is pinned (row 1); the lift side's reflex
arc is present, phase-correct and starved (the flexor excitors and IN21A010 lock to a real step's swing at a hertz or two while the 13A
hold side locks at 15-50). **next:** item 7 in its defensible form: scale the inputs onto the swing-locked excitors (IN03A004, IN17A028,
IN21A022, IN21A010) 2x / 5x / 10x, cord then body, the listening rig's phase read as the check, the deaf twin as the control, the puppet
as the yardstick; and the muscle ceiling (FlyMimic's Hill muscles on six legs) beside it.

**the release (16:04 PDT, 09-23):** the lift side is awake under row 28 and the hold side never lets go; a step is a release. the 13B lineage
(the 13A cells' opponents in the file and in Syed 2026) and every inhibitor of the hold side are logged on the listening rig with a deaf
twin: which lock to a real step's swing, and are they, like the excitors, phase-correct and starved. if so, row 28's form on them, with
the lift side at x3 (the gain that kept him up), is the compound arm that could turn a lift into a step. running.

**the solver's first hour (17:57 PDT, 09-23):** by generation five the best vector scores 0.46 (the file's own 0.21, the replay 0.98): lift
x3.4, levator motor neurons x3, the release x0.45, the command at 135 Hz; he sits low (feet 5.5 of 10 uN) and lifts. nate, from the clip:
"front legs way too high, but the back legs are pushing and there are signs of a gait." let it burn; the watcher renders the next best. **generation 13, 0.50 (18:32):** nate: "great progress in the back legs. middle legs are mostly lifted too high and aren't giving a pushing force. front legs fairly idle."

**the solver's plateau (22:38 PDT, 09-23):** the best has sat at 0.568 since generation 29 (g029_c03: lift x5.5, release x0.25, hold
x0.48, the command's inhibitors x3.4, the levators' inhibitors x2.4, the subnet x0.30, levator MNs x3.6, plateau 0.80) through
generation 56; CMA's step is 0.04 of the range, so this is one basin, and s2 (a fresh seed, a wider step) is queued to look for another.
rendered: `solver_best_g029_c03.mp4` and `_slow.mp4` (feet 6.5 of 10 uN, coxae 2.8, thorax 0.59 mm; motor neurons 6.9 Hz per cell).

## working habits

one change per run, controls beside every arm, both claw labellings beside every body result, the oracle before any engine commit, agents
on their own PIDs, no clock time typed by hand. opus agents carry the labour (literature, builds, sweeps) and leave durable documents;
the reads and the record stay mine.

## the ledger of compromises

| # | date | what | why | to remove it |
|---|------|------|-----|--------------|
| 0 | 09-21 | the headless cut keeps the descending neurons as driven inputs | a decapitated fly's DNs can be driven (Bidaye 2020) | a brain |
| 1 | 09-22 | claw labels reported both ways (as printed / swapped). PINNED 09-23 (`claw_and_13A.md`): SNpp50 = flexion-tuned, SNpp51 = extension-tuned, i.e. `50flex`, at 85-90 % from the file's wiring against Lee 2025 and Syed 2026; `50ext` is positive feedback and a control only | no paper names the types | an axon match against Mamiya 2018 / NBLAST against FANC's claw axons, or a recording |
| 2 | 09-22 | edges under 5 synapses dropped at the build (brain_whole.npz / brain_cord.npz) | a build default of ours; the release has them | removed: `brain_*_all.npz` beside the originals; every run of record is on the floored file, and the cord baseline is the same on both |
| 4 | 09-22 | the leg's tactile afferents (SNta, 2,573 cells) driven at a rate as a stand-in for ground contact | the file's 13B-side excitors take 27 % of their excitation from them and nothing drives them; a standing fly's tarsi are on the ground | a contact model on the body; as a cord diagnostic it wakes the releaser to 2.5 Hz, not the switch |
| 5 | 09-22 | tibia flexor thresholds set per type from Azevedo 2020's resting potentials (slow 3 mV, intermediate 15, fast 23 to threshold), the slow / intermediate / fast labelling by size rank within the pool | measured rest per class; the labelling of which cell is which is inferred | a per-cell identity; and it did not wake them (see 2b) |
| 10 | 09-22 | the load row's rate: 15 Hz x (foot force / standing force), `--leg-load-hz` | no adult campaniform rate exists | a recorded rate |
| 11 | 09-22 | the claw's rate: `--claw-hz` 100 x |angle - 90| / 60 deg, and which class is which (row 1) | Mamiya's tuning is imaging; the scale is chosen | a recorded rate |
| 12 | 09-22 | the hooks' rate: `--hook-hz` 100 x velocity / 300 deg/s | chosen | a recorded rate |
| 13 | 09-23 | the hair plates: 30 Hz toward the coxa's limit (`--hp-hz`) | threshold angle unpublished | a recorded rate |
| 14 | 09-23 | touch: a quarter of each leg's bristles at 20 Hz on contact with a 5x onset burst; the burst restarts on every chatter of the force (review R5) | no adult bristle recording during contact | a recorded rate; a debounced contact |
| 15 | 09-22 | the pads: adhesion switched by contact force (`--adhesion contact`, gain 1 uN) | a fly's pads hold several body weights; the switching rule is ours | a pad model |
| 16 | 09-22 | the per-cell membrane-noise scale following the synaptic scale (`--size-noise`) | an assumption: equal current noise across sizes | a measurement of a slow MN's noise |
| 17 | 09-22 | the slow / intermediate / fast labelling by input-synapse third, pooled across all six legs (review R3: the left front and left middle get no slow cell) | no per-cell identity in the file | per-leg thirds at least; an identity |
| 18 | 09-22 | reversal potentials 70 / -5 / -5 mV re rest, held each (`--syn-rev`) | the reversals are larval numbers; the hold is a choice | adult central measurements |
| 19 | 09-23 | force per spike by class, the thirds as the classes (12 cells "fast" where the pool has one per leg) | Azevedo's numbers are the flexor's only | per-leg classes |
| 20 | 09-22 | the recorded DN population replayed in 100 ms chunks (`--dn-playback`) from a whole-fly run that was mostly standing | the only recording of his own command | a walking recording |
| 21 | 09-21 | the body's springs: the clips ran on flygym's default stiffness 10; the record's 0.14 "measured" was 10 / 70, a derivation (physics review); the joint limits +-45-70 deg with a stiff solref; joint damping 0.5 unsourced | no fly leg spring was measured here | the sourced 2e-8 N.m/rad (= 20) with the derivation shown; a damping source |
| 24 | 09-23 (resolved as an option: `--load-from tarsi`, the standing line from the tarsi; on the sourced springs 9.65 of 10.05 uN on the feet) | "he stands": the standing statistic counted thorax / abdomen / head only; the hind coxae sit on the floor carrying 45 % of him | a blind spot in the read | the check from the tarsi only, the coxa share reported (to do first) |
| 25 | 09-23 (an option: `--hind-map v2`; the hind levators stay silent, the cord's) | the hind coxa pitch has no motor neuron; MNhl62 / MNhl59 unmapped | the joint-role table was built from the front leg's map | a muscle on the hind coxa pitch from the hind leg's own motor neurons |
| 22 | 09-22 | the size CSV lives in the session scratchpad (`flex_graded_abs.csv`) | built ad hoc | `world/flex_graded.csv` in the repo (to do) |
| 23 | 09-23 | the noise scale, the plateau current and the thresholds together make the small flexors fire; an isolated cell at that threshold and noise fires 0.8 Hz alone (review R4) | the rest is a construction | a fly measurement of the slow MN's intrinsic rate |
| 26 | 09-23 | **item 7, approved by nate (13:35):** the synapses among Sapkal 2026's left-right coupling pathway (AN19B009, IN19B005 -> IN19A011 / 012 / 001 / 016, IN19B003) scaled x3-x30 by `--edge-scale`, and/or the commissurals driven at 20-50 Hz by `--drive`; on the cord and on the honest body | the pathway is named by a paper and present in the file, wired as described, and nearly silent under any command we give (0.4-12 Hz); Pugliese found it "insufficient to couple" at the file's weights; no fly measurement of its synaptic weight or its drive exists | a measurement of either; every number produced under this row is a fit and is reported as one |
| 27 | 09-23 | the muscle model: Azevedo's twitch kernel summed linearly per spike, clipped at +-60 nN.m, no fusion, no length-tension. TESTED 09-23 (`--muscles hill`, FlyMimic's Hill muscles built onto six legs by rule): on the sourced springs they cannot move a leg (1-10 nN.m peak against Azevedo's ~42); on FlyMimic's soft springs they move the legs with a 5 ms lag and cannot stand. the open question is force scale, not fusion | the fly's twitch is sourced; its summation at 50-100 Hz is not, and a real fly's legs on this body walk at 11 Hz by position control where the muscle path cannot carry more than ~8 | a measured force-frequency curve for a fly leg muscle, or FlyMimic's Hill muscles on all six legs |
| 28 | 09-23 (15:35) | **item 7, the defensible form:** the input synapses onto the four excitatory premotor types that lock to a real step's swing (IN03A004, IN17A028, IN21A022, IN21A010; 30 cells) scaled x2 / x5 / x10 through the size path, cord then body, under DNg100 | the arc is present and phase-correct in the file and fires at a hundredth of a step's rate; the hold side is wired 6-11x beyond its size where these are wired to size; no measurement of these cells' synaptic weights exists | a measurement; every number under this row is a fit, checked against the listening rig's phase (a swing-locked whisper should become a swing-locked burst), the deaf twin and the puppet's numbers |
| 29 | 09-23 (16:04) | a scale on FlyMimic's muscle forces (`--hill-force-scale`), chosen inside the span between FlyMimic's fitted forces (1x) and Azevedo 2020's measurement (~4-40x, the ratio to be reconciled), with the springs beside it | two sources disagree and the body stands on neither; nate: "disagreement in the literature leaves room for us to play" | a fly leg muscle's force-frequency curve; until then every Hill arm carries its scale in its name. RUN 09-23: the ratio is 4x per spike and 36-40x max-to-max; at x10 on the sourced springs the Hill muscles carry an 11 Hz step with zero lag and he stands 17 s then flips; x6-7 stand the run; no arm makes a tripod; the crouch and the short swings remain |
| 30 | 09-23 (16:09) | the compound arm: the inputs onto the four swing-locked releasers of the hold side (IN14A008, IN13B013, IN13B006, IN13B004) scaled x3 / x5 / x10 beside the lift side's excitors at x3 (row 28) | both sides of a step are present in the file, phase-correct and starved, and the lift alone drops him | a measurement of either side's weights; every number under this row is a fit, checked on the listening rig's phase, the deaf twin and the puppet |
| 31 | 09-23 (16:16) | **the solver** (`experiments/solver/`, `docs/SOLVER.md`, being built): an optimiser over ~16 labelled gains on named cell sets (rows 28-30's sets, the hold side, the command's inhibitors, the subnet, the levators, the plateau strength, DNg100's rate), objective = the replay's numbers (standing, lift rate 5-11 Hz, tripod antiphase, forward speed) with a physiology penalty, two seeds, cord prefilter | nate: "another comparison point, like the puppet or the live-fly motion"; and (20:45) "isn't the fundamental circuitry still the fly?": yes. nine scalars on named sets cannot make the wiring do what it lacks the cells for; what they find is the fly's circuitry with its gains set, as Pugliese's, Lappalainen's and Kakaria's are | a result under this row, reported with its vector: which sets it leaned on, how far from the file's weights, checked on the listening rig (the phase is still the senses') and by the reads (a slide, a hop or a held leg is not a step). the earlier wording, "a puppet by construction, never a result", overstated it and is withdrawn here |
| 32 | 09-23 (23:55) | **the solver's objective, v2** (`--objective v2`): a per-leg stance term added to the score. a leg earns full credit for being off the ground 20-45 % of the time (the replay's swing fractions 0.32-0.42), nothing when planted (< 5 %) or held up (> 70 %), linear between; weights stand 0.10 / step 0.20 / coord 0.30 / progress 0.20 / stance 0.20. and (23:59, nate: the thorax should stay steady) a wobble penalty: max(pitch sd, roll sd) after the warm-up free to 7 deg (three times the replay's 2.2 / 2.5), 30 % off at 25 deg; a penalty on lurching, not a reward for a pose (the replay's own pitch is -1.3 deg, no target set). v1 stays the default so s1's scores keep their meaning | nate, on the 0.57 clip: a gait in the front and back legs with the middle legs pinned in the air. under v1 a raised leg earns no lifts but costs nothing, and four feet carrying him score nearly as well as six; the search found the loophole (rm off the ground 77 % of the time in g029_c03, lm 59 %) | objective.py, `stance_credit`; the kept s1 candidates rescored offline: every one rocks 17-20 deg sd (the replay: 2.5) and takes a 0.16-0.22 wobble penalty; g029_c03 0.568 -> 0.413, g036_c05 and g058_c05 (the steadiest, the most even feet) 0.44 and top under v2 | a scoring rule, not a claim about the fly; it says what a walking leg looks like, from the replay | drop the flag; the record stores which rule scored each run |
| 33 | 09-24 (00:10) | **the solver's levator gain split by leg pair** (`levMN_f / levMN_m / levMN_h`, eleven parameters from s3 on) | nate, on the manual tuning: the middle legs got a gait while the front and hind stood still, and the solver pins the same pair. the wiring says why: the middle pair's levators take 2,274 excitatory synapses per cell against 190 (front) and 330 (hind), from 117 presynaptic partners against 28 / 33; the same top drivers (IN21A010, IN19B012) at ten times the weight. one shared gain cannot wake the front and hind levators without overdriving the middle | params.py, the fifth field of a gain set names the pair; s1's records keep the single `levMN` | whether the tenfold is the fly's (the middle legs are the walking fly's main lift) or the reconstruction's (T2 traced denser) is not settled: Pugliese's cell volumes cover the front-leg cells only, so the size test of 09-23 15:19 cannot be run on the middle pair | drop the pair field; one gain again |
| 34 | 09-24 (18:15) | **the solver's objective, v3** (`--objective v3`): v2 with progress = forward speed / 8 mm/s instead of / 2 | nate's read of the s3 clip (the knee locked, the middle legs paddling, no push) checked against the replay's joints: tibia range 1-11 deg against 14-73; the extensors silent at 0.8 Hz. under v1/v2 a 2 mm/s paddle earned the full progress term and the replay's 10.4 earned no more, so the push was never paid for | objective.py; the replay 0.926 under v2 and v3, s3's best 0.469 -> 0.429, s1's 0.432 -> 0.356 | the target is what walking achieves (distance), not what a step looks like; nate: the gains fill in unknowns the file cannot locate, biological and simulation, under the wiring's and the joints' constraints, and that is not sculpting | drop the flag |
| 35 | 09-24 (20:30) | **the solver's push levers** (`pushexc`, `pushinh`, `pushMN`; fourteen parameters from s7 on) | nate: are the criteria too weak, or are we not giving it the right levers? the levers: none of the top eight excitors of the tibia extensors (IN20A.22A007, IN04B031, IN12A001, ...), the depressors (IN20A.22A001, IN19A010, ...) or the remotors was in any set; the one solver cell among their inputs, IN13B006 in `release`, inhibits the depressors, so the gain that kept him standing turned the push down. s6 (v3 from s3's basin, two hours): posture terms near full, progress 0.06, the extensors at 0.4 Hz; the search maxed what its levers reach | params.py; the sets are the top excitors and inhibitors by synapse count onto those motor neurons in `brain_cord.npz` | the push side's excitation is diffuse (the top eight cells carry 23-28 % of it against the levators' 39 %), so a gain on eleven excitors reaches a quarter of the push's drive; the motor-neuron gain reaches all of it | drop the sets |
| 36 | 09-24 (20:50) | **the solver's objective, v4** (`--objective v4`; docs/REVIEW_SOLVER_OBJECTIVE.md): support as a multiplier, M = 0.5 + 0.5 x ramp(weight on the tarsi / the whole ground reaction, 0.50 to 0.95), on step 0.25 + stance 0.25 + coord 0.20 + progress 0.30; the stance band from the replay's own read (0 at 0.03, full 0.10-0.55, 0 at 0.75 off the ground); wobble free to 5 deg and full at 15; the MN penalty on the runaway fraction (> 60 Hz) only; `stand` merged into M | the review (opus, nate's ask): the steady basins kneel, 30-41 % of the weight on femora and tibiae against the replay's 0, and less rocking goes with less weight on the feet (spearman -0.62), so a steadiness term alone paid for kneeling; `stand` at 0.10 and linear charged s6 0.04 for it. the replay's legs are off the ground 0.09-0.49 of the time and scored 0.74 on v2's stance band. 69-84 % of leg MNs are silent in every evaluation, the file's weights included, so the MN penalty was a 0.15 tax with rank noise. speed and rocking are one axis across the 60 kept runs (+0.96) | objective.py; the replay 0.972, s1 / s3 / s6's bests 0.27 / 0.32 / 0.31, the file's standing arm 0.257 below all three (a multiplier, so standing still does not win; an additive support term would have, 0.353) | the review's own caveats: v4 will pull toward fewer, better-supported steps unless the push levers make support and stepping compatible; time on < 3 feet and the COM margin logged, not scored | drop the flag |
| 37 | 09-24 (21:05) | **the solver's objective, v5**: v4 plus a lean penalty, 0.30 x ramp(max(abs(mean pitch), abs(mean roll)), 10 -> 30 deg) | nate, on the probe's clip: standing, leaning forward heavily, rotating, no gait. the arrays: pitch mean +37 deg (the replay -0.6); v4 scores the rocking (the sd) and not the lean (the mean), so a fly standing on his face at a steady angle was free | objective.py; the replay 0.972 unchanged; pushexc x4 0.527 -> 0.349 (a full penalty at 37 deg), pushMN x2 0.462 unchanged (lean 3.7) and now the top; s1's best 0.271 -> 0.241 (15 deg) | a lean of 37 deg is not a pose choice, it is a fall in progress; 10 deg free is four times the replay's variation and clear of every non-leaning basin (2.5-6) | drop the flag |
| 38 | 09-24 (21:17) | **the solver's sets, from the wiring review** (docs/REVIEW_SOLVER_LEVERS.md; sixteen parameters): `pushexc` split by target into `pushdep` (IN20A.22A001/028, IN19A010, IN17A017: 19 % of the depressors' excitation) and `pushext` (IN20A.22A007/004/005/036, IN04B031/027, IN12A001: 21 % of the tibia extensors'); `pushinh` dropped; two coordination sets, `coordC` (IN04B018, IN07B006, AN19B014, AN19B004, IN08A010, IN08A003, AN06B004; 27 cells) and `coordI` (IN02A003, IN01A007/010/009, IN03A001; 20 cells) | the coordination term (0.20, the largest after progress) had no lever, and the probe's coord gain (0.26 -> 0.46) came from the front legs planting, not alternating (front both-off 0.68 -> 0.06); the coordination cells were found by how much each passes one leg's swing / stance phase to another leg's motor pools, against a shuffle null (200 draws, p < 0.005 each); the literature's named cells mostly do not hold up in this graph (AN19B009 neutral, IN19B005 weak). the runaway is not a loop (pushexc gets 4.5 % of its excitation from itself): the size path lowers the threshold and raises the noise together, so at x8 the cells fire 80-95 Hz in the first 100 ms before any input; IN19A008 (in levinh) crosses 100 Hz first and shuts the levators. push gains bounded to [1, 6] in the searches | params.py; the coordination sets are a count-and-sign argument from the graph, unprobed | ledger 26 found Sapkal's pathway coupled nothing at x30, but then no leg stepped; now every leg does, so the premise changed, not the evidence | drop the sets |
| 39 | 09-24 (23:00) | **the stance-timing sets** (docs/REVIEW_STANCE_TIMING.md; nineteen parameters): `swing` (IN17A052, IN17A061, IN19A016, IN08A043, IN16B061, IN08A036; 92 cells, lift-with-promotion carriers, purity 0.83), `stancegate` (IN12B002, IN16B014, IN08A012, IN16B098, IN16B074, IN13B033; 30 inhibitory cells, 0.99), `stance` (IN21A017, IN01A011, IN01A020, IN18B006, INXXX032, IN18B038, IN12A027; 40 excitatory cells, 0.93) | the standing vectors lift and swing but nothing ties the two: in the front legs lift is in phase with promotion (+0.56) and with remotion (+0.37) alike (the coxa co-contracts before lift-off, in the deaf cord too); the middle promotors barely fire (0.4-0.9 Hz against the remotors' 14-35); the hind promotors fire in stance, 170-200 deg off the listening cord's early-swing lock. in the graph the wrong pairings (levators with remotors, depressors with promotors) outweigh the right ones 45,005 to 30,839 synapses, and 68 % of the levators' interneuron excitation comes from cells that also drive the remotors; every gained set leans wrong (purity 0.13-0.42) except coordC. DNg100 reaches the coxa pools in one hop and the lift pools in two, excites the remotors and inhibits the promotors in every leg, and its rate (49 / 75 / 100 Hz) does not move the lift-promotion phase (+0.57 / +0.55 / +0.55); the plateau cells lock to nothing | params.py; probed one at a time on s10's best between s11 and s12 (x0.5, x2, x4), their cells logged | none of these types was logged in any standing vector, and the inhibitory ones nowhere: the probe is the first read of them firing. also found: the left front and left middle tibia flexors are silent (0.0 Hz) standing and listening | drop the sets |
| 9 | 09-23 | a persistent inward current on the small tibia flexors (`--pic smallflex:G:3:3:50`), parameters from cockroach / locust motor neurons | Azevedo's slow cells fire ~30 Hz at rest partly on their own; no fly leg cell has the current measured; the file gives them 13-111 synapses | a fly measurement of the current; g is bracketed, not pinned |
| 7 | 09-22 | in the cord alone, the standing leg's afferents driven at chosen rates: the flexion-tuned claw class (as labelled) at 40 Hz, the six tactile types feeding the flexion side at 20 Hz | a standing fly's tibia is flexed and its feet touch the ground; no adult recording gives the rates | the body loop driving claw by angle (exists) and tactile by contact (to build) |
| 6a | 09-22 | the floor trimmed to campaniform + hair plates (+ claw) by `--drive TYPE:0` in the arms; the default in the code still drives all 580 | the engine agent holds `world/cord.py` | change the default once the edit lands; re-baseline |
| 6 | 09-16 | the standing floor (`floor_leg_proprio`, 580 cells at 15 Hz) drives every leg proprioceptor alike: 207 club and 61 hook cells that are silent in a motionless leg, and only 12 campaniform | there was no per-subtype map | `world/leg_senses.npz` (09-22): the floor on campaniform + hair plates + claw only; the body loop's load row on campaniform + untyped |
| 3 | 09-21 | the standing load as a tonic 15 Hz on the leg proprioceptors (`--leg-load-hz`) | the cord alone has no body to unload | the body loop (position + load) replaces it; on the body the load never lifts because the flexors never fire |
