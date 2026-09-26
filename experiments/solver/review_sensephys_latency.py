"""review_sensephys_latency.py (docs/REVIEW_SENSES_PHYSICS.md, section 4): how fast a sense row reaches a motor pool in the cord as the body
loop runs it. READ-ONLY: the cord alone (no body), s11's best cord settings (experiments/body_loop.py's cord block: brain_cord.npz, wsyn 0.185,
noise 0.15, exact integration, --syn-rev 70:-5:-5 each, --pic smallflex:0.6234:3:3:50, the size CSV at gain / thr / noise 1, clip 20, the
tonic floor with the v2 leg rows, DNg100 at 30.255 Hz); writes nothing but its printout. ~15 s of cord, one thread.

    NUMBA_NUM_THREADS=1 uv run python experiments/solver/review_sensephys_latency.py

A. the delivery delay: one spike from one driven sensory cell, the noise off, the step at which its largest target's membrane first moves.
B. a rate step on one sense row (0 -> R Hz for 60 ms, then 0 for 140 ms; 120 trials, interleaved rows; 2 ms bins), the leg's motor pool rate per ms
   aligned to the step: the first ms the pool's rate exceeds its pre-step mean by 3 standard errors (and stays over for 3 ms), and the ms
   at which it reaches half of its 30-100 ms plateau change.
"""
from __future__ import annotations
import os, sys, argparse, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from review_timing_common import LEG6, POOLS, LEGOF          # chdirs to the repo root
sys.path.insert(0, "ref/flybrain/scripts"); sys.path.insert(0, "world"); sys.path.insert(0, "src")
from flysim import Params
from fastlif import FastFlyBrain
from fly_afterlife.receptors import Registry, ReceptorClass, Scaled, Hold, tonic_floor
from fly_afterlife.size import add_size_args, apply_size
from fly_afterlife.leg_senses import leg_cells, union

SEED = 11


def cord(noise=0.15):
    M = FastFlyBrain("brain_cord.npz", seed=SEED, params=Params(mv_per_synapse=0.185, noise=noise)); M.integrate = "exact"
    M.set_syn_rev("70:-5:-5", "each"); M.set_pic("smallflex:0.6234:3:3:50")
    ap = argparse.ArgumentParser(); add_size_args(ap); a = ap.parse_args([])
    a.size_gain = a.size_thr = a.size_noise = 1.0; a.size_clip = 20.0; a.size_from = "experiments/solver/runs/s11/SOLVER_s11_best.csv"; apply_size(M, a)
    return M


def main():
    mty = None
    # ---- A. delivery delay
    M = cord(noise=0.0); mty = M.type.astype(str); LS = leg_cells(M.bodyId)
    src = int(LS["lm"]["hair_plate_45"][0]); tg = M._out_tgt[M._out_ptr[src]:M._out_ptr[src + 1]]; w = M._out_w[M._out_ptr[src]:M._out_ptr[src + 1]]; tgt = int(tg[np.argmax(w)])
    M.driven[:] = False; M.driven[src] = True; M._driven_idx = np.flatnonzero(M.driven); M.reset(); vlog = []; spk_at = None
    for t in range(12):
        M.drive_hz[src] = 1e6 if t == 3 else 0.0; M.step()
        if src in M.last_idx and spk_at is None: spk_at = t
        vlog.append(float(M.v[tgt]))
    moved = next(t for t in range(12) if abs(vlog[t]) > 1e-6)
    print(f"A. one SNpp45 spike (lm, cell {src}) at step {spk_at}; its largest target ({mty[tgt]}, {w.max() / M.p.mv_per_synapse:.0f} synapse units) first moves at step {moved}: "
          f"delivery {moved - spk_at} steps of 1 ms (flysim syn_delay_ms 1.8 -> {len(M._dly)} slots); v peaks at step {int(np.argmax(vlog))} ({max(vlog):.3f} mV)")
    # ---- B. rate steps on a live cord
    M = cord(); REG = Registry()
    WALK = np.flatnonzero((mty == "DNg100") & (M.sc.astype(str) == "descending_neuron")); REG.add(ReceptorClass("walk", WALK, Scaled(30.255), lambda st: st["walk_gain"]))
    _fl = tonic_floor(M, REG); _cs = union(LS, ("campaniform", "untyped")); _quiet = union(LS, ("club", "hook_39", "hook_41", "co_unclassified"))
    for rc in _fl:
        if rc.name == "floor_leg_proprio": rc.cells = _cs; rc.transducer.hz = 15.0
    REG.classes.insert(len(_fl), ReceptorClass("floor_leg_quiet", _quiet, Hold(0.0), lambda st: True))
    TESTS = [("hp45 lm -> lm rem", LS["lm"]["hair_plate_45"], 30.0, "lm", "rem"), ("hook_41 rm -> rm dep", LS["rm"]["hook_41"], 100.0, "rm", "dep"),
             ("untyped lh -> lh pro", LS["lh"]["untyped"], 30.0, "lh", "pro")]
    for name, cells, hz, _, _ in TESTS: REG.add(ReceptorClass(name, cells, Hold(hz), (lambda nn: (lambda st: st["on"] == nn))(name)))
    M.driven[:] = False
    for cl in M.SENSORY_CLASSES: M.driven[M.cls == cl] = True
    for rc in REG.classes: M.driven[rc.cells] = True
    M._driven_idx = np.flatnonzero(M.driven); M.reset()
    legof_i = np.array([LEGOF.get(int(b), "") for b in M.bodyId]); pool = {(l, p): np.flatnonzero((legof_i == l) & np.isin(mty, POOLS[p])) for l in LEG6 for p in POOLS}
    T_WARM, PER, ON, NTR = 2000, 200, 60, 120; n_ms = T_WARM + PER * NTR * len(TESTS); rec = {name: [] for name, *_ in TESTS}
    X = np.zeros((n_ms, len(TESTS)), np.float32)
    for ms in range(n_ms):
        t = ms / 1000.0; st = {"walk_gain": min(1.0, max(0.0, (t - 1.0) / 1.0)), "on": None}
        if ms >= T_WARM:
            k = (ms - T_WARM) // PER; ph = (ms - T_WARM) % PER; ti = k % len(TESTS)
            if ph < ON: st["on"] = TESTS[ti][0]
        REG.apply(M, st, t, 0.001); M.step(); idx = M.last_idx
        for j, (name, cells, hz, l, p) in enumerate(TESTS): X[ms, j] = np.isin(pool[(l, p)], idx).sum()
    print(f"\nB. rate steps on the live cord (DNg100 30.255 Hz, s11's cord settings; {NTR} trials each, 0 -> R Hz for {ON} ms then 0 for {PER - ON})")
    print("  test                      cells  R Hz   pool cells  pre Hz/cell  plateau Hz/cell  first ms > 3 SE (2 bins)  half-rise ms (3-bin mean)  first sensory spike (mean 1 / (n R)), ms")
    for j, (name, cells, hz, l, p) in enumerate(TESTS):
        ons = [T_WARM + PER * (k) for k in range(NTR * len(TESTS)) if k % len(TESTS) == j]
        tr = np.array([X[o - 40:o + 60, j] for o in ons]).reshape(len(ons), 50, 2).sum(2) / max(len(pool[(l, p)]), 1) * 500.0   # Hz per cell, 2 ms bins
        mu = tr.mean(0); base = mu[:20].mean(); bse = tr[:, :20].mean(1).std() / np.sqrt(len(ons)); binse = tr[:, :20].std() / np.sqrt(len(ons)); plat = mu[35:50].mean(); d_ = plat - base
        sgn = np.sign(d_) if d_ != 0 else 1.0; y = sgn * (mu[20:] - base); ys = np.convolve(y, np.ones(3) / 3, "same"); thr = 3 * binse
        first = next((2 * t for t in range(len(y) - 2) if (y[t:t + 2] > thr).all()), None); half = next((2 * t for t in range(len(ys)) if ys[t] >= 0.5 * abs(d_)), None)
        print(f"  {name:24s} {len(cells):5d} {hz:5.0f}   {len(pool[(l, p)]):5d}      {base:8.2f}      {plat:8.2f}          {first if first is not None else '-':>4}          {half if half is not None else '-':>4}          {1000.0 / (len(cells) * hz):.2f}")


if __name__ == "__main__":
    main()
