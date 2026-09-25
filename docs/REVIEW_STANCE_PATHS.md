# review: the feet's paths (why a fly that stands and steps does not go forward)

09-24, late. read-only. every number below comes from `experiments/solver/review_paths_feet.py` (new, read-only; reuses the forward
kinematics of `review_yardstick.py`), run on saved arrays; no body was simulated. windows: the replay 2.5-11.865 s (five clean loops), every
other run 2.1-20 s. "pushexc x4" is the probe's standing vector (s11 is the rendered copy, `world/body/loop/probe_pushexc_x4.npz`, bit for
bit); "puppet 5 Hz" is `puppet_5_sw50` (the 1.6 mm/s walker), "tripod2" is `puppet2_11_sw50` (the latest tripod2 at 11.1 Hz).

## the conclusion

**mostly a timing problem, with an amplitude problem under it; not slipping; direction only in the hind legs.**

- **timing.** the probe's legs move fore and aft, but the loading is not locked to that motion. of each foot's fore-aft travel (thorax
  frame), the share that is "useful" (backward while loaded, forward while off, minus the reverse) is **0.02-0.05** for pushexc x4
  (path-weighted over the six legs; the replay **0.67**). the probe lifts at the 42-67th percentile of each leg's fore-aft range and lands at
  the 42-78th; the replay lifts at the 9-27th (the back) and lands at the 61-94th (the front). the hind legs are reversed: their stance
  carries the foot forward (useful -0.11 to -0.21, sweep -0.14 to -0.44 mm/s) and only 41-49 % of their stances end behind where they began
  (replay 89-100 %).
- **amplitude.** the feet's fore-aft path is 3.4x shorter than the replay's (half the fore-aft travel per second, mean of six legs:
  2.2-2.3 mm/s against 7.7), and the stance stroke 3-6x shorter (0.10-0.25 mm against 0.36-0.78). the front knees move 9-18 deg within a
  stance against 37-43.
- **the product**, backward stance sweep per leg: **0.18-0.22 mm/s** against the replay's **4.30**, 21x. the body goes 0.41 mm/s against
  10.6, 26x. timing is the larger factor (0.67 / 0.035 = 19x against amplitude's 3.4x; they overlap, since the sweep is their product).
- **the push lever made the legs move more and did not phase the new motion.** from s6's base to pushexc x4 the fore-aft path grew 3.5x
  (0.64 -> 2.25 mm/s) while the useful share fell from 0.37 to 0.03, so the net sweep went down (0.24 -> 0.20 mm/s).
- **not slip.** his loaded feet slide at a median 1.6-3.9 mm/s in the world, less than the replay's feet (2.5-5.5). the rigid-body fit of
  the loaded feet (what the body would do if no foot slid) predicts 0.37-0.48 mm/s forward and the body does 0.24 in the same frames; the
  replay's feet predict 8.1 and the body does 10.3. the feet transmit about what they sweep. they do not sweep.
- **the turn** (s11): the left legs sweep back 0.90 mm/s summed, the right 0.17, and the right hind pushes forward; he turns right at
  -17.6 deg/s, **-315 deg over the window, nearly a full clockwise circle.** the "+39 deg net" in the render log is that turn wrapped into
  +-180 by `body_loop.py`'s printout (-321 + 360). s12 has less asymmetry (0.80 / 0.54) and a net turn of +1 deg.

## what the arrays carry

- `tarsal_force`: per ms per leg, the **vertical** (z) ground reaction on tarsus1-5, net of the 1 uN pad, clipped at 0. no horizontal
  component. `other_leg_force` is the same for coxa / femur / tibia.
- `leg_force`: per ms per leg, the **norm** of the whole leg's contact force (friction included), net of the pad. with the vertical parts it
  gives the horizontal **magnitude**, sqrt(|F|^2 - Fz^2) (pad added back to both, frames with more than 0.3 uN only); it gives no direction.
- `joints` every 10 ms (66 DOFs), `thorax` and `quat` every ms. the feet come from forward kinematics of the joints on the same model; the
  model's thorax frame is the identity at rest (x forward, y left, z up), so a foot's thorax-frame position is a function of the joint angles
  alone, and its world position uses the saved pose.
- stance / swing: the objective's fine rule (5 ms boxcar, <= 0.05 uN off, a swing is an off run >= 10 ms). AEP = the first 10 ms frame of a
  stance, PEP = the last. positions are relative to the leg's coxa, in mm.

## 1. the stance paths, per leg

AEP and PEP (x, y), mm from the coxa; + x forward, + y left. stance stroke = PEP - AEP (median over stances).

| run | leg | stances / s | stance ms | AEP x, y | PEP x, y | stroke dx, dy | stroke length | stances ending behind their start | swing dx | fore-aft range (p5-p95) |
|---|---|---|---|---|---|---|---|---|---|---|
| replay | lf | 9.8 | 50 | 1.12, 0.67 | 0.46, 0.82 | -0.75, +0.15 | 0.78 | 0.96 | +0.67 | 1.10 |
| | lm | 10.7 | 50 | 0.11, 1.32 | -0.51, 1.47 | -0.58, +0.12 | 0.64 | 0.85 | +0.58 | 1.13 |
| | lh | 6.5 | 94 | -1.04, 1.06 | -1.54, 0.76 | -0.53, -0.27 | 0.61 | 0.89 | +0.46 | 0.86 |
| | rf | 10.0 | 55 | 1.24, -0.34 | 0.63, -0.27 | -0.58, +0.12 | 0.66 | 1.00 | +0.60 | 0.87 |
| | rm | 10.4 | 50 | 0.32, -1.25 | 0.04, -1.37 | -0.31, -0.08 | 0.36 | 0.92 | +0.27 | 0.72 |
| | rh | 3.7 | 109 | -0.89, -0.78 | -1.49, -0.79 | -0.58, +0.04 | 0.60 | 1.00 | +0.57 | 0.79 |
| pushexc x4 s11 | lf | 3.5 | 175 | 1.16, 0.86 | 1.09, 0.92 | -0.09, +0.06 | 0.14 | 0.71 | +0.07 | 0.41 |
| | lm | 7.0 | 63 | 0.16, 1.58 | 0.06, 1.53 | -0.09, -0.05 | 0.22 | 0.84 | +0.09 | 0.50 |
| | lh | 5.3 | 83 | -0.62, 0.26 | -0.56, 0.12 | +0.01, -0.15 | 0.25 | 0.46 | -0.03 | 0.80 |
| | rf | 4.4 | 153 | 1.26, -0.84 | 1.22, -0.89 | -0.02, -0.04 | 0.12 | 0.61 | +0.01 | 0.37 |
| | rm | 4.1 | 109 | 0.15, -1.53 | 0.10, -1.48 | -0.07, +0.00 | 0.19 | 0.84 | +0.08 | 0.45 |
| | rh | 5.5 | 39 | -0.69, -0.40 | -0.67, -0.24 | +0.04, +0.09 | 0.19 | 0.41 | -0.03 | 0.92 |
| pushexc x4 s12 | lf | 4.3 | 142 | 1.22, 0.83 | 1.15, 0.89 | -0.04, +0.04 | 0.12 | 0.66 | +0.04 | 0.40 |
| | lm | 6.1 | 97 | 0.09, 1.58 | -0.08, 1.58 | -0.12, +0.02 | 0.25 | 0.84 | +0.15 | 0.57 |
| | lh | 6.8 | 63 | -0.76, 0.44 | -0.72, 0.29 | +0.03, -0.11 | 0.17 | 0.49 | -0.02 | 0.74 |
| | rf | 5.5 | 102 | 1.24, -0.82 | 1.20, -0.85 | -0.04, -0.02 | 0.10 | 0.69 | +0.04 | 0.37 |
| | rm | 5.0 | 96 | 0.16, -1.61 | 0.10, -1.55 | -0.06, +0.03 | 0.17 | 0.78 | +0.05 | 0.43 |
| | rh | 6.9 | 50 | -0.91, -0.46 | -0.92, -0.32 | +0.02, +0.14 | 0.22 | 0.46 | +0.00 | 0.85 |
| pushMN x2 s11 | lf | 5.1 | 126 | 1.09, 0.88 | 1.04, 0.89 | -0.03, +0.02 | 0.07 | 0.67 | +0.04 | 0.24 |
| | lm | 3.4 | 182 | 0.22, 1.63 | 0.15, 1.61 | -0.07, -0.01 | 0.22 | 0.62 | +0.10 | 0.81 |
| | lh | 5.6 | 89 | -1.27, 1.05 | -1.36, 0.95 | -0.08, -0.06 | 0.14 | 0.77 | +0.07 | 0.47 |
| | rf | 4.7 | 113 | 1.08, -0.87 | 1.02, -0.91 | -0.05, -0.03 | 0.10 | 0.71 | +0.05 | 0.30 |
| | rm | 6.7 | 59 | 0.37, -1.41 | 0.24, -1.46 | -0.09, -0.04 | 0.13 | 0.78 | +0.10 | 0.78 |
| | rh | 2.0 | 301 | -1.26, -1.14 | -1.39, -0.98 | -0.09, +0.14 | 0.23 | 0.83 | +0.11 | 0.53 |
| base (s6) s11 | lf | 7.0 | 54 | 1.11, 0.83 | 1.08, 0.85 | -0.02, +0.01 | 0.03 | 0.74 | +0.02 | 0.16 |
| | lm | 5.1 | 108 | 0.40, 1.37 | 0.35, 1.42 | -0.05, +0.04 | 0.07 | 0.92 | +0.04 | 0.15 |
| | lh | 4.9 | 107 | -1.13, 1.12 | -1.18, 1.12 | -0.06, -0.01 | 0.06 | 0.85 | +0.05 | 0.23 |
| | rf | 6.6 | 70 | 1.13, -0.83 | 1.09, -0.85 | -0.02, -0.02 | 0.04 | 0.75 | +0.03 | 0.15 |
| | rm | 7.7 | 47 | 0.41, -1.36 | 0.39, -1.39 | -0.02, -0.03 | 0.04 | 0.97 | +0.02 | 0.09 |
| | rh | 2.0 | 241 | -1.14, -1.13 | -1.26, -1.09 | -0.11, +0.03 | 0.13 | 0.89 | +0.11 | 0.26 |
| puppet 5 Hz | lf | 5.0 | 104 | 1.11, 0.88 | 0.98, 0.94 | -0.14, +0.05 | 0.16 | 0.89 | +0.12 | 0.90 |
| | lm | 5.1 | 100 | 0.43, 1.46 | 0.28, 1.62 | -0.15, +0.15 | 0.23 | 0.87 | +0.15 | 0.52 |
| | lh | 6.7 | 86 | -1.10, 1.14 | -1.36, 1.08 | -0.08, -0.04 | 0.18 | 0.73 | +0.17 | 0.66 |
| | rf | 4.8 | 82 | 1.11, -0.88 | 0.92, -0.97 | -0.18, -0.11 | 0.23 | 0.87 | +0.17 | 0.86 |
| | rm | 5.5 | 80 | 0.37, -1.45 | 0.09, -1.51 | -0.21, -0.04 | 0.24 | 0.89 | +0.22 | 0.62 |
| | rh | 1.1 | 514 | -1.22, -1.15 | -1.28, -1.10 | -0.13, +0.04 | 0.23 | 0.65 | +0.17 | 0.70 |
| tripod2 11 Hz | lf | 7.2 | 63 | 0.99, 0.73 | 0.82, 0.77 | -0.13, +0.03 | 0.19 | 0.84 | +0.15 | 0.63 |
| | lm | 4.1 | 114 | 0.20, 1.42 | 0.11, 1.51 | -0.06, +0.07 | 0.20 | 0.70 | +0.08 | 0.52 |
| | lh | 4.8 | 82 | -1.31, 1.02 | -1.31, 0.95 | -0.03, -0.04 | 0.17 | 0.57 | +0.03 | 0.42 |
| | rf | 7.8 | 36 | 1.02, -0.81 | 0.96, -0.84 | -0.05, -0.02 | 0.09 | 0.74 | +0.06 | 0.47 |
| | rm | 4.9 | 78 | 0.16, -1.28 | 0.07, -1.29 | -0.05, -0.02 | 0.19 | 0.64 | +0.07 | 0.59 |
| | rh | 0.6 | 917 | -1.49, -0.86 | -1.43, -0.91 | +0.03, -0.06 | 0.36 | 0.40 | -0.03 | 0.75 |

("stances ending behind their start" is also the share of stances whose AEP lies ahead of their PEP, the AEP/PEP order.)

- **the connectome arms' front and middle strokes point backward on median (one exception: s1's right front, +0.01 mm), but they are a
  tenth to a third as long as the replay's.** the replay's strokes are 0.36-0.78 mm; pushexc x4's front and middle 0.10-0.25, pushMN x2's 0.07-0.22, the base's
  0.03-0.07. even the scripted puppets reach only 0.09-0.24.
- **pushexc x4's hind feet are placed forward and tucked under him**: AEP lh (-0.62, +0.26) and rh (-0.69, -0.40) at s11 against the
  replay's (-1.04, +1.06) and (-0.89, -0.78); the pushMN and base arms keep the replay's hind placement (y 1.05-1.14). their stroke is
  mostly sideways toward the midline (dy -0.15 / +0.09 against dx +0.01 / +0.04; s12 the same), and forward on median.
- **the world slide during loading** (FK foot speed in the world between consecutive loaded 10 ms frames):

| run | median world foot speed while loaded, mm/s (lf lm lh rf rm rh) | share of loaded steps above 2 mm/s | world stroke / thorax-frame stroke |
|---|---|---|---|
| replay | 3.4 3.3 5.5 2.5 3.1 3.8 | 0.62-0.79 | 0.13-0.33 front and middle, 1.2-1.8 hind |
| pushexc x4 s11 | 1.6 3.9 1.8 2.1 3.5 3.1 | 0.41-0.76 | 0.55-1.38 |
| pushexc x4 s12 | 1.8 3.9 1.8 1.9 3.5 2.6 | 0.43-0.79 | 0.45-0.97 |
| pushMN x2 s11 | 1.3 2.5 1.4 1.4 2.0 1.5 | 0.29-0.59 | 0.62-1.34 |
| base (s6) s11 | 0.7 0.7 0.6 0.8 0.8 0.5 | 0.06-0.11 | 0.60-0.89 |
| puppet 5 Hz | 2.2 2.0 2.9 2.7 3.9 3.1 | 0.51-0.80 | 0.49-2.93 |

  the replay's own feet slide (a position-controlled replay on this body's contacts); they still carry him 10 mm/s because their stroke is
  long. the probe's world / thorax ratio near 1 is a small stroke (0.1-0.25 mm) against a slide of the same size, not a large slide: the
  absolute slide is below the replay's.

## 2. the push direction

the arrays carry no horizontal force component, so the direction of each leg's push cannot be read. what can be read:

| run | horizontal / vertical force magnitude while loaded (lf lm lh rf rm rh) | mean vertical load, uN |
|---|---|---|
| replay | 0.48 0.62 0.57 0.44 0.51 0.57 | 1.3 1.1 2.1 1.7 1.5 2.3 |
| pushexc x4 s11 | 0.42 0.60 0.46 0.45 0.61 0.48 | 2.7 1.4 1.6 2.0 1.5 0.8 |
| pushMN x2 s11 | 0.50 0.50 0.47 0.48 0.50 0.39 | 1.2 1.6 1.3 1.5 1.0 2.1 |
| base (s6) s11 | 0.49 0.44 0.33 0.45 0.53 0.31 | 0.7 1.1 1.1 0.7 0.6 1.7 |

the probe's feet carry the same horizontal traction per unit load as the replay's (0.42-0.61 against 0.44-0.62). he pushes horizontally as
hard as a walking fly; with no net motion, those pushes cancel between legs (legs pushing against each other). the proxy for direction is
the stance stroke above, and the stroke's rate: the backward sweep of each loaded foot in the thorax frame, mm/s:

| run | lf | lm | lh | rf | rm | rh | foot fore-aft velocity while loaded / while off, front legs |
|---|---|---|---|---|---|---|---|
| replay | 6.15 | 5.30 | 2.88 | 5.93 | 2.97 | 2.60 | -15.4 / +19.7 (lf) |
| pushexc x4 s11 | 0.31 | 0.82 | **-0.23** | 0.19 | 0.42 | **-0.44** | -0.37 / +0.96 |
| pushexc x4 s12 | 0.20 | 0.87 | **-0.27** | 0.24 | 0.44 | **-0.14** | -0.26 / +0.74 |
| pushMN x2 s11 | 0.25 | 0.50 | 0.50 | 0.28 | 0.76 | 0.19 | -0.38 / +0.62 |
| base (s6) s11 | 0.13 | 0.24 | 0.30 | 0.19 | 0.20 | 0.29 | -0.27 / +0.28 |
| puppet 5 Hz | 0.71 | 0.82 | 0.84 | 0.86 | 1.21 | 0.23 | -1.51 / -0.27 |

negative = the loaded foot moves forward relative to the body, a push backward on him. pushexc x4's hind legs do that in both seeds
(fore-aft velocity while loaded / off: lh +0.35 / -2.50, rh +1.43 / -1.74 at s11).

## 3. where in the fore-aft cycle the legs lift and land

percentile of each leg's own thorax-frame fore-aft position (0 = the back of its range, 1 = the front) at liftoff and touchdown, median over
stances; and the useful share of the foot's fore-aft path (+1 = all backward travel loaded and all forward travel off; 0 = unrelated;
-1 = reversed).

| run | lift pct (lf lm lh rf rm rh) | land pct | useful share | useful, path-weighted mean |
|---|---|---|---|---|
| replay | 0.11 0.13 0.27 0.09 0.21 0.25 | 0.72 0.61 0.83 0.74 0.65 0.94 | 0.90 0.77 0.34 0.91 0.65 0.28 | 0.67 |
| pushexc x4 s11 | 0.43 0.42 0.52 0.43 0.47 0.67 | 0.66 0.71 0.42 0.58 0.65 0.64 | 0.15 0.48 **-0.13** 0.09 0.26 **-0.21** | 0.02 |
| pushexc x4 s12 | 0.43 0.42 0.62 0.45 0.55 0.49 | 0.64 0.78 0.56 0.61 0.70 0.50 | 0.12 0.42 **-0.18** 0.14 0.26 **-0.11** | 0.05 |
| pushMN x2 s11 | 0.39 0.54 0.55 0.49 0.40 0.63 | 0.66 0.66 0.78 0.74 0.64 0.89 | 0.23 0.16 0.34 0.25 0.25 0.13 | 0.22 |
| base (s6) s11 | 0.46 0.39 0.56 0.37 0.26 0.59 | 0.64 0.81 0.80 0.65 0.59 0.94 | 0.19 0.48 0.45 0.33 0.49 0.37 | 0.37 |
| s1 best | 0.62 0.18 0.33 0.57 0.28 0.34 | 0.67 0.51 0.59 0.54 0.53 0.53 | 0.05 0.39 0.25 -0.01 0.29 0.14 | 0.19 |
| puppet 5 Hz | 0.61 0.33 0.35 0.51 0.24 0.64 | 0.87 0.76 0.65 0.85 0.69 0.73 | 0.06 0.26 0.30 0.13 0.35 0.05 | 0.18 |
| tripod2 11 Hz | 0.36 0.32 0.60 0.30 0.43 0.56 | 0.67 0.54 0.61 0.44 0.64 0.44 | 0.49 0.17 0.07 0.29 0.15 -0.01 | 0.20 |

- the replay lifts at the back and lands at the front, and 65-91 % of its front and middle feet's fore-aft travel is phased right.
- the probe lifts in the middle of the range and lands a little ahead of the middle: the stance covers a sliver of the range and whichever
  way the foot happens to be going. the front legs are loaded 77-88 % of the time with 102-175 ms stances and 0.37-0.41 mm of range: they
  mostly stand and jiggle.
- the hind legs are the one real "wrong phase": they land behind where they lift (lh s11 land 0.42, lift 0.52) and their useful share is
  negative in both seeds, while carrying the largest fore-aft range of his six legs (0.74-0.92 mm, the replay's 0.79-0.86). the hind legs
  have the amplitude; it runs backward.

## 4. the turn

the backward sweep per side (sum of the three legs' sweep rates, mm/s) and the yaw rate; + yaw = left (counter-clockwise from above):

| run | left | right | right - left | yaw deg/s | r (500 ms windows) | slope, deg/s per mm/s | fit yaw from the feet / actual |
|---|---|---|---|---|---|---|---|
| replay | 14.33 | 11.50 | -2.83 | -81.2 | -0.88 | -29.9 | -63.7 / -81.8 |
| pushexc x4 s11 | 0.90 | 0.17 | -0.74 | -17.6 | -0.38 | -14.5 | -9.1 / -18.7 |
| pushexc x4 s12 | 0.80 | 0.54 | -0.26 | +0.1 | -0.59 | -13.9 | -7.0 / -3.0 |
| pushMN x2 s11 | 1.24 | 1.23 | -0.02 | +0.5 | -0.65 | -15.3 | +1.9 / +0.4 |
| base (s6) s11 | 0.68 | 0.68 | 0.00 | +1.2 | -0.87 | -20.7 | +0.7 / +2.2 |
| s3 best | 1.19 | 0.36 | -0.83 | -4.3 | -0.59 | -16.3 | -3.3 / -2.3 |
| tripod2 11 Hz | 1.85 | 0.82 | -1.03 | -15.4 | -0.59 | -11.5 | -8.4 / -15.3 |

- r and slope: per 500 ms window, the yaw rate against (right - left) mean loaded-foot fore-aft velocity in the thorax frame (+ =
  forward, so the sign is opposite to the sweep columns). the sign holds everywhere: more backward sweep on the left turns him right. geometry predicts about -24 deg/s per mm/s of left-right
  sweep difference for feet 2.4 mm apart; the replay's slope is -30, the probe's -14 (noisy windows dilute it).
- pushexc x4 s11's turn comes from two legs: the left middle sweeps back at 0.82 mm/s against the right middle's 0.42, and the right hind
  sweeps forward at -0.44 (the left hind -0.23). the feet explain half of it (fit -9.1 against -18.7 deg/s); the rest is rotation the loaded
  feet slide through (the fit residual 2.9 mm/s, as large as the replay's 3.7).
- the turn over the whole window at s11 is **-315 deg** (heading -10 deg at 2.1 s, -187 at 10 s, -325 at 20 s): the "+39 deg" in the
  render's printout is `((yaw[-1] - yaw[w0] + 180) % 360) - 180`, one full circle hidden by the wrap. s12 swings to -63 deg by 10 s and
  back to -9. the two seeds disagree about the turn, not about the stroke.

## 5. which problem, and what a term for it would look like

| read | replay | pushexc x4 (s11 / s12) | pushMN x2 s11 | base s11 | puppet 5 Hz |
|---|---|---|---|---|---|
| speed along heading, mm/s | 10.63 | 0.41 / 0.42 | 0.68 | 0.48 | 1.61 |
| fore-aft path (half the foot's fore-aft travel per s), mean of 6 legs, mm/s | 7.72 | 2.28 / 2.22 | 1.82 | 0.62 | 4.03 |
| useful share, path-weighted | 0.67 | 0.02 / 0.05 | 0.22 | 0.37 | 0.18 |
| backward stance sweep, mean of 6 legs, mm/s | 4.30 | 0.18 / 0.22 | 0.41 | 0.23 | 0.78 |
| body speed the loaded feet predict / the body's, same frames, mm/s | 8.13 / 10.34 | 0.37 / 0.24, 0.48 / 0.23 | 0.55 / 0.71 | 0.35 / 0.47 | 1.61 / 0.40 |
| median world foot slide while loaded, mm/s | 2.5-5.5 | 1.6-3.9 | 1.3-2.5 | 0.5-0.8 | 2.0-3.9 |
| stance stroke, front / middle / hind, mm | 0.66-0.78 / 0.36-0.64 / 0.60-0.61 | 0.10-0.14 / 0.17-0.25 / 0.17-0.25 | 0.07-0.10 / 0.13-0.22 / 0.14-0.23 | 0.03-0.04 / 0.04-0.07 / 0.06-0.13 | 0.16-0.23 / 0.23-0.24 / 0.18-0.23 |

joint motion within a stance (max - min, median over stances, deg; lf lm lh rf rm rh):

| run | coxa pitch | femur | tibia |
|---|---|---|---|
| replay | 14 17 13 16 25 15 | 18 9 37 28 7 39 | 37 19 47 43 9 46 |
| pushexc x4 s11 | 22 3 11 20 4 5 | 22 14 12 21 14 8 | 10 25 10 18 26 10 |
| pushMN x2 s11 | 9 25 10 9 13 19 | 9 21 16 7 11 43 | 6 24 4 6 3 14 |
| base (s6) s11 | 6 7 9 9 1 10 | 3 11 11 4 8 20 | 2 3 2 2 1 5 |

- **timing, first.** the fore-aft motion exists (2.2 mm/s of path, 3.5x the base's) and its net useful share is 2-5 %: nearly as much of it
  is loaded going forward as going backward. the lift and land are not locked to the leg's fore-aft swing; in the hind legs they are
  locked the wrong way round.
- **amplitude, second.** even phased perfectly, 2.2-2.3 mm/s of path would sweep about half what the replay's feet actually sweep
  (4.3) and under a third of the replay's path (7.7). the missing
  range is at the knee of the front and hind legs (tibia within stance 10-18 deg against 37-47) and at the middle legs' coxae (3-4 deg
  against 17-25); the middle knees move more than the replay's (25-26 against 9-19) without a long stroke.
- **not slip.** the feet transmit roughly what they sweep (predicted 0.37-0.48, body 0.23-0.24 mm/s) and slide less than the replay's feet.
  a slip term would pay him for something he already does as well as the fly.
- **direction, only the hind legs of pushexc x4**: tucked under him (0.26-0.46 mm lateral of the coxa against 0.78-1.06) and stroking
  inward and forward.

a term, if one is wanted. speed stays the achievement and is the right target; the problem is that speed near zero carries no gradient
toward the thing that is missing. the read that separates the probe from the replay most, and still measures what walking achieves at the
foot rather than a pose, is the **per-leg backward stance sweep** (mm/s of loaded-foot travel toward the rear in the thorax frame; the
replay 2.6-6.2 per leg, the probe -0.44 to +0.87). it is the leg-by-leg decomposition of speed: equal to speed when the feet grip, blind to
how the step looks, and it charges a leg that pushes the wrong way (the hind legs here) instead of averaging it away. a form: mean over legs
of clip(sweep_leg / 4.3 mm/s, -1, 1), replacing part of the progress weight, not added beside it. it can be earned by feet that slide
backward under load, so it should sit with speed (for example min(sweep term, 2 x speed term)) rather than replace it. the useful share
(0.67 against 0.03) is the sharper discriminator but it scores the shape of the cycle, which the owner would rather not.

a hypothesis, not tested here: nothing in the solver's sets couples the lift rhythm to the fore-aft swing. the push lever raised extensors
and depressors at 21-25 Hz and the coxa still swings on its own clock. in the fly that coupling is load feedback onto the remotors and
depressors (campaniform sensilla); the sets hold the levators, the push excitors and the motor neurons, and none of the sensory-to-remotor
path.

## reproduce

    uv run python experiments/solver/review_paths_feet.py [--json out.json]

(forward kinematics only; no simulation.)
