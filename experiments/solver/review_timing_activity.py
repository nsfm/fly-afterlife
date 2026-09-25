"""review_timing_activity.py (docs/REVIEW_STANCE_TIMING.md, question 2, the activity half): where the candidate types are logged, how fast
they fire and whether they lock to the step. READ-ONLY, saved arrays only.

    uv run python experiments/solver/review_timing_activity.py

each cell is read against its own leg's step (its leg = the leg that takes most of its leg-MN synapses, brain_cord.npz): the body's own
swing (the objective's fine rule on tarsal_force) in the standing vectors (s10 best at seed 11 + the three re-test vectors at 13-15), the
imposed swing (kin_swing) in the listening arms (kd_ex_walk / kd_rel_walk, 30 s, DNg100 100 Hz) and their deaf controls. per type: Hz per
cell, swing/stance rate ratio, the vector strength of its spikes in the step cycle (0 = lift-off) against a rolled null (20 draws, 95th
percentile), and the mean phase (0-1)."""
from review_levers_common import *
import review_paths_feet as PF
rng = np.random.default_rng(0)
cleg = np.where(toMN.sum(1) > 0, toMN.argmax(1), -1); legby = {int(bid[i]): int(cleg[i]) for i in range(N)}
CAND = {
    "stance co-drivers (+ dep & rem)": ["IN01A015", "IN21A017", "IN01A020", "IN18B006", "INXXX032", "IN12A027", "IN18B038", "IN04B068", "IN20A.22A008", "IN01A016", "IN01A011"],
    "swing co-drivers (+ lev & pro)": ["IN17A052", "IN17A061", "IN04B074", "IN03A045", "IN19B012"],
    "lift -> promote transfer (+)": ["IN03A060", "IN03A071"],
    "lift -> remote transfer (wrong, +)": ["IN03A064", "IN04B017"],
    "the sets, standing": ["IN21A010", "IN03A004", "IN17A028", "IN21A022", "IN14A008", "IN13B013", "IN13B006", "IN13B004", "IN16B016", "IN19A008", "IN19A004", "IN12B003",
                            "IN17A001", "INXXX466", "IN16B036", "IN19A007", "IN09A002", "INXXX464", "IN20A.22A001", "IN19A010", "IN20A.22A007", "IN12A001", "IN02A003", "IN01A007", "IN03A001", "IN13A002", "IN13A006"],
}
def body_swing(prefix, kind):
    D = np.load(prefix + ".npz", allow_pickle=True)
    if kind == "kd": return D["kin_swing"].astype(bool)
    FT = D["tarsal_force"].astype(float); sm = np.stack([np.convolve(FT[:, i], np.ones(5) / 5, "same") for i in range(6)], 1); off = sm <= 0.05
    swm = np.zeros_like(off)
    for i in range(6):
        for a, b in PF.Y.runs(off[:, i]):
            if b - a >= 10: swm[a:b, i] = True
    return swm
def read(prefix, kind, t0=3000):
    C = np.load(prefix + ".cells.npz", allow_pickle=True); X = C["x_ms"]; xt = C["x_type"].astype(str); xb = C["x_bodyId"].astype(np.int64)
    SW = body_swing(prefix, kind); n = min(len(X), len(SW)); out = {}
    ph_leg, on_leg = [], []
    for j in range(6):
        sw = SW[:n, j]; on = np.flatnonzero(np.diff(sw.astype(int)) == 1) + 1; on = on[on >= t0]; on_leg.append(on)
    for t in sorted(set(xt)):
        m = np.flatnonzero(xt == t); spk_all, ins, ph = [], [], []; nsp = 0; nullz = np.zeros(20, complex); sw_ms = st_ms = 0; sw_sp = st_sp = 0
        for i in m:
            j = legby.get(int(xb[i]), -1)
            if j < 0: continue
            col = X[t0:n, i].astype(int); s = np.flatnonzero(col > 0) + t0; s = np.repeat(s, col[s - t0]); sw = SW[:n, j]; on = on_leg[j]
            sw_ms += sw[t0:n].sum(); st_ms += (~sw[t0:n]).sum(); sw_sp += sw[s].sum(); st_sp += (~sw[s]).sum()
            if len(on) < 3 or len(s) == 0: continue
            def phs(ss):
                k = np.searchsorted(on, ss, side="right") - 1; ok = (k >= 0) & (k < len(on) - 1); a = on[k[ok]]; b = on[k[ok] + 1]; return (ss[ok] - a) / (b - a)
            p = phs(s); ph.append(p)
            for d in range(20): nullz[d] += np.exp(2j * np.pi * phs((s - t0 + rng.integers(0, n - t0)) % (n - t0) + t0)).sum()
        ph = np.concatenate(ph) if ph else np.zeros(0); nsp = sw_sp + st_sp
        if nsp < 30: out[t] = dict(hz=nsp / ((n - t0) / 1000) / len(m), n=len(m), few=True); continue
        z = np.exp(2j * np.pi * ph).mean() if len(ph) else 0
        out[t] = dict(hz=nsp / ((n - t0) / 1000) / len(m), n=len(m), ratio=(sw_sp / max(sw_ms, 1)) / max(st_sp / max(st_ms, 1), 1e-9), vs=abs(z),
                      null=float(np.quantile(np.abs(nullz) / max(len(ph), 1), 0.95)), ph=float(np.angle(z) / (2 * np.pi) % 1), few=False)
    return out
RT = "experiments/solver/runs/retest_s10/PROBE_s10_{}_s{}"
STAND = [("world/body/loop/solver_best_s10_g001_c04", "body")] + [(RT.format(v, s), "body") for v in ("g001_c04", "g000_c02", "g002_c06") for s in (13, 14, 15)]
st = [read(p, k) for p, k in STAND]
kd = {nm: read("world/body/loop/" + nm, "kd") for nm in ("kd_ex_walk", "kd_ex_deaf", "kd_rel_walk", "kd_rel_deaf")}
def fmt(d):
    if d is None: return "not logged"
    if d["few"]: return f"{d['hz']:.1f} Hz (too few)"
    lk = "LOCK" if d["vs"] > d["null"] else "-"
    return f"{d['hz']:.1f} Hz, sw/st {d['ratio']:.2f}, VS {d['vs']:.2f}/{d['null']:.2f} {lk}, ph {d['ph']:.2f}"
def stand_fmt(t):
    ds = [s.get(t) for s in st]; ds = [d for d in ds if d]
    if not ds: return "not logged"
    ok = [d for d in ds if not d["few"]]
    if not ok: return f"{np.median([d['hz'] for d in ds]):.1f} Hz (too few)"
    return f"{np.median([d['hz'] for d in ds]):.1f} Hz, sw/st {np.median([d['ratio'] for d in ok]):.2f}, VS {np.median([d['vs'] for d in ok]):.2f} (locked {sum(d['vs'] > d['null'] for d in ok)}/{len(ds)}), ph {np.degrees(np.angle(np.mean([np.exp(2j*np.pi*d['ph']) for d in ok])))/360 % 1:.2f}"
for g, T in CAND.items():
    print(f"\n== {g}")
    print("| type | standing (10 runs, median) | listening, excitatory arm | its deaf control | listening, release arm | its deaf control |")
    for t in T:
        print(f"| {t} | {stand_fmt(t)} | {fmt(kd['kd_ex_walk'].get(t))} | {fmt(kd['kd_ex_deaf'].get(t))} | {fmt(kd['kd_rel_walk'].get(t))} | {fmt(kd['kd_rel_deaf'].get(t))} |")
