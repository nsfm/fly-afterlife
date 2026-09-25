"""review_timing_dng100.py (docs/REVIEW_STANCE_TIMING.md, question 3): does DNg100 reach the lift axis (levators / depressors) and the
fore-aft axis (promotors / remotors) through different paths. READ-ONLY, the graph only.

    uv run python experiments/solver/review_timing_dng100.py

per pool and leg: DNg100's direct synapses, and its two-step signed drive through interneurons X (w(DNg100, X) x sign(X) x w(X, pool),
summed over both DNg100 cells), split by the intermediate. the overlap of two pools' two-step paths = the share of the smaller pool's
two-step drive that runs through intermediates which also reach the other pool (weighted by min of the two). the intermediates named
by class (review_timing_wiring's: right = co-targets lev & pro or dep & rem; wrong = lev & rem or dep & pro)."""
from review_levers_common import *
dn = np.flatnonzero(ty == "DNg100")
P4 = {"lev": "levators", "dep": "depressors", "pro": "promotors", "rem": "remotors", "tfl": "Ti flexors", "tex": "Ti extensors"}
Wd = np.zeros(N); e = np.isin(pre, dn); np.add.at(Wd, post[e], w[e])            # DNg100 -> every cell
def onto(pn):
    m = isMN & (pool == pn); A = np.zeros((N, 6)); ee = m[post]; np.add.at(A, pre[ee], w[ee, None] * np.eye(6)[leg[post[ee]]]); return A
S = {k: onto(v) for k, v in P4.items()}
X = ~isMN & ~isSens & (Wd > 0)
print(f"DNg100: {len(dn)} cells, {int(Wd.sum())} output synapses in the cord onto {int((Wd > 0).sum())} cells; onto leg MNs directly: {int(Wd[isMN].sum())}")
two = {p: (Wd[:, None] * sg[:, None] * S[p]) * X[:, None] for p in P4}           # per intermediate, per leg
print("\n| pool | direct syn (all legs) | two-step net signed (E part / I part), all legs | per leg net lf lm lh rf rm rh | top intermediates (net signed, both legs summed) |")
for p in P4:
    d = sum(Wd[i] for i in np.flatnonzero(isMN & (pool == P4[p])))
    T = two[p].sum(1); E = T[T > 0].sum(); I = T[T < 0].sum()
    bytype = {}
    for i in np.flatnonzero(T != 0): bytype[ty[i]] = bytype.get(ty[i], 0) + T[i]
    top = sorted(bytype.items(), key=lambda kv: -abs(kv[1]))[:6]
    print(f"| {p} | {d:.0f} | {T.sum():+.0f} ({E:+.0f} / {I:+.0f}) | " + " ".join(f"{x:+.0f}" for x in two[p].sum(0)) + " | " + ", ".join(f"{t} {v:+.0f}" for t, v in top) + " |")
def overlap(a, b):
    A = np.abs(two[a]).sum(1); B = np.abs(two[b]).sum(1); both = (A > 0) & (B > 0)
    return np.minimum(A, B)[both].sum() / min(A.sum(), B.sum())
print("\npath overlap (share of the smaller two-step drive through intermediates that reach both pools):")
for a, b in [("lev", "pro"), ("lev", "rem"), ("dep", "rem"), ("dep", "pro"), ("lev", "dep"), ("pro", "rem"), ("tfl", "pro")]:
    print(f"  {a}-{b}: {overlap(a, b):.2f}")
# DNg100 onto the couplers
right = np.minimum(S["lev"], S["pro"]) + np.minimum(S["dep"], S["rem"]); wrong = np.minimum(S["lev"], S["rem"]) + np.minimum(S["dep"], S["pro"])
cand = ~isMN & ~isSens
ri = (right.sum(1) > wrong.sum(1)) & (right.sum(1) >= 20) & cand; wi = (wrong.sum(1) > right.sum(1)) & (wrong.sum(1) >= 20) & cand
print(f"\nDNg100 onto the couplers: onto cells whose co-targets are mostly right (>= 20 syn): {Wd[ri].sum():.0f} syn onto {int((ri & (Wd > 0)).sum())} of {int(ri.sum())} cells;"
      f" mostly wrong: {Wd[wi].sum():.0f} syn onto {int((wi & (Wd > 0)).sum())} of {int(wi.sum())} cells")
# the two-step drive to each pool that runs through right vs wrong couplers
for p in P4:
    T = two[p].sum(1); print(f"  {p}: two-step through right couplers {T[ri].sum():+.0f}, through wrong couplers {T[wi].sum():+.0f}, through the rest {T[~ri & ~wi].sum():+.0f}")
# path length: the shortest hop count from DNg100 to each pool (BFS on the unsigned graph, >= 5 synapse edges)
import scipy.sparse as sp
keep = w >= 5; A = sp.csr_matrix((np.ones(keep.sum()), (pre[keep], post[keep])), shape=(N, N))
dist = np.full(N, -1); dist[dn] = 0; front = np.zeros(N, bool); front[dn] = True; k = 0
while front.any() and k < 6:
    k += 1; nxt = (A.T @ front.astype(float)) > 0; nxt &= dist < 0; dist[nxt] = k; front = nxt
print("\nhops from DNg100 to each pool's cells (edges >= 5 synapses): median (min-max) per pool")
for p in P4:
    m = isMN & (pool == P4[p]); d = dist[m]; d = d[d >= 0]
    print(f"  {p}: {np.median(d):.0f} ({d.min()}-{d.max()}), n {m.sum()}" if len(d) else f"  {p}: unreached")
