"""review_sensephys_signals.py (docs/REVIEW_SENSES_PHYSICS.md): what the physics hands the leg senses, read from saved arrays only.
READ-ONLY: no simulation, writes nothing but its printout.

    uv run python experiments/solver/review_sensephys_signals.py

runs: s11's best (the standing vector: --adhesion contact --load-from tarsi, cord in the loop), kd_ex_walk (the listening rig: a real
fly's recorded angles imposed by position control, the same pads and floor), kin_replay (the same replay, no cord at all). every rate
is rebuilt with experiments/body_loop.py's own formulas (the per-ms loop, lines 498-513): Fsm = 0.8 Fsm + 0.2 F, dF = (Fsm - prevF) x 1000,
load = 15 x clip(F / F_stand, 0, 2) on the RAW F, untyped (unload) = 15 x clip(-dF x 0.05 / F_stand, 0, 2), tact on F > 0.05 with a 30 ms
x5 burst from each rising edge, claw from knee + (knee_neutral - 90), hook from the knee differenced per ms, hair plates from the coxa
pitch (saved per 10 ms, so held 10 ms here).
"""
from __future__ import annotations
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from review_timing_common import LEG6          # chdirs to the repo root

F_STAND = 10.05 / 6.0; T0 = 2000
KNEE_N = {"f": 78.0, "m": 103.0, "h": 101.0}; COXA_N = {"f": 28.0, "m": -106.0, "h": -154.0}
RUNS = [("s11 best (standing)", "world/body/loop/solver_best_s11_g008_c07", "fine"),
        ("kd_ex_walk (listening)", "world/body/loop/kd_ex_walk", "kd"),
        ("kin_replay (no cord)", "world/body/loop/kin_replay", "fine")]
c01 = lambda x, hi=1.0: np.clip(x, 0.0, hi)


def fine_swing(FT):
    """the objective's fine rule: 5 ms boxcar <= 0.05 uN = off, runs >= 10 ms."""
    sm = np.stack([np.convolve(FT[:, i], np.ones(5) / 5, "same") for i in range(6)], 1); off = sm <= 0.05; sw = np.zeros_like(off)
    for i in range(6):
        x = np.concatenate([[0], off[:, i].astype(int), [0]]); a = np.flatnonzero(np.diff(x) == 1); b = np.flatnonzero(np.diff(x) == -1)
        for a_, b_ in zip(a, b):
            if b_ - a_ >= 10: sw[a_:b_, i] = True
    return sw


def body_loop_rates(FT):
    """Fsm, dF, the unload row, the load row, tact: body_loop's recursion exactly (F already net of the pad and >= 0)."""
    n = len(FT); Fsm = np.zeros_like(FT); dF = np.zeros_like(FT); prev = np.zeros(6)
    for t in range(n):
        Fsm[t] = FT[t] if t == 0 else 0.8 * Fsm[t - 1] + 0.2 * FT[t]
        dF[t] = (Fsm[t] - prev) * 1000.0 if t else 0.0; prev = Fsm[t]
    unload = 15.0 * c01(-dF * 0.05 / F_STAND, 2.0); load = 15.0 * c01(FT / F_STAND, 2.0)
    on = FT > 0.05; tact = np.zeros_like(FT)
    for i in range(6):
        last = -10 ** 9
        for t in range(n):
            if on[t, i] and (t == 0 or not on[t - 1, i]): last = t
            tact[t, i] = (100.0 if t - last < 30 else 20.0) if on[t, i] else 0.0
    return Fsm, dF, unload, load, tact


def main():
    print("the smoothing: Fsm = 0.8 Fsm + 0.2 F per ms is a first-order low-pass with tau = -1 / ln 0.8 = %.2f ms (63 %% at %.1f ms, 90 %% at %.1f ms; "
          "group delay at DC 0.8 / 0.2 = 4 ms); it feeds dF only: the load row reads the raw F" % (-1 / np.log(0.8), -1 / np.log(0.8), np.log(0.1) / np.log(0.8)))
    for name, pre, kind in RUNS:
        D = np.load(pre + ".npz", allow_pickle=True); FT = np.nan_to_num(D["tarsal_force"].astype(float)); n = len(FT)
        knee = D["knee"].astype(float); J = D["joints"].astype(float); jn = list(D["joint_names"].astype(str))
        sw = D["kin_swing"].astype(bool) if kind == "kd" else fine_swing(FT)
        Fsm, dF, unload, load, tact = body_loop_rates(FT)
        s = slice(T0, n); dur = (n - T0) / 1000.0
        print(f"\n=== {name}: {pre} ({dur:.0f} s after the warm-up; swing by {'the imposed foot motion (kin_swing)' if kind == 'kd' else 'the fine rule on tarsal_force'})")
        hdr = "  " + " " * 44 + " ".join(f"{l:>7s}" for l in LEG6); print(hdr)
        row = lambda lab, v, f="{:7.2f}": print(f"  {lab:44s}" + " ".join(f.format(x) for x in v))
        on = FT > 0.05
        steps = [int((np.diff(sw[s, i].astype(int)) == 1).sum()) / dur for i in range(6)]
        flips = [int(np.abs(np.diff(on[s, i].astype(int))).sum()) / dur for i in range(6)]
        rises = [int((np.diff(on[s, i].astype(int)) == 1).sum()) / dur for i in range(6)]
        row("steps/s (swing onsets)", steps, "{:7.1f}"); row("contact flips/s at 0.05 uN (pad_on, tact)", flips, "{:7.0f}"); row("touchdowns/s (tact burst restarts)", rises, "{:7.0f}")
        st = ~sw[s]
        row("stance: mean F, uN", [FT[s][st[:, i], i].mean() for i in range(6)])
        row("stance: ms at F <= 0.05 (flicker), %", [100 * (~on[s][st[:, i], i]).mean() for i in range(6)], "{:7.1f}")
        row("stance: median |F(t) - F(t-1)| / mean F, %", [100 * np.median(np.abs(np.diff(FT[s][:, i])[st[1:, i]])) / max(FT[s][st[:, i], i].mean(), 1e-9) for i in range(6)], "{:7.1f}")
        row("swing: ms with F > 0.05 (touches in air), %", [100 * on[s][sw[s][:, i], i].mean() for i in range(6)], "{:7.1f}")
        # the lift-off in dF: the untyped unload row around each swing onset
        pre_m, mid_m, sw_m, frac_pre, snr = [], [], [], [], []
        for i in range(6):
            x = sw[:, i].astype(int); ons = np.flatnonzero(np.diff(x) == 1) + 1; ons = ons[(ons > T0 + 60) & (ons < n - 30)]
            u = unload[:, i]; win = np.zeros(n, bool)
            for o in ons: win[o - 50:o + 5] = True
            stance = ~sw[:, i]; stance[:T0] = False; mid = stance & ~win
            pre_m.append(u[win].mean() if win.any() else np.nan); mid_m.append(u[mid].mean() if mid.any() else np.nan); sw_m.append(u[sw[:, i] & (np.arange(n) >= T0) & ~win].mean())
            tot = u[T0:].sum(); frac_pre.append(100 * u[win].sum() / tot if tot > 0 else np.nan)
            ev = np.array([dF[o - 30:o, i].min() for o in ons]) if len(ons) else np.array([np.nan]); snr.append(np.nanmedian(-ev) / max(np.std(dF[mid, i]), 1e-9))
        row("unload row: Hz in the 50 ms before lift-off", pre_m, "{:7.1f}"); row("unload row: Hz in stance outside that window", mid_m, "{:7.1f}"); row("unload row: Hz in swing outside it", sw_m, "{:7.1f}")
        row("unload row: % of its spikes in that window", frac_pre, "{:7.0f}"); row("lift-off dF dip / sd(dF) in mid-stance", snr, "{:7.1f}")
        row("dF: sd in mid-stance, uN/s", [np.std(dF[T0:, i][~sw[T0:, i]]) for i in range(6)], "{:7.0f}"); row("unload row saturated (30 Hz), % of ms", [100 * (unload[s][:, i] >= 29.99).mean() for i in range(6)], "{:7.1f}")
        # the load row: its power above 25 Hz (flicker) as a share of its variance
        hf = []
        for i in range(6):
            y = load[s][:, i] - load[s][:, i].mean(); P = np.abs(np.fft.rfft(y)) ** 2; f = np.fft.rfftfreq(len(y), 1e-3); hf.append(100 * P[f > 25].sum() / max(P[1:].sum(), 1e-12))
        row("load row: variance above 25 Hz, %", hf, "{:7.0f}")
        row("tact: mean Hz (100 Hz burst share %)", [tact[s][:, i].mean() for i in range(6)], "{:7.1f}"); row("tact: share of time in the x5 burst, %", [100 * (tact[s][:, i] >= 99).mean() for i in range(6)], "{:7.1f}")
        # the knee and the claw's null: the saved knee (flexion from neutral) against the joints array's tibia pitch
        kn = []; ft90 = []; flexpast = []
        for i, l in enumerate(LEG6):
            tib = J[:, jn.index(f"{l}_trochanterfemur->{l}_tibia:pitch")]; kk = knee[::10, i][: len(tib)]
            kn.append(np.median(tib[T0 // 10:] - kk[T0 // 10:])); ftang = 180.0 - (KNEE_N[l[1]] + knee[s][:, i]); ft90.append(np.median(ftang)); flexpast.append(100 * (ftang < 90).mean())
        row("knee_neutral from the arrays (tibia pitch - knee), deg", kn, "{:7.2f}"); row("femur-tibia angle median, deg (180 = straight)", ft90, "{:7.1f}")
        row("time flexed past 90 deg (flexion claw on), %", flexpast, "{:7.1f}")
        om = np.zeros_like(knee); om[1:] = np.diff(knee, axis=0) * 1000.0
        row("hook: |knee velocity| median, deg/s", [np.median(np.abs(om[s][:, i])) for i in range(6)], "{:7.0f}"); row("hook: |knee velocity| p95, deg/s", [np.percentile(np.abs(om[s][:, i]), 95) for i in range(6)], "{:7.0f}")
        row("hook: ms at |w| >= 300 (a hook saturated), %", [100 * (np.abs(om[s][:, i]) >= 300).mean() for i in range(6)], "{:7.1f}")
        row("hook: w sign flips per s (|w| > 30 deg/s on both ms)", [((np.sign(om[s][1:, i]) != np.sign(om[s][:-1, i])) & (np.abs(om[s][1:, i]) > 30) & (np.abs(om[s][:-1, i]) > 30)).sum() / dur for i in range(6)], "{:7.0f}")
        # the coxa pitch against its neutral and the +-45 limit
        cx = np.stack([J[:, jn.index(f"c_thorax->{l}_coxa:pitch")] - COXA_N[l[1]] for l in LEG6], 1); c_ = cx[T0 // 10:]
        row("coxa pitch - neutral at t = 0 (settled), deg", cx[0]); row("coxa pitch - neutral at t = 2 s, deg", cx[T0 // 10])
        row("coxa pitch - neutral p5, deg", np.percentile(c_, 5, 0), "{:7.1f}"); row("coxa pitch - neutral p50, deg", np.percentile(c_, 50, 0), "{:7.1f}"); row("coxa pitch - neutral p95, deg", np.percentile(c_, 95, 0), "{:7.1f}")
        row("coxa past the +-45 limit, % of time", 100 * (np.abs(c_) > 45).mean(0), "{:7.1f}"); row("coxa max past the limit, deg", np.maximum(np.abs(c_).max(0) - 45, 0), "{:7.1f}")
        row("hp45 (split: protracted side) on, % of time", 100 * (c_ < 0).mean(0), "{:7.1f}"); row("hp (both sides) mean Hz", (30 * c01(np.abs(c_) / 45)).mean(0), "{:7.1f}")
        if kind == "kd":   # the sign: + pitch moves the foot back (body_dof_signs.json); against the foot's own fore-aft motion in the thorax frame
            fx = D["kin_foot"][:, :, 0].astype(float); vx = np.diff(fx[::10][: len(cx)], axis=0); dcx = np.diff(cx, axis=0); k0 = T0 // 10
            row("corr(d pitch, d foot x) per 10 ms (expect < 0)", [np.corrcoef(dcx[k0:, i], vx[k0:, i])[0, 1] for i in range(6)], "{:7.2f}")
            tgt = D["target"].astype(float); tc = np.stack([tgt[:, jn.index(f"c_thorax->{l}_coxa:pitch")] - COXA_N[l[1]] for l in LEG6], 1)[k0:]
            row("replay target coxa - neutral p50, deg", np.nanpercentile(tc, 50, 0), "{:7.1f}"); row("replay target at the +-45 bound, % of time", 100 * (np.abs(tc) > 44.9).mean(0), "{:7.1f}")


def alternatives():
    """what a slower smoothing would give the unload row, and what a debounce would give touch (not in body_loop; the recommendation's check)."""
    print("\nalternatives (not in body_loop): the unload row with Fsm = (1 - a) Fsm + a F at other a, and touchdowns with a debounce")
    for name, pre, kind in RUNS:
        D = np.load(pre + ".npz", allow_pickle=True); FT = np.nan_to_num(D["tarsal_force"].astype(float)); n = len(FT)
        sw = D["kin_swing"].astype(bool) if kind == "kd" else fine_swing(FT); print(f"  {name}")
        for a in (0.2, 0.1, 0.05):
            Fsm = np.zeros_like(FT); Fsm[0] = FT[0]
            for t in range(1, n): Fsm[t] = (1 - a) * Fsm[t - 1] + a * FT[t]
            dF = np.zeros_like(FT); dF[1:] = np.diff(Fsm, axis=0) * 1000.0; u = 15.0 * c01(-dF * 0.05 / F_STAND, 2.0); con, frac = [], []
            for i in range(6):
                ons = np.flatnonzero(np.diff(sw[:, i].astype(int)) == 1) + 1; ons = ons[(ons > T0 + 60) & (ons < n - 30)]; win = np.zeros(n, bool)
                for o in ons: win[o - 50:o + 5] = True
                mid = ~sw[:, i] & ~win; mid[:T0] = False; con.append(u[win, i].mean() / max(u[mid, i].mean(), 1e-9)); frac.append(100 * u[win, i].sum() / max(u[T0:, i].sum(), 1e-9))
            print(f"    a = {a:4.2f} (tau {-1 / np.log(1 - a):4.1f} ms): unload Hz before lift-off / in the rest of stance " + " ".join(f"{x:5.2f}" for x in con) + "; % of its spikes before lift-off " + " ".join(f"{x:4.0f}" for x in frac))
        for db in (0, 5, 10):
            on = FT > 0.05; td = []
            for i in range(6):
                x = on[T0:, i]; cnt = 0; last_off = -10 ** 9; state = False
                for t in range(len(x)):
                    if x[t] and not state and (t - last_off) >= db: cnt += 1; state = True
                    elif not x[t] and state: state = False; last_off = t
                td.append(cnt / ((n - T0) / 1000.0))
            print(f"    touchdowns/s with a {db:2d} ms off-debounce: " + " ".join(f"{x:5.1f}" for x in td) + f"   (steps/s " + " ".join(f"{int((np.diff(sw[T0:, i].astype(int)) == 1).sum()) / ((n - T0) / 1000.0):4.1f}" for i in range(6)) + ")")

        for on_thr, off_ms in ((0.5, 10), (0.5, 20), (0.84, 20)):
            td = []
            for i in range(6):
                x = FT[T0:, i]; cnt = 0; state = False; low = 0
                for t in range(len(x)):
                    if not state and x[t] > on_thr: state = True; cnt += 1; low = 0
                    elif state: low = low + 1 if x[t] <= 0.05 else 0; state = low < off_ms
                td.append(cnt / ((n - T0) / 1000.0))
            print(f"    touchdowns/s with hysteresis (on > {on_thr} uN, off after {off_ms} ms <= 0.05): " + " ".join(f"{x:5.1f}" for x in td))


if __name__ == "__main__":
    main(); alternatives()
