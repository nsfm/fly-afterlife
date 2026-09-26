"""body_loop.py - the loop on six legs: the headless cord and the NeuroMechFly body in one process at 1 ms (§Q 4e stage 3).

the cord drives the body as experiments/body_six.py does (the type-name map to measured joint roles, the twitch kernel, force by
synapse size, the derived torque), and the body drives the cord's own leg sensory cells, per leg:
  knee angle    -> the femoral chordotonal organ's claw cells (SNpp50 extension-tuned, SNpp51 flexion-tuned; 0-100 Hz over 60 deg (E))
  knee velocity -> the hook cells (SNpp39 flexion / SNpp41 extension; 100 Hz at 300 deg/s (E))
  load          -> the leg's other proprioceptors (hair plates, campaniforms, the untyped): rate = load_hz x clip(F / F_stand), F the leg's
                   ground contact force from the body, F_stand = the body's weight / 6 (E; the campaniform brief says dF/dt bursts: next)
the standing tonus stand-in (docs/ASK.md, option a; off unless --slow-hz > 0): the 93 smallest leg motor neurons (under 178 input
synapses, the slow units by the size rule, which the file leaves without wiring) held at --slow-hz x clip(F / F_stand) on their leg: a
labelled gap in the map, with the load coming from the body. everything else is his.
arms: --loop off | position | load | position+load; --slow-hz for the stand-in; --stiffness 0.14 for the measured springs.

    uv run python experiments/body_loop.py --walk 100 --loop position+load --stiffness 0.14 --seconds 20 --out world/body/loop/posload
"""
import os, sys, json, argparse, time, numpy as np
sys.path.insert(0, "ref/flybrain/scripts"); sys.path.insert(0, "world"); sys.path.insert(0, "src")
from flysim import Params
from fastlif import FastFlyBrain, SYN_TAU_HELP, SYN_REV_HELP, SYN_REV_HOLD_HELP, PIC_HELP
from fly_afterlife.receptors import Registry, ReceptorClass, Scaled, Transducer, tonic_floor
from fly_afterlife.size import add_size_args, apply_size
import mujoco as mj
from flygym.utils.math import Rotation3D
from flygym.compose import NeuroMechFly, FlatGroundWorld, ActuatorType, KinematicPosePreset
from flygym.anatomy import JointPreset, ActuatedDOFPreset, Skeleton, AxisOrder
from flygym import Simulation

ap = argparse.ArgumentParser()
ap.add_argument("--log-x", default="", help="extra cell types logged at 1 ms into the cells file as x_ms / x_type / x_bodyId (09-23, the movement-senses read); off by default, no effect on the run")
ap.add_argument("--freeze-mn", type=float, default=0.0, help="hold every muscle activation (torque and grip) at its value at this many seconds, and stop feeding spikes into it (09-23, the control for the per-leg five-hertz bouts: the cord out of the loop); 0 = off")
ap.add_argument("--silence", default="", help="comma-separated types whose threshold is put out of reach (no effect on driven cells); as in world/cord.py")
ap.add_argument("--mn-poisson", default="", help="the review's control (09-23): feed the muscle map Poisson spike trains at each leg motor neuron's own mean rate taken from this run's .cells.npz (after its warm-up), instead of the cord's spikes; the cord still runs and is logged, the body never sees it. if the lifts survive, the body sets the rhythm")
ap.add_argument("--puppet", default="", help="THE PUPPET BASELINE (nate 09-23, TODO 4o; a labelled puppet, NEVER a result): tripod:F_HZ:DUTY. the muscle map ignores the cord (which still runs and is logged, as --mn-poisson) and is fed scripted Poisson spike trains on each leg's own mapped motor neurons: tripod groups lf rm lh / rf lm rh in antiphase at F_HZ, DUTY the stance fraction (phase 0..DUTY stance, then swing), from the warm-up's end (nothing before it); in swing the levators (levate +) and promotors (protract +) at --puppet-swing-hz, in stance the depressors (levate -), remotors (protract -) and tibia extensors (flex -) at --puppet-stance-hz, every spike through the same f_w, K, --mn-force and actuator clip as a cord spike. every printed line and the saved args carry PUPPET; '' = off. tripod2:F_HZ:DUTY:OFFSET (09-23, refined once against the KINEMATIC REPLAY, experiments/kin_replay.py): the same tripod groups (B at +0.5) with a per-segment phase offset inside the group, OFFSET = F/M/H in cycles (leg phase = t x F_HZ + group + offset), and the stance duty per leg, DUTY = one value, F/M/H, or lf/lm/lh/rf/rm/rh; within each leg's swing the tibia flexors (flex +) and the levators fire in the first 40 %% of swing, the protractors in the middle 60 %% (20-80 %%), and in stance the depressors, remotors and tibia extensors, as tripod")
ap.add_argument("--kin-drive", default="", help="KIN-DRIVE (nate 09-23; '' = off): the body is the fly's and the cord only listens. the joints are driven by position control from a recorded clip exactly as experiments/kin_replay.py drives them (the code is shared: experiments/kin_clip.py; CLIP = spotlight for flygym_demo's Spotlight clip, or a path to an .npz of its layout): the recording refit into our axis order, smoothed, looped with a --kin-blend-ms crossfade, per physics step torque = clip(--kin-kp x (target - angle), +-60); before --warmup the targets ramp from the settled pose to the first frame over 0.5 s and hold, the replay starts at --warmup. the senses are computed from that moving body every ms as always (--senses / --loop as given), the cord runs under its command (--walk / --dn-playback), and its motor spikes are logged and NEVER applied (as --mn-poisson decouples the body from the cord, in reverse). saved beside the usual arrays: target (deg per 10 ms, as kin_replay.py), kin_foot (per ms, per leg, the tarsus5 origin in the thorax's frame, mm), kin_swing (per ms, per leg, 1 = the imposed swing: the foot moving FORWARD relative to the thorax, its thorax-frame x velocity over a 9 ms centred mean > 0, runs under 10 ms absorbed; 0 before --warmup). every printed line and the saved args carry KIN-DRIVE")
ap.add_argument("--kin-kp", type=float, default=150.0, help="--kin-drive: the position gain (kin_replay.py's --kp)")
ap.add_argument("--kin-blend-ms", type=float, default=30.0, help="--kin-drive: the loop seam's crossfade (kin_replay.py's --blend-ms)")
ap.add_argument("--puppet-swing-hz", type=float, default=100.0, help="--puppet: the scripted rate per swing-set motor neuron during its leg's swing (a chosen number)")
ap.add_argument("--puppet-stance-hz", type=float, default=50.0, help="--puppet: the scripted rate per stance-set motor neuron during its leg's stance (a chosen number)")
ap.add_argument("--out", required=True); ap.add_argument("--seconds", type=float, default=20.0); ap.add_argument("--seed", type=int, default=11)
ap.add_argument("--wsyn-m", type=float, default=0.185); ap.add_argument("--noise", type=float, default=0.15)
ap.add_argument("--walk", type=float, default=100.0); ap.add_argument("--walk-dn", default="DNg100"); ap.add_argument("--std", default="off"); ap.add_argument("--mirror", default="off")
ap.add_argument("--leg-load-hz", type=float, default=15.0); ap.add_argument("--loop", default="position+load", help="off | position | load | position+load")
ap.add_argument("--claw-hz", type=float, default=100.0); ap.add_argument("--hook-hz", type=float, default=100.0); ap.add_argument("--hook-vel", type=float, default=300.0)
ap.add_argument("--slow-hz", type=float, default=0.0, help="the standing-tonus stand-in: the 93 smallest leg MNs held at this rate x their leg's load (0 = off)")
ap.add_argument("--slow-mv", type=float, default=0.0, help="the standing-tonus stand-in as an ADDED CURRENT (the review's F0 fix, 09-22): the stance muscles' motor neurons get a tonic current of this many mV x their leg's load on the engine's ext path, on top of every synapse the cord sends them (13.6 mV ~ 60 Hz alone). --slow-hz is the withdrawn form (it marked the cells driven and REPLACED the cord); kept for the record, do not use")
ap.add_argument("--claw-labels", default="50ext", help="which claw type is extension-tuned: 50ext (SNpp50, the E_table label) | 50flex (SNpp51 extension-tuned, the review's reading of the wiring: Lee 2025's rule); unsourced either way, so both are run")
ap.add_argument("--senses", default="v1", choices=["v1", "v2"], help="the body's senses: v1 (the runs of record: the whole 580-cell floor at --leg-load-hz, the load row on every leg proprioceptor that is not claw or hook, the claw from the knee's angle away from the model's neutral pose) | v2 (campaign item 6, 09-22; world/leg_senses.npz): the floor and each leg's load row on campaniform + untyped only; club / hook / unclassified chordotonal held at 0 under the floor (the hooks still by velocity); the claw from |femur-tibia angle - 90 deg| / 60 deg (Mamiya 2018: tonic in angle, silent near 90), the flexion side on the flexion-tuned class as --claw-labels names it; the hair plates from the thorax-coxa pitch angle (--hp-hz); the leg's tactile cells on foot contact (--tactile-frac, --tactile-hz). hair plates and claw / hook ride on --loop position, load and tactile on --loop load")
ap.add_argument("--hp-hz", type=float, default=30.0, help="--senses v2: the hair plates' rate at the coxa's joint limit, rising linearly from 0 at the coxa's neutral (thorax-coxa pitch; the limit is limit_joints' +-45 deg). UNSOURCED: a chosen number (life: 0 inside the working range, 20-60 Hz near the limits, Pratt 2026; the linear ramp over the whole half-range is ours)")
# the sense encodings (09-25, docs/PROPOSAL_SENSORY_PLAN.md (a); ledger 40): defaults bit for bit with the runs of record
ap.add_argument("--terrain", default="flat", help="the ground (09-25, ledger 41): flat (the runs of record) | blocks[:size:hmin:hmax:seed] (flygym's BlocksTerrainWorld on a 20 mm patch of its default grid: blocks of size mm, heights 0.1 + uniform(hmin, hmax); the default 1.3 mm blocks at 0.35) | gapped[:gap:block:depth] | mixed. a sense-blind rhythm walks on glass; the terrain asks the senses a question")
ap.add_argument("--hp-side", default="both", choices=["both", "split"], help="--senses v2: both = every hair plate type at one rate on either side of the coxa's neutral (the runs of record); split = SNpp45 (hp45) only on the protracted side (pitch under neutral) and SNpp52 + xx (hp52) only on the retracted side (Pratt 2026: a plate reports its own limit)")
ap.add_argument("--hp-thr", type=float, default=0.0, help="--senses v2: the hair plates silent inside this fraction of the half-range from neutral, rising linearly to --hp-hz at the limit beyond it (0 = from neutral, the runs of record)")
ap.add_argument("--untyped-enc", default="load", choices=["load", "unload", "off"], help="--senses v2: the untyped leg proprioceptors (SNppxx): load = in the load row with the campaniforms (the runs of record); unload = their own row at --leg-load-hz x clip(-dF/dt x 50 ms / F_stand, 0, 2), firing as the leg unloads (Harris 2022's unloading subgroup, unidentifiable in the file); off = not driven")
ap.add_argument("--contact", default="raw", choices=["raw", "hyst"], help="--senses v2: how touch and the unloading row see the foot's contact (09-25, REVIEW_SENSES_PHYSICS R2): raw = the per-ms force over 0.05 uN (the runs of record: 94-177 flips a second per leg while he stands); hyst = a contact state that turns on above --contact-on uN and off after --contact-off-ms ms at or below 0.05 (one touchdown per step on the saved arrays); the unloading row fires only while the state is on")
ap.add_argument("--contact-on", type=float, default=0.5); ap.add_argument("--contact-off-ms", type=int, default=10)
ap.add_argument("--sense-gain", default="", help="ROW[:PAIR]:G,... multiply a sense row's rate (ROW in claw_e claw_f hook_f hook_e hp hp45 hp52 load untyped tact; PAIR f / m / h, all pairs if omitted)")
ap.add_argument("--sense-delay", type=int, default=0, help="every sense row's rate delivered from this many ms ago (Karashchuk 2025: 5-15 ms in life; 0 = none, the runs of record)")
ap.add_argument("--sense-tonic", default="", help="a json of {row_leg: Hz}: those rows held at those rates whatever the body does (the tonic-senses control; review_senses_phase.py --tonic writes it)")
ap.add_argument("--tactile-frac", type=float, default=0.25, help="--senses v2: the fraction of each leg's tactile cells driven while its foot is on the ground (a fixed random subset, seeded by --seed; the map cannot tell tarsal bristles from the rest). UNSOURCED: a chosen number")
ap.add_argument("--tactile-hz", type=float, default=20.0, help="--senses v2: the tactile rate while the foot's contact force is over the pads' threshold (0.05 uN, as pad_on), 5x for the first 30 ms after touchdown (the onset burst), 0 off the ground. UNSOURCED: chosen rates (Corfas & Dudai 1990 give an onset burst and a plateau for bristles, no adult leg bristle has a recorded rate under walking contact)")
ap.add_argument("--slow-set", default="size", help="which cells the standing-tonus stand-in holds: stance_all (every motor neuron of the stance muscles regardless of size: the load-scaled tonus of docs/ASK.md (a), a stand-in for the slow-unit reflex on cells the size rule calls fast, labelled) | size (the 93 smallest leg MNs: measured to be the accessory flexors, a flexion tonus) | extensor (the stance muscles' motor neurons below the median input size, per leg: sternotrochanter, trochanter extensor, tibia extensor, pleural remotor, sternal posterior rotator; the standing tonus as life has it, on the slow members of the anti-gravity muscles (E))")
ap.add_argument("--load-deriv", type=float, default=0.0, help="a rate-sensitive term on the load signal (the campaniform brief, Szczecinski 2021: campaniforms report dF/dt as well as F): the load rows and the stance tonus get clip(F/F_stand + G x dF/dt x 50 ms / F_stand, 0, 2), so unloading a leg cuts its stance drive before the load is gone and loading it adds; 0 = off (E)")
ap.add_argument("--cocon", type=float, default=0.0, help="co-contraction: the swing muscles' motor neurons (trochanter flexors, tibia flexors, promotors, anterior rotators) held at this fraction of the stance tonus rate x load, so each joint is stiff mid-range instead of driven to its limit (standing in life is co-contraction; nate 09-22: the front legs are struts); 0 = extensors only")
ap.add_argument("--adhesion", default="ltm", help="how the feet grip: ltm (the long tendon muscles' motor neurons, the honest hookup; unwired in this file, so never on) | swing (as contact, and the leg's own levators release the pad: --adhesion-release; 09-25) | contact (a labelled stand-in for the pulvilli's passive adhesion: a loaded foot sticks, an unloaded one releases; Ramdya lab convention: adhesion during stance) | off")
ap.add_argument("--adhesion-release", type=float, default=0.5, help="--adhesion swing (09-25, nate: 'lots of sliding... though maybe it would be like a glue trap if he has no way to unstick himself'): a loaded foot sticks (as contact) and its leg's own levators release it: the pad is off while the leg's trochanter levator spikes, low-passed at --adhesion-tau ms, exceed this many per ms; the swing command unsticks the foot, so the grip can be a fly's (several body weights) without a glue trap")
ap.add_argument("--adhesion-tau", type=float, default=20.0)
ap.add_argument("--adhesion-gain", type=float, default=1.0, help="adhesion force per foot in the model's uN (flygym's default actuator gain 1; a fly's pads hold several body weights)")
ap.add_argument("--dn-playback", default="", help="drive the cord's descending neurons with the brain's own descending output as a recording: a whole-fly run's <run>.cells.npz with every DN type logged per chunk (100 ms); each DN cell in the cord is held at its own measured rate in that chunk, chunk by chunk (the headless preparation with the real channels; nate 09-22: not a head, a recording of one). replaces --walk / --walk-dn")
ap.add_argument("--playback-start", type=float, default=2.0, help="seconds into the recording to start (after its warm-up)")
ap.add_argument("--edge-scale", default="", help="as in world/cord.py: TYPES:FACTOR, the synapses among the named types scaled (the published rhythm loop DNg100,IN17A001,INXXX466,IN16B036:3 rings at 25 Hz under the 400 Hz dose)")
ap.add_argument("--drive", default="", help="as in world/cord.py: TYPE:HZ,TYPE:HZ, named types held at a rate; rows after the floor and the body's senses, so they override on those cells; the driven cells' membranes are gated (driven); printed. a labelled diagnostic (09-23, campaign item 7: the commissurals AN19B009 / IN19B005 driven beyond the command)")
ap.add_argument("--cell-delay", default="", help="as in world/cord.py: TYPES:MS, a per-cell conduction delay on the named cells (the ring slows from 25 Hz to 10 with 12 ms on the loop's three cells)")
ap.add_argument("--syn-tau", default="", help="as in world/cord.py: " + SYN_TAU_HELP)
ap.add_argument("--syn-rev", default="", help="as in world/cord.py: " + SYN_REV_HELP)
ap.add_argument("--syn-rev-hold", default="ach", help="as in world/cord.py: " + SYN_REV_HOLD_HELP)
ap.add_argument("--pic", default="", help="as in world/cord.py: " + PIC_HELP)
ap.add_argument("--log-v", default="", help="as in world/cord.py: comma-separated types whose mean membrane (mV re rest) is logged per ms as v_ms / v_types in <out>.cells.npz; off by default")
ap.add_argument("--graded", default="", help="graded (non-spiking) units as in world/cord.py: PREFIXES:GAIN[:V1] or random:N:GAIN")
add_size_args(ap)   # --size-gain --size-thr --size-noise --size-clip --size-from, as in world/cord.py (src/fly_afterlife/size.py, one block for both)
ap.add_argument("--slow-init", type=float, default=0.0, help="set him down standing: for this many seconds after the warm-up the load term is clamped to at least standing (F_stand) on every leg, so the load reflex and the stand-in start engaged; then the body's own load. an initial condition, labelled (0 = off)")
STIFF_SOURCED = 2e-8 / 1e-9   # 2e-8 N.m/rad in the model's torque unit (g.mm^2/s^2 = 1e-3 kg x 1e-6 m^2 / s^2 = 1e-9 N.m = nN.m): 20 nN.m/rad
def _stiffness(x): return STIFF_SOURCED if x == "sourced" else float(x)
ap.add_argument("--gain", type=float, default=42.0); ap.add_argument("--sat", type=float, default=10.0); ap.add_argument("--alpha", type=float, default=1.2)
ap.add_argument("--stiffness", type=_stiffness, default=None, help="the joints' passive spring in nN.m/rad (the model's unit: g.mm^2/s^2 = nN.m). default None = flygym's 10, the number every clip of record ran on (it does not hold NeuroMechFly's neutral pose: he sinks onto his hind coxae, docs/REVIEW_PHYSICS.md P2). 'sourced' = 20: leg_biomech.md B5 (Wang et al. 2025 bioRxiv 2025.04.29.651225, the T1 femur-tibia, the smaller reading of their ambiguous unit, uncertain to ~50x) gives 2 x 10^-8 N.m/rad; 1 nN.m = 10^-9 N.m, so 2e-8 N.m/rad = 2e-8 / 1e-9 = 20 nN.m/rad = 20 model units. on this body 20 stands him on his feet with no muscle (the review's sweep), against the paper's headline that passive force cannot (P3); so 'sourced' is the printed number, not a check of it. 0.14 = 10 / 70 is derived (E), not measured")
ap.add_argument("--load-from", default="leg", choices=["leg", "tarsi"], help="the per-leg force the load rows, the tactile rows and the pads read (09-23, docs/REVIEW_PHYSICS.md P1): leg (the runs of record: flygym's per-leg contact sensor, the whole leg's subtree from the coxa down, a vector norm with friction, so a coxa on the floor reads as a loaded foot) | tarsi (the vertical ground reaction on tarsus1-5 only, summed per leg; tarsus5 carries the claw and pad, the model has no pretarsus segment). either way net of the pad's pull; leg_force in the .npz stays the leg sensor's")
ap.add_argument("--hind-map", default="v1", choices=["v1", "v2"], help="the hind legs' motor-neuron-to-DOF table (09-23, the review's P4 / P5): v1 (the runs of record: the front leg's type map on the measured roles; the hind 'protract' role is coxa yaw, the hind coxa pitch gets no cord torque; MNhl01/02/29/59/60/62/64/87/88 unmapped) | v2: the hind 'protract' role (every promotor / remotor / rotator class) moves to the hind coxa PITCH, sign by its measured fore-aft action (results/body_dof_signs.json: + pitch moves the foot 0.367 mm back and 0.505 mm up per unit, so protraction = - pitch, which also presses the foot down), and the unnamed hind cells get leg_biomech.md A2's recommended action: MNhl62 promotor (high), MNhl29 remotor (high), MNhl01 / MNhl02 trochanter depressors (medium-high), MNhl60 / MNhl64 tarsus depressors (low, (E)); MNhl59 (low: anterior rotator by cos 0.36 only), MNhl87 / 88 (none), Tergotr. and Fe reductor stay unmapped, as A2 says. the adductor stays on coxa yaw. printed at startup")
ap.add_argument("--start-pose", default="neutral", choices=["neutral", "feet"], help="where the run starts (09-23, the review's P2): neutral (the runs of record: spawned in NeuroMechFly's neutral pose, which is not a six-foot stance: the hind feet lowest, the middle 0.155 mm and the front ~0.30 mm up; he falls and settles during the warm-up with the cord already driving) | feet: before the warm-up, 0.5 s of physics under gravity on the arm's own springs with no muscle and no pad, then the run starts from that settled pose. (lowering the spawn cannot put six feet down: the neutral feet are not level)")
ap.add_argument("--mn-force", default="uniform", choices=["uniform", "azevedo"], help="force per spike by motor neuron class (09-23; docs/physiology/force_per_spike.md): uniform (the runs of record: every mapped MN's spike scaled by the size proxy f_w = (S / S_max of its leg-role group)^--alpha) | azevedo (Azevedo et al. 2020 eLife 9:e56754, fig 4, the female front-leg tibia flexor: ~10 / ~1 / 0.013 uN per spike for fast / intermediate / slow, so 1 : 0.1 : 0.0013 with fast at today's --gain; the class from the input-synapse third of the 'Ti flexor MN' pool, the same thirds as --pic smallflex and the graded size CSV, small = slow; the measured factor REPLACES f_w on those cells; every other mapped MN keeps f_w x 1.0, a stated default, counted at startup). the slow class's own slow kinetics (no twitch, force still rising at 500 ms) are not modelled here: same kernel, measured gain (--twitch azevedo gives them their own)")
ap.add_argument("--twitch", default="uniform", choices=["uniform", "azevedo"], help="the muscle's time course per spike by motor neuron class (09-23; docs/physiology/force_per_spike.md): uniform (the runs of record: every motor neuron's spike adds the one twitch kernel, K = e^-t/20 - e^-t/7, peak 1, 120 ms) | azevedo: the slow class gets the slow unit's time course (Azevedo 2020 fig 4C: no resolvable twitch, force still rising at 500 ms), a first-order low-pass of its spike train with tau --slow-tau; the intermediate and fast classes keep the sourced twitch (fast and intermediate share it, fig 4A/B). NORMALISATION: a slow spike's force-time integral = the cell's per-spike factor (under --mn-force azevedo the class's 0.0013; under uniform its f_w) x the twitch's integral (sum K = 35.05 ms of peak), so the mean force at a given rate is today's and only its time course changes: a slow cell at 30 Hz gives a smooth, small, sustained pull instead of a train of 20 ms twitches. which cells are slow: the --mn-force azevedo rule (the small input-synapse third of the 'Ti flexor MN' pool, pooled over the cord); every pool without a class keeps the twitch, counted at startup. built as one low-pass state per DOF, updated per ms (exact by linearity: every slow cell shares tau), no per-spike cost")
ap.add_argument("--slow-tau", type=float, default=300.0, help="--twitch azevedo: the slow unit's low-pass time constant in ms (E; bracketed 200-500 from fig 4C: force not peaked at 500 ms, release ~100 ms; force_per_spike.md section 1)")
ap.add_argument("--muscles", default="torque", choices=["torque", "hill"], help="the muscle model (09-23, ledger row 27): torque (the runs of record: every mapped motor neuron's spike adds f_w x the twitch kernel K / --sat to its joint, x --gain nN.m per unit, clipped at +-60 on a MOTOR actuator per DOF) | hill: FlyMimic's Hill-type muscles (Ozdil et al. 2026, vendored in flygym 2.1, which ships them for the LEFT FRONT LEG ONLY) transplanted onto all six legs of this body by the rule in experiments/hill_legs.py (E1-E6: one joint transmission per muscle on the torque path's DOF for its pool, FlyMimic's moment arm about the matching front-leg hinge, its length at our neutral = its length in FlyMimic's default pose, the front leg's parameters on every leg); each mapped spike adds f_w x K / --sat (the same increment and --mn-force classes as the torque path) to its muscles' EXCITATION, clipped to FlyMimic's ctrlrange [1e-4, 1], and MuJoCo's muscle dynamics with FlyMimic's tau_act 0.1 ms / tau_deact 0.4 ms make the activation; force = F_max x FL x FV x activation + passive, from the model. pools with no FlyMimic muscle (the tarsal levators / depressors) stay on the torque kernel; the grip is unchanged. not with --kin-drive or --twitch azevedo")
ap.add_argument("--hill-drive", default="spike", choices=["spike", "twitch"], help="--muscles hill: how a motor neuron's spike becomes its muscles' excitation (the MuJoCo muscle's control u; FlyMimic's first-order dynamics, tau_act 0.1 ms / tau_deact 0.4 ms, make the activation from it): spike (the model's own dynamics carry the spike: each spike adds f_w x sum(K) / --sat, the twitch's activation-time integral (3.5 ms at f_w 1), to u for the 1-ms control step it falls in, u clipped to [1e-4, 1], so a fast spike saturates the muscle for 1 ms and keeps 0.29 of the twitch's integral; no kernel) | twitch (the torque path's time course kept: u = the summed twitch kernel K (Azevedo 2020: 7 / 20 ms), f_w x K / --sat per spike, clipped; FlyMimic's dynamics then follow it within a physics step; leg_replay.py's form)")
ap.add_argument("--hill-force-scale", type=float, default=1.0, help="--muscles hill: ONE multiplier on every Hill muscle's peak isometric force F_max (and so on its passive force, which MuJoCo's muscle takes as a fraction fpmax of F_max); 1.0 = FlyMimic as fitted (default). a CHOICE, labelled, inside the span between two sources that disagree (ledger row 27; nate: 'disagreement in the literature leaves room for us to play'). the arithmetic, at the tibia flexor (the one joint Azevedo measured): FlyMimic's LFTibia_flex F_max 68.1 uN x its moment arm about the tibia hinge 15.2 um = 1.04 nN.m at full activation, optimal length, isometric (a tip force of 1.04 nN.m / 417 um = 2.5 uN). Azevedo et al. 2020 (eLife 9:e56754) measured force at the tibia tip on a probe, lever 417 +- 7 um: one FAST spike ~10 uN x 417 um = 4.2 nN.m (the twitch's peak, ~21 ms after the spike); the whole joint at most ~90-100 uN x 417 um = 38-42 nN.m (fig 1F, all units). the torque path's --gain 42 is that whole-joint number: a spike at f_w 1 adds K / --sat 10 = 0.1 of it at the kernel's peak, 4.2 nN.m per fast spike, ten of them summed reach 42. so FlyMimic vs Azevedo is x4 per fast spike and x36-40 maximum to maximum; FlyMimic's full activation is its tetanus, so the like-for-like span is 1 to ~40 (4 = one real fast spike's peak on the whole FlyMimic flexor). in --hill-drive twitch a fast spike's excitation peaks at 0.1, so a scale of 40 gives the torque path's 4.2 nN.m per spike (less force-length / velocity); in --hill-drive spike a fast spike saturates the muscle for ~1 ms, an impulse of ~1.4 x 1.04 x scale nN.m.ms against the twitch's 4.2 x 35 = 147")
ap.add_argument("--hill-arm", default="hinge", choices=["hinge", "norm"], help="--muscles hill: the moment-arm rule (E1, experiments/hill_legs.py): hinge = |d length / d angle| of FlyMimic's tendon about the front leg's hinge for the role (coxa pitch, coxa roll, trochanter pitch, tibia pitch) | norm = the norm over the joint's hinges (the muscle's whole leverage at the joint), for the middle and hind legs whose coxa axes are not the front leg's")
ap.add_argument("--tethered", action="store_true", help="the tethered preparation (nate, 09-22: propped up): the thorax fixed in space, the legs free, no floor and no load; the position loop still closes"); ap.add_argument("--gravity", type=float, default=1.0, help="scale on gravity (0.1 = a tenth of his weight; a graded prop-up, diagnostic)")
ap.add_argument("--walk-ramp", type=float, default=0.0, help="the command rises linearly over this many seconds after the warm-up instead of stepping on in one ms (nate 09-22: the fling at the 2 s mark; a walking bout's descending drive ramps in life, Aymanns 2022, Sapkal 2024 ramped their light)");
ap.add_argument("--warmup", type=float, default=2.0); ap.add_argument("--no-video", action="store_true"); ap.add_argument("--fps", type=int, default=25); ap.add_argument("--playback-speed", type=float, default=1.0, help="native slow motion (09-23, nate): the renderer samples a frame every (1 / fps) x playback_speed of simulated time, so 0.25 at 30 fps is a frame every 8.3 ms and the clip plays at a quarter speed; 1.0 = real time (the default)")
args = ap.parse_args()
SENSE_ROWS = {"claw_e", "claw_f", "hook_f", "hook_e", "hp", "hp45", "hp52", "load", "untyped", "tact"}
SENSE_GAIN = [((sp.split(":")[0], sp.split(":")[1] if len(sp.split(":")) == 3 else None), float(sp.split(":")[-1])) for sp in args.sense_gain.split(",") if sp]
SENSE_TONIC = __import__("json").load(open(args.sense_tonic)) if args.sense_tonic else {}
SENSE_BUF = []; SENSE_POST = bool(SENSE_GAIN or args.sense_delay > 0 or SENSE_TONIC); t0 = time.time(); use_pos = "position" in args.loop; use_load = "load" in args.loop
if args.puppet:   # (TODO 4o) the puppet must be impossible to mistake for a result: every printed line carries PUPPET, and the saved args say so
    import builtins; _bprint = builtins.print
    def _pprint(*a, **k):
        s = (k.get("sep") if k.get("sep") is not None else " ").join(str(x) for x in a)
        _bprint("\n".join("PUPPET | " + ln for ln in s.split("\n")), **{kk: vv for kk, vv in k.items() if kk != "sep"})
    builtins.print = _pprint
    _pk = args.puppet.split(":")[0]; assert _pk in ("tripod", "tripod2"), "--puppet: tripod:F_HZ:DUTY or tripod2:F_HZ:DUTY:OFFSET"
    if _pk == "tripod":
        _pk, _pf, _pd = args.puppet.split(":"); PUP_F = float(_pf); PUP_DUTY = float(_pd)
        args.PUPPET = f"PUPPET: a scripted tripod at {PUP_F:g} Hz, duty {PUP_DUTY:g}, swing {args.puppet_swing_hz:g} Hz / stance {args.puppet_stance_hz:g} Hz per MN; the cord does NOT drive the body; not a result"
    else:   # (09-23) tripod2: per-leg duty, per-segment offset, the swing split flexors + levators (first 40 %) / protractors (middle 60 %)
        _pk, _pf, _pd, _po = args.puppet.split(":"); PUP_F = float(_pf); _dv = [float(x) for x in _pd.split("/")]; _ov = [float(x) for x in _po.split("/")]
        assert len(_dv) in (1, 3, 6) and len(_ov) == 3, "tripod2:F_HZ:DUTY:OFFSET, DUTY one value, F/M/H or six legs, OFFSET F/M/H"
        PUP_DUTY6 = np.array(_dv * 6 if len(_dv) == 1 else _dv * 2 if len(_dv) == 3 else _dv); PUP_OFF3 = dict(zip("fmh", _ov)); PUP_DUTY = float(PUP_DUTY6.mean())
        args.PUPPET = (f"PUPPET: a scripted tripod2 at {PUP_F:g} Hz, stance duty lf lm lh rf rm rh {'/'.join(f'{x:g}' for x in PUP_DUTY6)}, segment offsets F/M/H {_po} cycles, swing = flexors + levators 0-40 % then protractors 20-80 %, "
                       f"swing {args.puppet_swing_hz:g} Hz / stance {args.puppet_stance_hz:g} Hz per MN; the cord does NOT drive the body; not a result")
    print(args.PUPPET)
if args.kin_drive:   # (09-23, nate) KIN-DRIVE: the body moved by a real fly's recorded angles, the cord listening; impossible to mistake for the cord's own output
    assert not (args.puppet or args.mn_poisson or args.freeze_mn > 0 or args.tethered), "--kin-drive excludes --puppet / --mn-poisson / --freeze-mn / --tethered"
    import builtins; _bprint = builtins.print
    def _kprint(*a, **k):
        s = (k.get("sep") if k.get("sep") is not None else " ").join(str(x) for x in a)
        _bprint("\n".join("KIN-DRIVE | " + ln for ln in s.split("\n")), **{kk: vv for kk, vv in k.items() if kk != "sep"})
    builtins.print = _kprint
    args.KIN_DRIVE = (f"KIN-DRIVE: the body's joints driven by position control (kp {args.kin_kp:g}, clip 60) from the recorded clip '{args.kin_drive}' as kin_replay.py drives them; "
                      f"the senses from that moving body; the cord under its command, its motor output logged and NOT applied; the body is the fly's, the cord only listens")
    print(args.KIN_DRIVE)

# ---- the cord
M = FastFlyBrain("brain_cord.npz", seed=args.seed, params=Params(mv_per_synapse=args.wsyn_m, noise=args.noise)); M.integrate = "exact"
mty = M.type.astype(str); mns = M.side.astype(str); mbid = M.bodyId; pos = {int(b): i for i, b in enumerate(mbid)}
if args.mirror != "off":
    from fly_afterlife.wiring import mirror_normalise; print("mirror:", mirror_normalise(M, scope=args.mirror))
if args.std != "off":
    _mask = np.ones(M.N, bool) if args.std == "all" else (mty == "DNg33") if args.std == "pair" else np.isin(mty, args.std.split(",")); M._std_mask = _mask; M._std_x = np.ones(M.N, np.float32); M.std_on = True
if args.syn_tau: print(M.set_syn_tau(args.syn_tau))   # (09-22, campaign item 2)
if args.syn_rev: print(M.set_syn_rev(args.syn_rev, args.syn_rev_hold))   # (09-22, campaign item 2b; after --syn-tau)
if args.pic: print(M.set_pic(args.pic))   # (09-23, campaign item 4) the persistent inward current on named cells; the set is read from the brain file
if args.cell_delay:
    _dt_, _dms = args.cell_delay.rsplit(":", 1); _dsteps = max(1, int(round(float(_dms) / M.p.dt))); _base = max(1, int(round(M.p.syn_delay_ms / M.p.dt)))
    M._cell_delay = np.full(M.N, _base, np.int64); M._cell_delay[np.isin(mty, _dt_.split(","))] = _dsteps; M._dly_max = int(M._cell_delay.max()); M.delay_on = True; print(f"cell delay: {_dt_} at {_dms} ms")
if args.edge_scale:
    _et, _ef = args.edge_scale.rsplit(":", 1); _em = np.isin(mty, _et.split(",")); _src = np.repeat(np.arange(M.N), np.diff(M._out_ptr)); _sel = _em[_src] & _em[M._out_tgt]
    M._out_w[_sel] *= np.float32(float(_ef)); print(f"edge scale: {int(_sel.sum())} synapses among {_et} x {_ef}")
if args.graded:
    parts = args.graded.split(":")
    if parts[0] == "random": n_ = int(parts[1]); g_ = float(parts[2]); rng_ = np.random.default_rng(args.seed + 7); cand = np.flatnonzero(np.char.startswith(mty, "IN")); gc = np.sort(rng_.choice(cand, n_, replace=False)); label = f"random {n_}"
    else: pref = parts[0].split(","); g_ = float(parts[1]); gc = np.flatnonzero(np.any([np.char.startswith(mty, p_) for p_ in pref], axis=0)); label = ",".join(pref)
    v1 = float(parts[-1]) if len(parts) > (3 if parts[0] == "random" else 2) else float(M.p.v_thresh)
    M.graded_on = True; M._graded_cells = gc.astype(np.int64); M.graded_gain = g_; M.graded_v0 = 0.0; M.graded_v1 = v1; M._graded_idx = np.zeros(0, np.int64); M._graded_scale = np.zeros(0, np.float32); M.v_th[gc] = np.float32(1e6)
    print(f"graded units: {len(gc)} cells ({label}), gain {g_} per ms at v = {v1} mV")
REG = Registry(); PB = None
if args.dn_playback:
    _C = np.load(args.dn_playback.replace(".npz", "") + ".cells.npz", allow_pickle=True); _cnt = _C["counts"].astype(np.float32) * 10.0   # Hz per cell per 100 ms chunk
    _idx = np.array([pos.get(int(b_), -1) for b_ in _C["bodyId"]]); _ok = _idx >= 0; PB = dict(cells=_idx[_ok], hz=_cnt[:, _ok], n=_cnt.shape[0]); WALK = PB["cells"]
    class Playback(Transducer):
        def __init__(self): self.source = "the brain's descending output, recorded from the whole fly (a recording, not a head)"
        def step(self, stim, t, dt): return stim
    REG.add(ReceptorClass("dn_playback", PB["cells"], Playback(), lambda st: st["dn_hz"]))
    print(f"descending playback: {len(PB['cells'])} of {len(_idx)} logged DN cells found in the cord; {PB['n'] / 10:.0f} s recorded; mean rate {_cnt[:, _ok].mean():.1f} Hz per cell")
else:
    _wd = args.walk_dn.split(","); WALK = np.flatnonzero(np.isin(mty, _wd) & (M.sc.astype(str) == "descending_neuron")) if args.walk > 0 else np.zeros(0, np.int64)
    if len(WALK): REG.add(ReceptorClass("walk", WALK, Scaled(args.walk), lambda st: st["walk_gain"]))
_fl = tonic_floor(M, REG)
for rc in _fl:
    if rc.name == "floor_leg_proprio": rc.transducer.hz = args.leg_load_hz
wb = np.load("brain_whole.npz", allow_pickle=True); wbid = wb["bodyId"]; legs = np.load("world/legs.npz"); lm = np.load("world/legmn.npz")
LEG6 = ["lf", "lm", "lh", "rf", "rm", "rh"]; SENS = {"lf": "L1", "lm": "L2", "lh": "L3", "rf": "R1", "rm": "R2", "rh": "R3"}
class Rate(Transducer):
    def __init__(self, key, source="body_loop: a rate from the body (E)"): self.key = key; self.source = source
    def step(self, stim, t, dt): return float(stim)
sens = {}
if args.senses == "v1":   # the runs of record, unchanged
  for leg in LEG6:
    cells = np.array([pos[int(wbid[i])] for i in legs[SENS[leg]] if int(wbid[i]) in pos], np.int64)
    of = lambda types: cells[np.isin(mty[cells], types)]
    sens[leg] = dict(claw_e=of(["SNpp50"]), claw_f=of(["SNpp51"]), hook_f=of(["SNpp39"]), hook_e=of(["SNpp41"]), load=cells[~np.isin(mty[cells], ["SNpp50", "SNpp51", "SNpp39", "SNpp41"])])
    if use_pos:
        for k in ("claw_e", "claw_f", "hook_f", "hook_e"):
            if len(sens[leg][k]): REG.add(ReceptorClass(f"{k}_{leg}", sens[leg][k], Rate(k), (lambda kk: (lambda st: st[kk]))(f"{k}_{leg}")))
    if use_load and len(sens[leg]["load"]): REG.add(ReceptorClass(f"load_{leg}", sens[leg]["load"], Rate("load"), (lambda kk: (lambda st: st[kk]))(f"load_{leg}")))
  print("sensory cells per leg:", {l: {k: len(v) for k, v in sens[l].items()} for l in LEG6})
else:   # --senses v2 (campaign item 6, 09-22): every row from world/leg_senses.npz by bodyId, every chosen rate labelled
    from fly_afterlife.receptors import Hold
    from fly_afterlife.leg_senses import leg_cells, union, counts
    LS = leg_cells(mbid); U = "(campaign item 6, 09-22; rate unsourced)"
    # (09-25, REVIEW_SENSES_PHYSICS R1) --untyped-enc off / unload take the untyped cells out of the floor as well, or the floor keeps them at 15 Hz tonic
    _cs = union(LS, ("campaniform", "untyped") if args.untyped_enc == "load" else ("campaniform",)); _quiet = union(LS, ("club", "hook_39", "hook_41", "co_unclassified"))
    for rc in _fl:
        if rc.name == "floor_leg_proprio":
            _old = rc.cells; rc.cells = _cs; rc.transducer.source = rc.source = f"the standing floor on the leg's campaniform + untyped cells only (leg_senses.npz; {len(np.intersect1d(_cs, _old))} of them in the old 580) at --leg-load-hz {U}"
    REG.classes.insert(len(_fl), ReceptorClass("floor_leg_quiet", _quiet, Hold(0.0, source="club / hook / unclassified chordotonal held at 0 under the floor: silent in a motionless leg (the hooks' velocity rows below override) (campaign item 6, 09-22)"), lambda st: True))
    for leg in LEG6:
        sens[leg] = dict(claw_e=LS[leg]["claw_50"], claw_f=LS[leg]["claw_51"], hook_f=LS[leg]["hook_39"], hook_e=LS[leg]["hook_41"])
        if args.hp_side == "split": sens[leg]["hp45"] = LS[leg]["hair_plate_45"]; sens[leg]["hp52"] = np.union1d(LS[leg]["hair_plate_52"], LS[leg]["hair_plate_xx"]).astype(np.int64)
        else: sens[leg]["hp"] = LS[leg]["hair_plate"]
        if args.untyped_enc == "load": sens[leg]["load"] = np.union1d(LS[leg]["campaniform"], LS[leg]["untyped"]).astype(np.int64)
        else: sens[leg]["load"] = LS[leg]["campaniform"]; sens[leg]["untyped"] = LS[leg]["untyped"]
        _t = LS[leg]["tactile"]; _n = int(round(args.tactile_frac * len(_t)))
        sens[leg]["tact"] = np.sort(np.random.default_rng([args.seed, 6, LEG6.index(leg)]).choice(_t, _n, replace=False)).astype(np.int64) if _n else np.zeros(0, np.int64)
        SRC = dict(claw_e=f"SNpp50: --claw-hz x |femur-tibia - 90 deg| / 60 deg on the side --claw-labels gives it (null at 90: Mamiya 2018) {U}", claw_f=f"SNpp51: as SNpp50, the other side of 90 deg {U}",
                   hook_f=f"SNpp39: flexion velocity, --hook-hz at --hook-vel {U}", hook_e=f"SNpp41: extension velocity, --hook-hz at --hook-vel {U}",
                   hp=f"hair plates 45 + 52 + xx: --hp-hz x |coxa pitch - neutral| / (limit - neutral) {U}", load=f"campaniform{' + untyped' if args.untyped_enc == 'load' else ''}: --leg-load-hz x load (F / F_stand) {U}",
                   hp45=f"SNpp45: --hp-hz x (neutral - coxa pitch) / (neutral - limit) on the protracted side only, --hp-thr {args.hp_thr} (Pratt 2026; 09-25)", hp52=f"SNpp52 + xx: the same on the retracted side only (09-25)",
                   untyped=f"SNppxx: --leg-load-hz x clip(-dF/dt x 50 ms / F_stand, 0, 2), firing as the leg unloads (Harris 2022; 09-25)",
                   tact=f"tactile, a seeded {args.tactile_frac} of the leg's cells: --tactile-hz on contact, x5 for the first 30 ms {U}")
        for k in (("claw_e", "claw_f", "hook_f", "hook_e") + (("hp45", "hp52") if args.hp_side == "split" else ("hp",)) if use_pos else ()) + (("load", "tact") + (("untyped",) if args.untyped_enc == "unload" else ()) if use_load else ()):
            if len(sens[leg][k]): REG.add(ReceptorClass(f"{k}_{leg}", sens[leg][k], Rate(k, SRC[k]), (lambda kk: (lambda st: st[kk]))(f"{k}_{leg}")))
    print("--senses v2: the leg map (world/leg_senses.npz) per leg:\n" + counts(LS, ("tactile", "claw_50", "claw_51", "hook_39", "hook_41", "club", "co_unclassified", "hair_plate", "campaniform", "untyped")))
    print("--senses v2: the rows per leg:\n" + "\n".join(f"  {k:6s} " + " ".join(f"{l} {len(sens[l][k]):4d}" for l in LEG6) for k in sens["lf"]) + f"\n  floor_leg_proprio {len(_cs)} cells (was {len(_old)}), floor_leg_quiet {len(_quiet)} cells at 0")
    print(REG.table())
# the leg motor neurons, their legs, the small (slow) quarter
legof = {}
for g, L in (("fl", "f"), ("ml", "m"), ("hl", "h")):
    for s in "LR":
        for i in lm[f"{g}_{s}"]:
            if int(wbid[i]) in pos: legof[pos[int(wbid[i])]] = s.lower() + L
LEGMN = np.array(sorted(legof)); insyn = np.bincount(M._out_tgt, weights=np.abs(M._out_w), minlength=M.N) / M.p.mv_per_synapse
q25 = np.quantile(insyn[LEGMN], 0.25); SLOW = LEGMN[insyn[LEGMN] < q25]
if args.slow_set == "stance_all":
    STANCE = ("Sternotrochanter MN", "Tr extensor MN", "Ti extensor MN", "Pleural remotor/abductor MN", "Sternal posterior rotator MN"); SLOW = np.array([j for j in LEGMN if mty[j] in STANCE], np.int64)
if args.slow_set == "extensor":
    STANCE = ("Sternotrochanter MN", "Tr extensor MN", "Ti extensor MN", "Pleural remotor/abductor MN", "Sternal posterior rotator MN"); q50 = np.quantile(insyn[LEGMN], 0.5)
    SLOW = np.array([j for j in LEGMN if mty[j] in STANCE and insyn[j] < q50], np.int64)
if args.slow_hz > 0:
    for leg in LEG6:
        cells = np.array([j for j in SLOW if legof[j] == leg], np.int64)
        if len(cells): REG.add(ReceptorClass(f"slow_{leg}", cells, Rate("slow"), (lambda kk: (lambda st: st[kk]))(f"slow_{leg}"), source="the standing-tonus stand-in (docs/ASK.md a): slow units held at a load-scaled rate; labelled"))
    print(f"standing-tonus stand-in ({args.slow_set}): {len(SLOW)} leg MNs at {args.slow_hz} Hz x load; types {sorted(set(mty[SLOW]))}")
    if args.cocon > 0 and args.slow_mv == 0:
        SWING = ("Tr flexor MN", "Acc. tr flexor MN", "Ti flexor MN", "Acc. ti flexor MN", "Tergopleural/Pleural promotor MN", "Sternal anterior rotator MN")
        for leg in LEG6:
            cells = np.array([j for j in LEGMN if mty[j] in SWING and legof[j] == leg], np.int64)
            if len(cells): REG.add(ReceptorClass(f"cocon_{leg}", cells, Rate("cocon"), (lambda kk: (lambda st: st[kk]))(f"cocon_{leg}"), source="co-contraction stand-in (09-22): the swing muscles at a fraction of the stance tonus; labelled"))
        print(f"co-contraction: the swing muscles at {args.cocon} x the stance tonus")
SLOW_BY_LEG = {leg: np.array([j for j in SLOW if legof[j] == leg], np.int64) for leg in LEG6}
SWING = ("Tr flexor MN", "Acc. tr flexor MN", "Ti flexor MN", "Acc. ti flexor MN", "Tergopleural/Pleural promotor MN", "Sternal anterior rotator MN")
SWING_BY_LEG = {leg: np.array([j for j in LEGMN if mty[j] in SWING and legof[j] == leg], np.int64) for leg in LEG6}
ADH_SWING = args.adhesion == "swing"; LEV_LEGI = {int(j): LEG6.index(legof[j]) for j in LEGMN if mty[j] in ("Tr flexor MN", "Acc. tr flexor MN")} if ADH_SWING else {}; lev_cnt = np.zeros(6); lev_ema = np.zeros(6); ADH_D = float(np.exp(-1.0 / args.adhesion_tau))
if ADH_SWING: print(f"--adhesion swing: {len(LEV_LEGI)} trochanter levator MNs release their leg's pad while their spikes (low-passed, tau {args.adhesion_tau:g} ms) exceed {args.adhesion_release:g} per ms; gain {args.adhesion_gain:g} uN")
if args.slow_mv > 0: print(f"standing tonus as a current: {sum(len(v) for v in SLOW_BY_LEG.values())} stance MNs at {args.slow_mv} mV x load" + (f"; co-contraction: the swing MNs at {args.cocon} x that" if args.cocon > 0 else ""))
if args.drive:   # (09-23, campaign item 7) as in world/cord.py: after every other row, so it overrides; gated below with every REG row
    from fly_afterlife.receptors import Hold
    for item in args.drive.split(","):
        t_, hz_ = item.split(":"); cells_ = np.flatnonzero(mty == t_)
        REG.add(ReceptorClass(f"drive_{t_}", cells_, Hold(float(hz_)), lambda st: True, source="body_loop.py --drive: a named type held at a rate (diagnostic)")); print(f"drive: {t_} ({len(cells_)} cells) at {hz_} Hz")
apply_size(M, args)   # (campaign item 3, 09-23) as in world/cord.py; here after insyn is read above, so the motor force weights (f_w) and the slow set stay the file's synapse counts and the size terms change excitability only
M.driven[:] = False
for cl in M.SENSORY_CLASSES: M.driven[M.cls == cl] = True
for rc in REG.classes: M.driven[rc.cells] = True
if args.silence:
    _sil = np.flatnonzero(np.isin(mty, [x for x in args.silence.split(',') if x])); M.v_th[_sil] = np.float32(1e6); print(f"silenced {len(_sil)} cells of {args.silence} (driven cells unaffected)")
M._driven_idx = np.flatnonzero(M.driven); M.reset()

# ---- the body
ROLE = {"Tergopleural/Pleural promotor MN": ("protract", +1), "Sternal anterior rotator MN": ("protract", +1), "Pleural remotor/abductor MN": ("protract", -1), "Sternal posterior rotator MN": ("protract", -1),
        "Tr flexor MN": ("levate", +1), "Acc. tr flexor MN": ("levate", +1), "Sternotrochanter MN": ("levate", -1), "Tr extensor MN": ("levate", -1),
        "Ti flexor MN": ("flex", +1), "Acc. ti flexor MN": ("flex", +1), "Ti extensor MN": ("flex", -1),
        "Ta levator MN": ("tarsus_levate", +1), "MNml81": ("tarsus_levate", +1), "MNhl65": ("tarsus_levate", +1), "Ta depressor MN": ("tarsus_levate", -1),
        "Sternal adductor MN": ("adduct", +1), "ltm MN": ("grip", +1), "ltm1-tibia MN": ("grip", +1), "ltm2-femur MN": ("grip", +1)}
roles = json.load(open("results/body_dof_signs.json"))["roles"]
HIND = ("lh", "rh"); ROLE_H = ROLE
if args.hind_map == "v2":   # (09-23, the review's P4) the hind protract role on the coxa pitch by its measured fore-aft action; A2's unnamed hind cells added
    _meas = json.load(open("results/body_dof_signs.json"))["measured"]
    for _l in HIND:
        _d = f"c_thorax->{_l}_coxa:pitch"; _mm = _meas[_d]; roles[_l]["protract"] = dict(dof=_d, k=_mm["k"], sign=float(np.sign(_mm["delta"]["fwd"])), size=abs(_mm["delta"]["fwd"]), up=_mm["delta"]["up"])
    ROLE_H = dict(ROLE, **{"MNhl62": ("protract", +1), "MNhl29": ("protract", -1), "MNhl01": ("levate", -1), "MNhl02": ("levate", -1), "MNhl60": ("tarsus_levate", -1), "MNhl64": ("tarsus_levate", -1)})
    HIND_SRC = {"MNhl62": "A2 promotor, high", "MNhl29": "A2 remotor, high", "MNhl01": "A2 Tr depressor, med-high", "MNhl02": "A2 Tr depressor, med-high", "MNhl60": "A2 Ta depressor, low (E)", "MNhl64": "A2 Ta depressor, low (E)",
                "MNhl59": "unmapped: A2 low (ant. rotator by cos 0.36)", "MNhl87": "unmapped: A2 none", "MNhl88": "unmapped: A2 none", "Tergotr. MN": "unmapped (as v1)", "Fe reductor MN": "unmapped (as v1)"}
def limit_joints(jm, neutral_of):
    """joint ranges about the neutral pose, (E): knee +-70 deg, trochanter pitch +-50, coxa +-45, tarsus +-40 (the brief's C gives measured
    ranges per joint from Karashchuk 2021; these are the coarse first cut). the body ships its hinges unlimited, and a torqued unlimited hinge winds up."""
    import numpy as _np
    for dof, j in jm.items():
        n = f"{dof.parent.name}->{dof.child.name}:{dof.axis.value}"; c = dof.child.name.split("_", 1)[1]
        span = 70.0 if c == "tibia" else 50.0 if (c == "trochanterfemur" and dof.axis.value == "pitch") else 45.0 if c in ("coxa", "trochanterfemur") else 40.0
        ref = float(neutral_of.get(n, 0.0)); j.range = (ref - _np.radians(span), ref + _np.radians(span)); j.limited = 1
fly = NeuroMechFly(); skel = Skeleton(axis_order=AxisOrder.PITCH_ROLL_YAW, joint_preset=JointPreset.LEGS_ONLY)
jm = fly.add_joints(skel, KinematicPosePreset.NEUTRAL, **({} if args.stiffness is None else dict(stiffness=args.stiffness))); dofs = ActuatedDOFPreset.LEGS_ACTIVE_ONLY.filter(fly.get_jointdofs_order())
_pl = fly.get_pose_lookup(KinematicPosePreset.NEUTRAL) if hasattr(fly, 'get_pose_lookup') else {}
neutral_of = {"{}->{}:{}".format(*k.split("-")): float(v) for k, v in (_pl.items() if isinstance(_pl, dict) else []) if k.count("-") == 2}
limit_joints(jm, neutral_of)
fly.add_actuators(dofs, ActuatorType.MOTOR, forcerange=(-60.0, 60.0)); adh = fly.add_leg_adhesion(gain=args.adhesion_gain)
MUS = None
if args.muscles == "hill":   # (09-23, ledger row 27) FlyMimic's Hill muscles on six legs, experiments/hill_legs.py; added to the spec before the world compiles
    assert not args.kin_drive and args.twitch == "uniform", "--muscles hill: not with --kin-drive or --twitch azevedo"
    import hill_legs
    _tol = {l: set(mty[j] for j in LEGMN if legof[j] == l and mty[j] in (ROLE_H if l in HIND else ROLE) and (ROLE_H if l in HIND else ROLE)[mty[j]][0] != "grip") for l in LEG6}
    MUS = dict(list=hill_legs.build(fly.mjcf_root, jm, lambda x: f"{x.parent.name}->{x.child.name}:{x.axis.value}", neutral_of, roles, _tol, arm_rule=args.hill_arm, force_scale=args.hill_force_scale, print=print))
if not args.no_video: fly.add_tracking_camera("trackcam")
from flygym.compose import TetheredWorld
def _terrain(spec):   # (09-25, ledger 41) the ground: flat (the runs of record) or flygym's complex terrains, so the senses are asked a question
    kind, *a = spec.split(":"); a = [float(x) for x in a]
    if kind == "flat": return FlatGroundWorld(), 0.0
    from flygym.compose.world.complex_terrain import BlocksTerrainWorld, GappedTerrainWorld, MixedTerrainWorld
    if kind == "blocks": size, hmin, hmax, seed = (a + [1.3, 0.35, 0.35, 0])[:4]; return BlocksTerrainWorld(block_size=size, height_range=(hmin, hmax), rand_seed=int(seed), x_range=(-10.0, 10.0), y_range=(-10.9, 10.9)), 0.1 + hmax   # a 20 mm patch on flygym's own grid alignment (its default 35 x 40 mm is 800 blocks of contact pairs, 25x slower, and he moves a millimetre in 20 s; a +-6 patch shifted the grid under his feet and he walked off it)
    if kind == "gapped": gap, block, depth = (a + [0.3, 1.0, 2.0])[:3]; return GappedTerrainWorld(gap_width=gap, block_width=block, gap_depth=depth), 0.0
    if kind == "mixed": return MixedTerrainWorld(), 0.45
    raise SystemExit(f"--terrain {spec}: flat | blocks[:size:hmin:hmax:seed] | gapped[:gap:block:depth] | mixed")
world, z_terrain = (TetheredWorld(), 0.0) if args.tethered else _terrain(args.terrain); world.add_fly(fly, (0.0, 0.0, 2.0 if args.tethered else 0.5 + z_terrain), Rotation3D(format="quat", values=(1, 0, 0, 0))); sim = Simulation(world); m = sim.mj_model; d = sim.mj_data
m.opt.gravity[2] *= args.gravity
m.jnt_solref[:, 0] = 0.002; m.jnt_solimp[:, 0] = 0.99; m.jnt_solimp[:, 1] = 0.999   # stiff joint limits: the defaults (20 ms, 0.95) let a full torque spin a knee through 1,600 deg (09-22); this holds it within ~8 deg. a solver setting, not physiology
all_dofs = fly.get_jointdofs_order(); dof_name = lambda x: f"{x.parent.name}->{x.child.name}:{x.axis.value}"; all_idx = {dof_name(x): i for i, x in enumerate(all_dofs)}
knee_idx = {leg: all_idx[roles[leg]["flex"]["dof"]] for leg in LEG6}; knee_sign = {leg: roles[leg]["flex"]["sign"] for leg in LEG6}
knee_neutral = {leg: float(np.degrees(neutral_of.get(roles[leg]["flex"]["dof"], 0.0))) for leg in LEG6}
if args.senses == "v2":   # (campaign item 6, 09-22) the claw's null and the hair plates' range
    # the knee: the model's femur-tibia pitch is 0 with the tibia in line with the femur and grows with flexion (knee_sign +1 on every leg), so the
    # femur-tibia angle as Mamiya 2018 measure it (180 = straight) is 180 - the model's angle (checked on the model's geometry: 0 -> 179.6 deg,
    # 90 -> 90.4). the absolute model angle is knee_neutral + knee x knee_sign (= degrees(ang[knee_idx]); knee_neutral 78 / 103 / 101 deg front /
    # middle / hind, i.e. femur-tibia 102 / 77 / 79), so flexion past the claw's null is k90 = (knee_neutral + knee x knee_sign - 90) x knee_sign
    # = knee + (knee_neutral - 90) x knee_sign: at the neutral pose the front legs sit 12 deg on the EXTENSION side of 90, the middle and hind 13 / 11
    # on the flexion side.
    knee90 = {leg: (knee_neutral[leg] - 90.0) * knee_sign[leg] for leg in LEG6}
    cx_idx = {leg: all_idx[f"c_thorax->{leg}_coxa:pitch"] for leg in LEG6}; cx_n = {leg: float(neutral_of.get(f"c_thorax->{leg}_coxa:pitch", 0.0)) for leg in LEG6}
    _jr = {f"{d_.parent.name}->{d_.child.name}:{d_.axis.value}": (float(j_.range[0]), float(j_.range[1])) for d_, j_ in jm.items()}; cx_rng = {leg: _jr[f"c_thorax->{leg}_coxa:pitch"] for leg in LEG6}
    print("--senses v2: femur-tibia at neutral " + ", ".join(f"{l} {180 - knee_neutral[l]:.0f}" for l in LEG6) + " deg (claw null 90); coxa pitch neutral / limits " + ", ".join(f"{l} {np.degrees(cx_n[l]):.0f} [{np.degrees(cx_rng[l][0]):.0f}, {np.degrees(cx_rng[l][1]):.0f}]" for l in LEG6) + " deg")
cell_dof = {}; cell_sgn = {}; grip_of = {}; groups = {}
for j in LEGMN:
    _R = ROLE_H if legof[j] in HIND else ROLE
    if mty[j] not in _R: continue
    role, ag = _R[mty[j]]
    if role == "grip": grip_of[j] = legof[j]; continue
    r = roles[legof[j]][role]; cell_dof[j] = r["k"]; cell_sgn[j] = r["sign"] * ag; groups.setdefault((legof[j], role, ag), []).append(j)
f_w = {}
for key, js in groups.items():
    smax = max(insyn[js]) or 1.0
    for j in js: f_w[j] = (insyn[j] / smax) ** args.alpha if insyn[j] > 0 else 0.1
if args.hind_map == "v2":
    _dofn = [dof_name(x) for x in dofs]
    print("--hind-map v2: the hind legs' motor neurons -> DOF (sign: the torque sign on the DOF = the measured role sign x agonist / antagonist; f_w before --mn-force)")
    print("  leg  type                            n  role           DOF                                   sign  f_w          source")
    for _l in HIND:
        for _t in sorted(set(mty[[j for j in LEGMN if legof[j] == _l]])):
            _js = [j for j in LEGMN if legof[j] == _l and mty[j] == _t]
            if _t in ROLE_H and ROLE_H[_t][0] != "grip":
                _ro, _ag = ROLE_H[_t]; _r = roles[_l][_ro]
                print(f"  {_l}   {_t:30s} {len(_js):2d}  {_ro:14s} {_dofn[_r['k']]:37s} {int(_r['sign'] * _ag):+d}   {min(f_w[j] for j in _js):.3f}-{max(f_w[j] for j in _js):.3f}  {HIND_SRC.get(_t, 'as v1' if _ro != 'protract' else 'v1 class, moved to pitch')}")
            elif _t in ROLE_H: print(f"  {_l}   {_t:30s} {len(_js):2d}  grip (the pads' ltm, as v1)")
            else: print(f"  {_l}   {_t:30s} {len(_js):2d}  -              no torque                                         {HIND_SRC.get(_t, 'unmapped')}")
MNF = {"slow": 0.013 / 10.0, "intermediate": 1.0 / 10.0, "fast": 1.0}   # (09-23) Azevedo 2020 fig 4: uN per spike over the fast spike's ~10 uN
def mn_classes():   # (09-23) the tibia flexor pool by input-synapse third (the file's counts, as --pic smallflex ranks it): {cell: slow | intermediate | fast}, mapped cells only; shared by --mn-force and --twitch
    tp = np.flatnonzero(mty == "Ti flexor MN"); tp = tp[np.argsort(insyn[tp], kind="stable")]; out = {}
    for cl, th in zip(("slow", "intermediate", "fast"), np.array_split(tp, 3)):
        for j in th:
            if int(j) in cell_dof: out[int(j)] = cl
    return tp, out
if args.mn_force == "azevedo":   # the measured factor in place of the size proxy
    _tp, MN_CLASS = mn_classes()
    _fw0 = {j: f_w[j] for j in MN_CLASS}
    for j, _cl in MN_CLASS.items(): f_w[j] = MNF[_cl]
    print(f"--mn-force azevedo (Azevedo 2020 eLife fig 4, female T1 tibia flexor: 10 / 1 / 0.013 uN per spike): 'Ti flexor MN' by input-synapse third of {len(_tp)} cells; torque per unit activation = --gain {args.gain} x factor (fast = today's reference)")
    print("  leg  class         n  factor   synapses     f_w it replaces")
    for leg in LEG6:
        for _cl in ("slow", "intermediate", "fast"):
            _js = [j for j, c_ in MN_CLASS.items() if c_ == _cl and legof[j] == leg]
            if _js: print(f"  {leg}   {_cl:12s} {len(_js):2d}  {MNF[_cl]:.4f}   {int(min(insyn[_js])):5d}-{int(max(insyn[_js])):5d}  {min(_fw0[j] for j in _js):.4f}-{max(_fw0[j] for j in _js):.4f}")
    _dflt = [j for j in cell_dof if j not in MN_CLASS]
    print(f"  no measurement: {len(_dflt)} mapped leg MNs keep f_w x 1.0 (the stated default; types {len(set(mty[_dflt]))}, e.g. Acc. ti flexor {sum(mty[j] == 'Acc. ti flexor MN' for j in _dflt)}, Ti extensor {sum(mty[j] == 'Ti extensor MN' for j in _dflt)}); {len(grip_of)} grip MNs unchanged")
KL = 120; tk = np.arange(KL); K = np.exp(-tk / 20.0) - np.exp(-tk / 7.0); K /= K.max()
KSUM = float(K.sum())
if MUS is not None:   # (--muscles hill) each mapped cell -> its muscles on its leg; the actuators' ids and activation state addresses in the compiled model
    _an = [mj.mj_id2name(m, mj.mjtObj.mjOBJ_ACTUATOR, i) for i in range(m.nu)]
    MUS["ids"] = np.array([next(i for i, a_ in enumerate(_an) if a_ is not None and a_.endswith(x["name"])) for x in MUS["list"]], np.int64); MUS["actadr"] = m.actuator_actadr[MUS["ids"]]
    _mk = {(x["leg"], x["muscle"]): k for k, x in enumerate(MUS["list"])}; MUS["of"] = {}
    for j in cell_dof:
        _ks = [_mk[(legof[j], n_)] for n_ in hill_legs.MUSCLES_OF_TYPE.get(mty[j], []) if (legof[j], n_) in _mk]
        if _ks: MUS["of"][j] = _ks
    MUS["lo"] = m.actuator_ctrlrange[MUS["ids"], 0].copy(); MUS["hi"] = m.actuator_ctrlrange[MUS["ids"], 1].copy()
    _left = sorted(set(mty[j] for j in cell_dof if j not in MUS["of"]))
    print(f"--muscles hill: {len(MUS['list'])} muscle actuators; {len(MUS['of'])} mapped motor neurons drive them (--hill-drive {args.hill_drive}: per spike " + (f"f_w x K / --sat {args.sat:g} of excitation (the twitch)" if args.hill_drive == "twitch" else f"f_w x {KSUM:.2f} / --sat {args.sat:g} of excitation for 1 ms (the twitch's integral), clipped at 1") + "; the torque path's f_w and --mn-force classes); "
          f"{sum(1 for j in cell_dof if j not in MUS['of'])} mapped cells stay on the torque kernel ({', '.join(_left)}: no FlyMimic muscle); {len(grip_of)} grip cells unchanged")
TW = None
if args.twitch == "azevedo":   # (09-23) the slow class on a first-order low-pass: per spike a jump of A_j, decaying by D per ms, so its force-time integral is A_j / (1 - D) = f_w[j] x sum(K) / sat, the twitch's
    _tp2, _cls2 = mn_classes(); _D = float(np.exp(-1.0 / args.slow_tau)); _slow = sorted(j for j, c_ in _cls2.items() if c_ == "slow")
    TW = dict(D=_D, s=np.zeros(len(dofs)), A={j: f_w[j] * K.sum() / args.sat * (1.0 - _D) for j in _slow})
    _ss = f_w[_slow[0]] * K.sum() / args.sat * args.gain if _slow else 0.0
    print(f"--twitch azevedo: {len(_slow)} slow 'Ti flexor MN' cells (the small input-synapse third of {len(_tp2)}) on a low-pass, tau {args.slow_tau:.0f} ms (E), one state per DOF; integral per spike = factor x the twitch's {K.sum():.1f} ms "
          f"(factor {min((f_w[j] for j in _slow), default=0):.4f}-{max((f_w[j] for j in _slow), default=0):.4f}); per leg " + " ".join(f"{l} {sum(legof[j] == l for j in _slow)}" for l in LEG6))
    print(f"  keep the twitch: {sum(c_ != 'slow' for c_ in _cls2.values())} intermediate / fast 'Ti flexor MN' (sourced kernel); {len([j for j in cell_dof if j not in _cls2])} mapped MNs of pools without a class (the twitch, unmeasured); {len(grip_of)} grip MNs")
    _tr = np.zeros(3000); _tr[::33] = 1.0; _fk = np.convolve(_tr, K)[:3000]; _fl = np.zeros(3000); _x = 0.0
    for _i in range(3000): _x = _x * _D + _tr[_i] * K.sum() * (1.0 - _D); _fl[_i] = _x
    _rp = lambda f: (f[2000:].max() - f[2000:].min()) / f[2000:].mean() * 100
    print(f"  a slow cell at 30 Hz (regular train): mean torque {_ss * 30 / 1000:.4f} nN.m at the first slow cell's factor, the same under either kernel; peak-to-trough {_rp(_fl):.0f} % of the mean on the low-pass vs {_rp(_fk):.0f} % on the twitch")
weight = m.body_mass.sum() * abs(m.opt.gravity[2]); F_stand = max(weight / 6.0, 1e-6); print(f"gravity x{args.gravity}: weight {weight:.2f} uN, F_stand {F_stand:.2f}")
segs = [s.name for s in fly.get_bodysegs_order()]; thorax = segs.index("c_thorax")
TARS = [np.array([segs.index(f"{l}_tarsus{i}") for i in range(1, 6)]) for l in LEG6]   # (09-23, P1) the feet: tarsus1-5 (tarsus5 carries the claw and pad; no pretarsus segment in the model)
OTHL = [np.array([i for i, s_ in enumerate(segs) if s_.startswith(l + "_") and "_tarsus" not in s_]) for l in LEG6]   # coxa, trochanter-femur, tibia
if not args.no_video: sim.set_renderer([c for c in [mj.mj_id2name(m, mj.mjtObj.mjOBJ_CAMERA, i) for i in range(m.ncam)] if "trackcam" in c][0], camera_res=(480, 640), playback_speed=args.playback_speed, output_fps=args.fps)
sim.reset(); steps_per_ms = int(round(0.001 / m.opt.timestep))
if args.start_pose == "feet":   # (09-23, P2) settle on the springs with no muscle, then start from there
    sim.set_actuator_inputs("nmf", ActuatorType.MOTOR, np.zeros(len(dofs)))
    if adh: sim.set_leg_adhesion_states("nmf", np.zeros(6, bool))
    _z = []
    for _s in range(int(round(0.5 / m.opt.timestep))):
        sim.step()
        if _s % 10 == 0: _z.append(float(sim.get_body_positions("nmf")[thorax][2]))
    _cf0 = np.asarray(sim.get_bodysegment_contact_forces("nmf", segs))
    print(f"--start-pose feet: settled 0.5 s on the springs ({'flygym default 10' if args.stiffness is None else args.stiffness}) with no muscle: thorax z {_z[-1]:.3f} mm (moved {abs(_z[-1] - _z[-50]) * 1000:.1f} um in the last 50 ms); "
          f"tarsi per leg {np.round([_cf0[TARS[i], 2].sum() for i in range(6)], 2)} uN, other leg segments {np.round([_cf0[OTHL[i], 2].sum() for i in range(6)], 2)} uN (lf lm lh rf rm rh)")
KD = None
if args.kin_drive:   # (09-23) the clip, refit, looped and upsampled as kin_replay.py does it (experiments/kin_clip.py); the targets in the actuated DOFs' order
    import warnings; warnings.filterwarnings("ignore", message="Compiling a fly model")
    from kin_clip import load_clip, loop_targets, clip_columns, target_at, position_law, swing_from_foot
    _A, _FPS, _DPL, _FIT, _ = load_clip(args.kin_drive, "pry", print=print)
    _rs = args.seconds - args.warmup; assert _rs > 0 and args.warmup > 0, "--kin-drive: --seconds must exceed --warmup > 0"
    assert abs(m.opt.timestep - 1e-4) < 1e-12, m.opt.timestep
    _TGT, _nrep, _loop = loop_targets(_A, _FPS, args.kin_blend_ms, _rs, 1e-4, print=print)
    _act = np.array([all_idx[dof_name(x)] for x in dofs]); _TGT = _TGT[:, clip_columns(dofs, _DPL)]
    _lo = np.array([jm[x].range[0] for x in dofs]); _hi = np.array([jm[x].range[1] for x in dofs]); _out = (_TGT < _lo) | (_TGT > _hi)
    KD = dict(TGT=_TGT, n_rep=_nrep, act=_act, q_set=np.asarray(sim.get_joint_angles("nmf"))[_act].copy(), w0=int(args.warmup * 1000), ramp=min(500, int(args.warmup * 1000)), loop=np.array(_loop), fit=_FIT,
              TA=np.full((int(args.seconds * 1000) // 10 + 1, len(all_dofs)), np.nan, np.float32), FOOT=np.zeros((int(args.seconds * 1000), 6, 3), np.float32), TAR5=np.array([segs.index(f"{l}_tarsus5") for l in LEG6]), sat=np.zeros(len(dofs)))
    print(f"the body: {len(dofs)} actuated DOFs by position (kp {args.kin_kp:g}, clip +-60) every physics step; targets outside the joint limits: {_out.mean() * 100:.1f} % of samples; the settled pose ramps to the first frame over {KD['ramp']} ms, the replay from {args.warmup:g} s; "
          f"the cord's {len(LEGMN)} leg motor neurons logged, never applied")
def leg_forces():
    """ground contact force magnitude per leg (model force units = uN), legs ordered lf lm lh rf rm rh (fly.get_legs_order())."""
    if args.tethered: return np.zeros(6)
    if sim._intern_groundcontactsensorids_by_fly is None:   # (09-25) a complex terrain: flygym declares per-leg contact sensors only over a single ground geom (base_world._add_ground_contact_sensors), so the feet's force is the tarsi's summed contact force from the same iteration seg_forces runs; flat ground keeps the sensor, bit for bit
        _cf = seg_forces(); return np.array([np.linalg.norm(_cf[TARS[i]].sum(0)) for i in range(6)])
    found, forces, *_ = sim.get_ground_contact_info("nmf"); return np.linalg.norm(np.asarray(forces), axis=1)
from flygym.anatomy import BodySegment
_SEG_G2O = {sim._internal_geomid_by_bodyseg_by_fly["nmf"][BodySegment(s_)]: i_ for i_, s_ in enumerate(segs)}   # geom id -> row, as flygym builds it on every call
_SEG_REQ = np.zeros(m.ngeom, bool); _SEG_REQ[np.array(list(_SEG_G2O.keys()), np.int64)] = True
_SEG_GND = np.zeros(m.ngeom, bool); _SEG_GND[np.asarray(sim._internal_ground_geom_ids, np.int64)] = True
_seg_wrench = np.zeros(6, dtype=float)
def seg_forces():
    """sim.get_bodysegment_contact_forces("nmf", segs) (ground contacts only) with its lookups built once (09-23, docs/PERFORMANCE_BODY.md):
    flygym rebuilds a BodySegment per segment and a geom dict, and runs four np.isin, on every call (0.6 ms per ms of the loop). the same
    contacts are selected (np.isin -> a boolean table over geom ids), and the same mj_contactForce, frame.T @ f and -= / += run in the same
    order on the same float64 rows, so the result is flygym's bit for bit."""
    forces = np.zeros((len(segs), 3), dtype=float)
    ncon = d.ncon
    if ncon == 0: return forces
    contacts = d.contact; g1 = contacts.geom1[:ncon]; g2 = contacts.geom2[:ncon]; ex = contacts.exclude[:ncon].astype(bool)
    r1 = _SEG_REQ[g1]; r2 = _SEG_REQ[g2]
    active = ((r1 | r2) & ~ex) & ((r1 & _SEG_GND[g2]) | (r2 & _SEG_GND[g1]))
    for cid in np.where(active)[0]:
        mj.mj_contactForce(m, d, int(cid), _seg_wrench)
        world_force = contacts.frame[cid].reshape(3, 3).T @ _seg_wrench[:3]
        a_, b_ = int(g1[cid]), int(g2[cid])
        if a_ in _SEG_G2O: forces[_SEG_G2O[a_]] -= world_force
        if b_ in _SEG_G2O: forces[_SEG_G2O[b_]] += world_force
    return forces
def clip01(x, hi=1.0):
    """float(np.clip(x, 0, hi)) for one float, without numpy's per-call cost (39 calls per ms): numpy's rule for floats kept exactly
    (a nan passes through; max against 0 first, so a -0.0 comes out +0.0; then min against hi)."""
    x = float(x)
    if x != x: return x
    x = x if x > 0.0 else 0.0
    return x if x < hi else float(hi)

# ---- the loop
n_ms = int(args.seconds * 1000); torque = np.zeros((len(dofs), n_ms + KL)); grip = {l: np.zeros(n_ms + KL) for l in LEG6}
if MUS is not None: EXC = np.zeros((len(MUS["list"]), n_ms + KL)); MLOG = np.zeros((n_ms // 10 + 1, 3, len(MUS["list"])), np.float32)   # (--muscles hill) excitation per ms; logged per 10 ms: excitation, activation, force (uN)
P = np.zeros((n_ms, 3), np.float32); Q = np.zeros((n_ms, 4), np.float32); FL = np.zeros((n_ms, 6), np.float32); KA = np.zeros((n_ms, 6), np.float32)
JA = np.zeros((n_ms // 10 + 1, len(all_dofs)), np.float32)
FT = np.zeros((n_ms, 6)); FO = np.zeros((n_ms, 6)); FB = np.zeros(n_ms); FTN = np.zeros((n_ms, 6), np.float32)   # (09-23, P1) tarsal / other-leg vertical reaction per leg, body; FTN = tarsal net of the pads
spk = np.zeros((n_ms // 10 + 1, len(LEGMN)), np.int16); lpos = {int(j): i for i, j in enumerate(LEGMN)}
ISLEG = np.zeros(M.N, bool); ISLEG[LEGMN] = True; LPOS = np.full(M.N, -1, np.int64); LPOS[LEGMN] = np.arange(len(LEGMN))   # (09-23, perf) np.isin(idx, LEGMN) and lpos[] as tables
MNP = None
if args.mn_poisson:
    _R = np.load(args.mn_poisson.replace('.npz', '') + '.cells.npz', allow_pickle=True); _rb = {int(x): i for i, x in enumerate(_R['bodyId'].astype(np.int64))}; _rr = _R['frames'].astype(float)[200:].mean(0) * 100
    MNP = np.array([_rr[_rb[int(mbid[j])]] / 1000.0 if int(mbid[j]) in _rb else 0.0 for j in LEGMN]); _mnp_rng = np.random.default_rng([args.seed, 77]); print(f"mn-poisson: the muscle map fed by Poisson trains at the rates of {args.mn_poisson} (mean {MNP.mean()*1000:.2f} Hz per cell over {len(LEGMN)} cells); the cord's spikes do not reach the body")
PUP = None
if args.puppet:   # (TODO 4o) the scripted tripod's cells: each leg's own mapped motor neurons by role and sign (the map above, --hind-map as given)
    _TRI = {"lf": 0.0, "rm": 0.0, "lh": 0.0, "rf": 0.5, "lm": 0.5, "rh": 0.5}; _SW = (("levate", +1), ("protract", +1)); _ST = (("levate", -1), ("protract", -1), ("flex", -1))
    _pc, _pl, _pk2 = [], [], []
    print(f"the scripted tripod: {PUP_F:g} Hz, duty {PUP_DUTY:g} (stance {PUP_DUTY / PUP_F * 1000:.0f} ms, swing {(1 - PUP_DUTY) / PUP_F * 1000:.0f} ms), groups lf rm lh (phase 0) / rf lm rh (phase 0.5), from {args.warmup:g} s; Poisson trains, rng [seed, 88]")
    _dofn2 = [dof_name(x) for x in dofs]
    for leg in LEG6:
        for kind, sel, hz_ in ((0, _SW, args.puppet_swing_hz), (1, _ST, args.puppet_stance_hz)):
            for ro, ag in sel:
                js = sorted(groups.get((leg, ro, ag), []))
                _pc += js; _pl += [LEG6.index(leg)] * len(js); _pk2 += [kind] * len(js)
                if js: print(f"  {leg} {'swing ' if kind == 0 else 'stance'} {hz_:5.0f} Hz  {ro:8s} {ag:+d} -> {_dofn2[roles[leg][ro]['k']]:36s} {len(js):2d} cells: " + ", ".join(f"{t_} x{int(sum(mty[j] == t_ for j in js))}" for t_ in sorted(set(mty[js]))) + f"; f_w {min(f_w[j] for j in js):.3f}-{max(f_w[j] for j in js):.3f}")
                else: print(f"  {leg} {'swing ' if kind == 0 else 'stance'} {hz_:5.0f} Hz  {ro:8s} {ag:+d} -> no mapped cells")
    if _pk == "tripod2":   # (09-23) rebuild the sets: kind 0 = flexors + levators (swing 0-40 %), 2 = protractors (swing 20-80 %), 1 = stance, as tripod
        _pc, _pl, _pk2 = [], [], []; _W2 = ((0, (("flex", +1), ("levate", +1)), args.puppet_swing_hz, "swing 0-40 %"), (2, (("protract", +1),), args.puppet_swing_hz, "swing 20-80 %"), (1, _ST, args.puppet_stance_hz, "stance"))
        print(f"  tripod2 (replaces the lines above): stance duty " + " ".join(f"{l} {d_:g}" for l, d_ in zip(LEG6, PUP_DUTY6)) + ", offsets " + " ".join(f"{g_.upper()} {v_:g}" for g_, v_ in PUP_OFF3.items()) + f" cycles; per leg swing {np.round((1 - PUP_DUTY6) / PUP_F * 1000).astype(int).tolist()} ms")
        for leg in LEG6:
            for kind, sel, hz_, lab in _W2:
                for ro, ag in sel:
                    js = sorted(groups.get((leg, ro, ag), []))
                    _pc += js; _pl += [LEG6.index(leg)] * len(js); _pk2 += [kind] * len(js)
                    print(f"  {leg} {lab:13s} {hz_:5.0f} Hz  {ro:8s} {ag:+d} -> {_dofn2[roles[leg][ro]['k']]:36s} {len(js):2d} cells" + (": " + ", ".join(f"{t_} x{int(sum(mty[j] == t_ for j in js))}" for t_ in sorted(set(mty[js]))) + f"; f_w {min(f_w[j] for j in js):.3f}-{max(f_w[j] for j in js):.3f}" if js else ""))
        _TRI = {l: _TRI[l] + PUP_OFF3[l[1]] for l in LEG6}
    PUP = dict(cells=np.array(_pc, np.int64), leg=np.array(_pl, np.int64), kind=np.array(_pk2, np.int64), off=np.array([_TRI[l] for l in LEG6]), rng=np.random.default_rng([args.seed, 88]))
    if _pk == "tripod2": PUP["duty"] = PUP_DUTY6
    PUPSW = np.zeros((n_ms, 6), np.int8)   # 1 = the leg's scripted swing this ms
    print(f"{len(PUP['cells'])} motor neurons scripted; the cord's own motor spikes are logged, never felt")
LOGX = np.flatnonzero(np.isin(mty, [x for x in args.log_x.split(',') if x])) if args.log_x else np.zeros(0, np.int64); XMS = np.zeros((n_ms + 1, len(LOGX)), np.int16) if len(LOGX) else None; xpos = np.full(M.N, -1, np.int64); xpos[LOGX] = np.arange(len(LOGX))
if len(LOGX): print(f"log-x: {len(LOGX)} cells of {args.log_x}")
if args.log_v:   # the membrane logger (09-22, campaign item 2b), as in world/cord.py
    _vt = [x for x in args.log_v.split(",") if x]; _vc = [np.flatnonzero(mty == t_) for t_ in _vt]; _vi = np.concatenate(_vc).astype(np.int64); _vg = np.repeat(np.arange(len(_vt)), [len(c_) for c_ in _vc]); _vn = np.maximum(np.bincount(_vg, minlength=len(_vt)), 1)
    VMS = np.zeros((n_ms, len(_vt)), np.float32); print(f"logging the membrane of {len(_vi)} cells of {len(_vt)} types: " + ", ".join(f"{t_} {len(c_)}" for t_, c_ in zip(_vt, _vc)))
else: VMS = None
state = {"walk_gain": 0.0}; prev_knee = None; t_touch = np.full(6, -1e9); was_on = np.zeros(6, bool); c_low = [0] * 6; force_ok = True; Fsm = np.zeros(6); prevF = np.zeros(6)
NONLEG = np.array([i for i, s_ in enumerate(segs) if not any(s_.startswith(l + "_") for l in LEG6)]); pad_on = np.zeros(6, bool); BODYF = np.zeros((n_ms // 10 + 1, 2), np.float32)   # the feet's and the whole body's ground reaction, per 10 ms (F2)
for ms in range(n_ms):
    t = ms / 1000.0; state["walk_gain"] = (min(1.0, (t - args.warmup) / args.walk_ramp) if args.walk_ramp > 0 else 1.0) if t >= args.warmup else 0.0
    if PB is not None:
        ch = int((args.playback_start + max(t - args.warmup, 0.0)) * 10) if t >= args.warmup else -1; state["dn_hz"] = PB["hz"][min(ch, PB["n"] - 1)] if ch >= 0 else np.zeros(len(PB["cells"]), np.float32)
    ang = sim.get_joint_angles("nmf"); knee = np.array([(np.degrees(ang[knee_idx[l]]) - knee_neutral[l]) * knee_sign[l] for l in LEG6]); om = np.zeros(6) if prev_knee is None else (knee - prev_knee) * 1000.0; prev_knee = knee   # signed flexion FROM NEUTRAL (the review's F1: the centre was lost in the port from leg_loop.py)
    F = FLEG = leg_forces()   # always read (09-23, review R1: with load out of the loop the feet's force was never read, so 'no lifts' in those arms was zero by construction and the pads never engaged; the position+load path is unchanged)
    if adh and args.adhesion in ("contact", "swing"): F = np.maximum(F - args.adhesion_gain * pad_on, 0.0)   # the review's F3: the contact reading includes the pad's pull while it is on
    if np.isnan(F).any(): F = np.zeros(6); force_ok = False
    FLEG = F   # the leg sensor's reading, net of the pads: leg_force and ground keep this meaning whatever --load-from says
    if not args.tethered:   # (09-23, P1) the vertical ground reaction on the feet (tarsus1-5) and on the rest of each leg, per ms
        try:
            _cf = seg_forces(); FT[ms] = [_cf[TARS[i], 2].sum() for i in range(6)]; FO[ms] = [_cf[OTHL[i], 2].sum() for i in range(6)]; FB[ms] = np.abs(_cf[NONLEG, 2]).sum()
        except Exception: FT[ms] = FO[ms] = FB[ms] = np.nan
    Ftar = np.maximum(FT[ms] - args.adhesion_gain * pad_on, 0.0) if (adh and args.adhesion in ("contact", "swing")) else np.maximum(FT[ms], 0.0)
    FTN[ms] = Ftar
    if args.load_from == "tarsi": F = np.nan_to_num(Ftar)
    Fsm = F if ms == 0 else 0.8 * Fsm + 0.2 * F; dF = (Fsm - prevF) * 1000.0 if ms else np.zeros(6); prevF = Fsm.copy()
    for i, leg in enumerate(LEG6):
        k = knee[i] if args.senses == "v1" else knee[i] + knee90[leg]   # v2: flexion past the claw's null at 90 deg femur-tibia (Mamiya 2018), not past the model's neutral
        ext_rate = args.claw_hz * clip01((-k) / 60.0); flex_rate = args.claw_hz * clip01(k / 60.0)   # + = flexion by the measured sign
        state[f"claw_e_{leg}"], state[f"claw_f_{leg}"] = (ext_rate, flex_rate) if args.claw_labels == "50ext" else (flex_rate, ext_rate)   # the rows are named by TYPE (claw_e = SNpp50); the labels say which rate each type gets
        state[f"hook_f_{leg}"] = args.hook_hz * clip01(om[i] / args.hook_vel); state[f"hook_e_{leg}"] = args.hook_hz * clip01(-om[i] / args.hook_vel)
        ld = clip01(F[i] / F_stand + args.load_deriv * dF[i] * 0.05 / F_stand, 2.0)
        if args.slow_init > 0 and t < args.warmup + args.slow_init: ld = max(ld, 1.0)
        state[f"load_{leg}"] = args.leg_load_hz * ld; state[f"slow_{leg}"] = args.slow_hz * ld; state[f"cocon_{leg}"] = args.cocon * args.slow_hz * ld
        if args.senses == "v2":   # (campaign item 6, 09-22) hair plates from the coxa's pitch; touch while the foot is on the ground (pad_on's threshold)
            a_ = float(ang[cx_idx[leg]]); n_ = cx_n[leg]; lo_, hi_ = cx_rng[leg]
            x_ = clip01((a_ - n_) / max(hi_ - n_, 1e-9) if a_ >= n_ else (n_ - a_) / max(n_ - lo_, 1e-9))
            if args.hp_thr > 0: x_ = clip01((x_ - args.hp_thr) / (1.0 - args.hp_thr))
            if args.hp_side == "split": state[f"hp45_{leg}"] = args.hp_hz * x_ if a_ < n_ else 0.0; state[f"hp52_{leg}"] = args.hp_hz * x_ if a_ >= n_ else 0.0
            else: state[f"hp_{leg}"] = args.hp_hz * x_
            if args.untyped_enc == "unload": state[f"untyped_{leg}"] = args.leg_load_hz * clip01(-dF[i] * 0.05 / F_stand, 2.0)
            if args.contact == "hyst":   # (09-25, R2) the contact state: on above --contact-on, off after --contact-off-ms ms at or below 0.05
                if F[i] > args.contact_on: c_low[i] = 0; on_ = True
                elif F[i] <= 0.05: c_low[i] += 1; on_ = bool(was_on[i] and c_low[i] < args.contact_off_ms)
                else: c_low[i] = 0; on_ = bool(was_on[i])
            else: on_ = bool(F[i] > 0.05)
            if on_ and not was_on[i]: t_touch[i] = t
            was_on[i] = on_; state[f"tact_{leg}"] = (args.tactile_hz * (5.0 if (t - t_touch[i]) < 0.030 - 1e-9 else 1.0)) if on_ else 0.0
            if args.untyped_enc == "unload" and args.contact == "hyst" and not on_: state[f"untyped_{leg}"] = 0.0   # (R2) the unloading row only while the contact state is on
        if args.slow_mv > 0:
            if len(SLOW_BY_LEG[leg]): M._ext[SLOW_BY_LEG[leg]] = np.float32(args.slow_mv * ld)
            if args.cocon > 0 and len(SWING_BY_LEG[leg]): M._ext[SWING_BY_LEG[leg]] = np.float32(args.cocon * args.slow_mv * ld)
    if SENSE_POST:   # (09-25) gains, a delay, a tonic hold on the sense rows; skipped entirely at the defaults
        for (row, pair), g in SENSE_GAIN:
            for leg in LEG6:
                if (pair is None or leg[1] == pair) and f"{row}_{leg}" in state: state[f"{row}_{leg}"] *= g
        if args.sense_delay > 0:
            SENSE_BUF.append({k: state[k] for k in state if k.rsplit("_", 1)[0] in SENSE_ROWS})
            if len(SENSE_BUF) > args.sense_delay: state.update(SENSE_BUF.pop(0))
        for k, v in SENSE_TONIC.items():
            if k in state: state[k] = v
    KA[ms] = knee; FL[ms] = FLEG
    if ms % 10 == 0: JA[ms // 10] = np.degrees(ang)
    REG.apply(M, state, t, 0.001); M.step(); idx = M.last_idx
    if VMS is not None: VMS[ms] = np.bincount(_vg, weights=M.v[_vi], minlength=len(_vt)) / _vn
    if XMS is not None and idx.size:
        xh = xpos[idx]; xh = xh[xh >= 0]
        if xh.size: XMS[ms, xh] += 1   # xh has no repeats (the step's spikes are unique), so this is np.add.at's sum
    if TW is not None: TW["s"] *= TW["D"]; torque[:, ms] += TW["s"]   # (--twitch azevedo) the slow cells' low-pass, from the spikes before this ms
    if args.freeze_mn > 0 and ms >= int(args.freeze_mn * 1000):
        if ms == int(args.freeze_mn * 1000) and MUS is not None: _hold_e = EXC[:, ms].copy()
        if MUS is not None: EXC[:, ms] = _hold_e
        if ms == int(args.freeze_mn * 1000): _hold_t = torque[:, ms].copy(); _hold_g = {l: float(grip[l][ms]) for l in LEG6}; print(f"muscles frozen at {args.freeze_mn:.1f} s: torque {np.round(np.abs(_hold_t).max(), 3)} max, grip {np.round(list(_hold_g.values()), 2)}")
        torque[:, ms] = _hold_t
        for l in LEG6: grip[l][ms] = _hold_g[l]
        hit = np.zeros(0, np.int64)
    elif PUP is not None:   # (TODO 4o) the PUPPET: the scripted tripod, the cord's spikes logged only
        if t >= args.warmup:
            if "duty" not in PUP:
                sw = ((((t - args.warmup) * PUP_F + PUP["off"]) % 1.0) >= PUP_DUTY); PUPSW[ms] = sw
                pon_ = np.where(PUP["kind"] == 0, sw[PUP["leg"]], ~sw[PUP["leg"]]); rate_ = np.where(PUP["kind"] == 0, args.puppet_swing_hz, args.puppet_stance_hz) * pon_ / 1000.0
            else:   # tripod2: the swing's own clock s in [0, 1)
                ph_ = ((t - args.warmup) * PUP_F + PUP["off"]) % 1.0; sw = ph_ >= PUP["duty"]; PUPSW[ms] = sw; s_ = np.where(sw, (ph_ - PUP["duty"]) / (1.0 - PUP["duty"]), -1.0)
                sl_ = s_[PUP["leg"]]; pon_ = np.where(PUP["kind"] == 0, (sl_ >= 0) & (sl_ < 0.4), np.where(PUP["kind"] == 2, (sl_ >= 0.2) & (sl_ < 0.8), sl_ < 0))
                rate_ = np.where(PUP["kind"] == 1, args.puppet_stance_hz, args.puppet_swing_hz) * pon_ / 1000.0
            hit = PUP["cells"][PUP["rng"].random(len(PUP["cells"])) < rate_]
        else: hit = np.zeros(0, np.int64)
        if idx.size:
            spk[ms // 10, LPOS[idx[ISLEG[idx]]]] += 1
    elif KD is not None:   # KIN-DRIVE: the cord's motor spikes logged, never felt
        hit = np.zeros(0, np.int64)
        if idx.size:
            spk[ms // 10, LPOS[idx[ISLEG[idx]]]] += 1
    elif MNP is not None:
        hit = LEGMN[_mnp_rng.random(len(LEGMN)) < MNP]
        if idx.size:
            spk[ms // 10, LPOS[idx[ISLEG[idx]]]] += 1   # the cord's own motor spikes are still logged
    elif idx.size:
        hit = idx[ISLEG[idx]]   # np.isin(idx, LEGMN) as a table lookup (the same cells, in idx order)
        spk[ms // 10, LPOS[hit]] += 1   # hit has no repeats, so one fancy add is the per-spike loop
    else: hit = np.zeros(0, np.int64)
    if ADH_SWING: lev_cnt[:] = 0.0
    for j in hit:   # what the body sees: the cord's spikes, or the Poisson trains, or nothing after a freeze
        j = int(j)
        if ADH_SWING and j in LEV_LEGI: lev_cnt[LEV_LEGI[j]] += 1.0
        if j in grip_of: grip[grip_of[j]][ms: ms + KL] += f_w.get(j, 0.1) * K / args.sat
        elif TW is not None and j in TW["A"]: a_ = cell_sgn[j] * TW["A"][j]; TW["s"][cell_dof[j]] += a_; torque[cell_dof[j], ms] += a_   # a slow spike: a jump in the low-pass, felt from this ms
        elif MUS is not None and j in MUS["of"]:   # (--muscles hill) a spike adds the torque path's increment to its muscles' excitation: as a twitch, or its integral in this ms
            for k_ in MUS["of"][j]:
                if args.hill_drive == "twitch": EXC[k_, ms: ms + KL] += f_w[j] * K / args.sat
                else: EXC[k_, ms] += f_w[j] * KSUM / args.sat
        elif j in cell_dof: torque[cell_dof[j], ms: ms + KL] += cell_sgn[j] * f_w[j] * K / args.sat
    if KD is None: tq = np.clip(args.gain * torque[:, ms], -60, 60); sim.set_actuator_inputs("nmf", ActuatorType.MOTOR, tq)
    if MUS is not None:
        d.ctrl[MUS["ids"]] = np.clip(EXC[:, ms], MUS["lo"], MUS["hi"])
        if ms % 10 == 0: MLOG[ms // 10] = (d.ctrl[MUS["ids"]], d.act[MUS["actadr"]], -d.actuator_force[MUS["ids"]])
    if adh and args.adhesion == "ltm": sim.set_leg_adhesion_states("nmf", np.array([grip[l][ms] > 0.05 for l in LEG6]))
    elif adh and args.adhesion == "contact": pad_on = F > 0.05; sim.set_leg_adhesion_states("nmf", pad_on)
    elif adh and args.adhesion == "swing": lev_ema *= ADH_D; lev_ema += lev_cnt; pad_on = (F > 0.05) & (lev_ema < args.adhesion_release); sim.set_leg_adhesion_states("nmf", pad_on)   # (09-25) the leg's own levators release the pad
    elif adh: sim.set_leg_adhesion_states("nmf", np.zeros(6, bool))
    if KD is None:
        for _ in range(steps_per_ms): sim.step()
    else:   # KIN-DRIVE: kin_replay.py's per-physics-step position law (experiments/kin_clip.py)
        for s_k in range(steps_per_ms):
            tgt_k = target_at(KD["TGT"], KD["q_set"], ms, s_k, steps_per_ms, KD["w0"], KD["ramp"], KD["n_rep"])
            if s_k == 0 and ms % 10 == 0: KD["TA"][ms // 10, KD["act"]] = np.degrees(tgt_k)
            q_k = np.asarray(sim.get_joint_angles("nmf"))[KD["act"]]; u_k, uc_k = position_law(args.kin_kp, 60.0, tgt_k, q_k); KD["sat"] += (np.abs(u_k) >= 60.0) & (ms >= KD["w0"])
            sim.set_actuator_inputs("nmf", ActuatorType.MOTOR, uc_k); sim.step()
    P[ms] = sim.get_body_positions("nmf")[thorax]; Q[ms] = sim.get_body_rotations("nmf")[thorax]
    if KD is not None:   # the feet in the thorax's frame (a function of the joint angles alone)
        _bp = np.asarray(sim.get_body_positions("nmf")); _w, _x, _y, _z = (float(v_) for v_ in Q[ms])
        _Rt = np.array([[1 - 2 * (_y * _y + _z * _z), 2 * (_x * _y - _w * _z), 2 * (_x * _z + _w * _y)], [2 * (_x * _y + _w * _z), 1 - 2 * (_x * _x + _z * _z), 2 * (_y * _z - _w * _x)], [2 * (_x * _z - _w * _y), 2 * (_y * _z + _w * _x), 1 - 2 * (_x * _x + _y * _y)]])
        KD["FOOT"][ms] = (_bp[KD["TAR5"]] - P[ms]) @ _Rt
    if ms % 10 == 0:
        try: _cf = seg_forces(); BODYF[ms // 10] = (float(FLEG.sum()), float(np.abs(_cf[NONLEG, 2]).sum()))   # the feet's load, and the vertical ground reaction on the NON-leg segments (thorax, abdomen, head): a standing fly has none of the second (the review's F2)
        except Exception: BODYF[ms // 10] = (float(FLEG.sum()), np.nan)
    if not args.no_video: sim.render_as_needed()
    if ms % 5000 == 0 and ms: print(f"t={t:5.1f}s thorax z {P[ms, 2]:.2f}  legs F {np.round(FLEG, 1)}  knees {np.round(knee, 0)}  ({time.time() - t0:.0f}s)")
os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
nfr = n_ms // 10; frames = spk[:nfr]
_x = dict(x_ms=XMS[:n_ms], x_type=mty[LOGX], x_bodyId=mbid[LOGX]) if XMS is not None else {}
np.savez_compressed(args.out + ".cells.npz", cells=LEGMN, bodyId=mbid[LEGMN], type=mty[LEGMN], side=mns[LEGMN], counts=frames[: (nfr // 10) * 10].reshape(nfr // 10, 10, -1).sum(1).astype(np.int32), pose_chunk=np.zeros((nfr // 10, 3), np.float32), frames=frames, **_x, pose_frame=np.zeros((nfr, 3), np.float32), **({'v_ms': VMS, 'v_types': np.array(_vt)} if VMS is not None else {}))
w_, x_, y_, z_ = Q[:, 0], Q[:, 1], Q[:, 2], Q[:, 3]; yaw = np.degrees(np.arctan2(2 * (w_ * z_ + x_ * y_), 1 - 2 * (y_ ** 2 + z_ ** 2)))
if KD is not None:   # KIN-DRIVE: the imposed swing from the feet's own motion relative to the thorax
    KSW = swing_from_foot(KD["FOOT"][:, :, 0], KD["w0"]); KDSAVE = dict(target=KD["TA"][: n_ms // 10], kin_foot=KD["FOOT"], kin_swing=KSW, kin_loop=KD["loop"], **KD["fit"])
    _w0 = KD["w0"]; _ach = JA[_w0 // 10: n_ms // 10][:, KD["act"]]; _tar = KD["TA"][_w0 // 10: n_ms // 10][:, KD["act"]]; _te = np.abs(_ach - _tar)
    print(f"tracking after {args.warmup:g} s: |achieved - target| median {np.median(_te):.1f} deg, p95 {np.percentile(_te, 95):.1f}; torque at the clip {KD['sat'].sum() / (len(dofs) * (n_ms - _w0) * steps_per_ms) * 100:.1f} % of DOF-steps")
    _cof = (FTN[_w0:] <= 0.05).mean(0)
    print("the imposed swing (foot forward relative to the thorax): fraction " + " ".join(f"{l} {v:.2f}" for l, v in zip(LEG6, KSW[_w0:].mean(0))) + "; swings " + " ".join(f"{l} {int((np.diff(KSW[_w0:, i].astype(int)) == 1).sum())}" for i, l in enumerate(LEG6))
          + "; beside it, the foot off the ground (tarsal force <= 0.05 uN) " + " ".join(f"{l} {v:.2f}" for l, v in zip(LEG6, _cof)))
np.savez_compressed(args.out + ".npz", thorax=P, quat=Q, leg_force=FL, knee=KA, ground=BODYF[: n_ms // 10], tarsal_force=FTN, other_leg_force=FO.astype(np.float32), body_force=FB.astype(np.float32), stand3=np.stack([FTN.sum(1), FO.sum(1), FB], 1)[::10][: n_ms // 10].astype(np.float32), joints=JA[: n_ms // 10], joint_names=np.array([dof_name(x) for x in all_dofs]), args=np.array(str(vars(args))), **({"puppet_swing": PUPSW} if PUP is not None else {}), **(KDSAVE if KD is not None else {}), **(dict(muscle_names=np.array([x["name"] for x in MUS["list"]]), muscle_exc=MLOG[: n_ms // 10, 0], muscle_act=MLOG[: n_ms // 10, 1], muscle_force=MLOG[: n_ms // 10, 2], muscle_gear=np.array([x["gear"] for x in MUS["list"]])) if MUS is not None else {}))
w0 = int(args.warmup * 1000); v = np.linalg.norm(np.diff(P[w0:, :2], axis=0), axis=1) * 1000; hz = frames[w0 // 10:].mean(0) * 100
flex = np.array([("Ti flexor" in t_) or ("Acc. ti flexor" in t_) for t_ in mty[LEGMN]]); ext = mty[LEGMN] == "Ti extensor MN"
gb = BODYF[w0 // 10: n_ms // 10]; body_on_floor = float(np.nanmean(gb[:, 1])); _ft = FTN[w0:].sum(1).mean(); _fo = np.nanmean(FO[w0:].sum(1)); _fb = np.nanmean(FB[w0:])
print(f"standing? feet (tarsus1-5, net of the pads) {_ft:.2f} uN, other leg segments (coxa / trochanter-femur / tibia) {_fo:.2f} uN ({_fo / weight * 100:.0f} %: the coxa share), body (thorax / abdomen / head) {_fb:.2f} uN of {weight:.2f}; per-leg tarsal load {np.round(FTN[w0:].mean(0), 2)}, other leg segments {np.round(np.nanmean(FO[w0:], 0), 2)} (lf lm lh rf rm rh); load rows from {args.load_from}, hind map {args.hind_map}, start {args.start_pose}")
print(f"standing? the body (thorax / abdomen / head) rests on the floor with {body_on_floor:.1f} uN of {weight:.1f} ({body_on_floor / weight * 100:.0f} % of his weight; 0 = standing on his feet); the feet carry {gb[:, 0].mean():.1f} uN net of the pads")
print(f"done in {time.time() - t0:.0f}s ({args.seconds / (time.time() - t0):.2f}x real time); contact forces {'read' if force_ok else 'UNAVAILABLE (load rows got 0)'}; after the warm-up: leg MN {hz.mean():.2f} Hz/cell, flexors {hz[flex].mean():.2f}, extensors {hz[ext].mean():.2f}; "
      f"thorax height mean {P[w0:, 2].mean():.2f} (min {P[w0:, 2].min():.2f}), speed {v.mean():.1f} mm/s, net turn {((yaw[-1] - yaw[w0] + 180) % 360) - 180:+.0f} deg; leg forces mean {np.round(FL[w0:].mean(0), 1)} (F_stand {F_stand:.2f}); knee sd {np.round(KA[w0:].std(0), 0)}")
if MUS is not None:   # (--muscles hill) per role and side of the joint, pooled over legs, after the warm-up: mean activation, mean and p99 torque (force x |gear|)
    _ml = MLOG[w0 // 10: n_ms // 10]; _tq = _ml[:, 2] * np.abs([x["gear"] for x in MUS["list"]])
    print("--muscles hill, after the warm-up (pooled over legs; torque = tension x |arm|, nN.m): " + "; ".join(f"{r_}{'+' if a_ > 0 else '-'} act {_ml[:, 1, _k].mean():.3f} torque {_tq[:, _k].sum(1).mean() / len(set(MUS['list'][k]['leg'] for k in _k)):.2f} per leg (p99 {np.percentile(_tq[:, _k].sum(1), 99) / len(set(MUS['list'][k]['leg'] for k in _k)):.2f})"
          for r_, a_ in (("protract", 1), ("protract", -1), ("levate", 1), ("levate", -1), ("flex", 1), ("flex", -1), ("adduct", 1)) for _k in [[k for k, x in enumerate(MUS["list"]) if x["role"] == r_ and x["ag"] == a_]] if _k))
    print(f"--muscles hill, per leg after the warm-up (--hill-force-scale {args.hill_force_scale:g}): p99 of each muscle's torque (tension x |arm|), the largest per leg, nN.m: " + " ".join(f"{l} {max(np.percentile(_tq[:, k], 99) for k, x in enumerate(MUS['list']) if x['leg'] == l):.2f}" for l in LEG6 if any(x["leg"] == l for x in MUS["list"])))
if not args.no_video: sim.renderer.save_video(args.out + ".mp4"); print("video", args.out + ".mp4")
print("wrote", args.out + ".npz")
