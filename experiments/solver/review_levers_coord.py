"""review_levers_coord.py (docs/REVIEW_SOLVER_LEVERS.md, question 1): which cord cell types carry the phase of one leg to another leg's
motor pools, from brain_cord.npz alone. READ-ONLY, no simulation.

    uv run python experiments/solver/review_levers_coord.py

per cell X (vnc_intrinsic or ascending, not a MN, not sensory):
  out[leg]   = synapses onto that leg's MNs + onto that leg's leg-local premotor cells (the census rule)
  pout[leg]  = X's signed push toward SWING on that leg: sign(X) x [(swing MN - stance MN synapses) + sum over premotor targets P of
               w(X, P) x sP(P, leg)], sP = P's own signed (swing - stance) share of its leg-MN output. swing = levators + promotors,
               stance = depressors + remotors (the body's role map)
  pin[leg]   = the swing phase of that leg arriving at X: sum over premotor inputs P of w(P, X) x sign(P) x sP(P, leg), as a share of
               X's whole input (so pin in [-1, 1]: +: X is excited while that leg swings)
  K[a -> b]  = pin[a] x pout[b]: X's crossed coupling from leg a to leg b in synapses; > 0 in phase (a swings -> b swings), < 0 antiphase
  bilateral  = per segment, when pout[left] and pout[right] have opposite signs, min(|pout|): X alone pushes one side to swing and the
               other to stance (antiphase by output, no phase input needed)
"""
from review_levers_common import *
import scipy.sparse as sp

W = sp.csr_matrix((w, (pre, post)), shape=(N, N))
Wl = sp.csr_matrix((w * (pleg[post] >= 0), (pre, post)), shape=(N, N))
cand = ((sc == "vnc_intrinsic") | (sc == "ascending_neuron")) & ~isMN
PMleg = np.zeros((N, 6)); PMleg[local, pleg[local]] = 1.0
out = toMN + Wl @ PMleg
pout = sg[:, None] * ((toSW - toST) + W @ sP)
tin = np.asarray(W.sum(0)).ravel()
pin = (W.T @ (sg[:, None] * sP)) / np.maximum(tin, 1)[:, None]
K = pin[:, :, None] * pout[:, None, :]          # [cell, from a, to b]
L = {l: i for i, l in enumerate(LEG6)}
CONTRA = [("lf", "rf"), ("lm", "rm"), ("lh", "rh")]
IPSI = [("lf", "lm"), ("lm", "lh"), ("rf", "rm"), ("rm", "rh")]
def pairK(x, pairs):
    v = np.zeros(len(x) if np.ndim(x) else 1)
    return sum(K[x, L[a], L[c]] + K[x, L[c], L[a]] for a, c in pairs)
Kc = pairK(np.arange(N), CONTRA); Ki = pairK(np.arange(N), IPSI)
Kc_obj = pairK(np.arange(N), [("lf", "rf"), ("lm", "rm")])
bil = sum(np.where(pout[:, L[a]] * pout[:, L[c]] < 0, np.minimum(abs(pout[:, L[a]]), abs(pout[:, L[c]])), 0.0) for a, c in CONTRA)
outL = out[:, :3].sum(1); outR = out[:, 3:].sum(1)
# census flow (world/interleg.csv), by bodyId
cen = {int(r["bodyId"]): r for r in csv.DictReader(open("world/interleg.csv"))}

types = sorted(set(ty[cand]))
rows = []
for t in types:
    m = np.flatnonzero(cand & (ty == t))
    if out[m].sum() < 200: continue
    r = dict(t=t, n=len(m), sign="/".join(sorted({"+" if s > 0 else "-" for s in sg[m]})), somaL=int((side[m] == "L").sum()), somaR=int((side[m] == "R").sum()),
             mn=toMN[m].sum(), pmo=(out[m] - toMN[m]).sum(), outL=outL[m].sum(), outR=outR[m].sum(),
             Kc=Kc[m].sum(), Kc_anti=Kc[m][Kc[m] < 0].sum(), Kc_obj=Kc_obj[m].sum(), Ki=Ki[m].sum(), Ki_anti=Ki[m][Ki[m] < 0].sum(), bil=bil[m].sum(),
             cen_c=sum(float(cen[int(bid[i])]["contra_syn"]) for i in m if int(bid[i]) in cen), cen_i=sum(float(cen[int(bid[i])]["ipsi_syn"]) for i in m if int(bid[i]) in cen),
             sets=sorted({s for i in m for s in in_set.get(i, [])}),
             # per cell: does its output land mostly on the side opposite its soma? (commissural by wiring)
             cross=np.mean([(outR[i] if side[i] == "L" else outL[i]) / max(out[i].sum(), 1) for i in m if side[i] in "LR"]) if any(side[m] != "M") else float("nan"),
             pout=pout[m].sum(0), sc=sc[m[0]])
    rows.append(r)
print(f"{len(rows)} types with >= 200 synapses onto leg MNs + leg-local premotor cells\n")
def show(title, key, k=25, rev=False):
    print(title)
    print(f"{'type':16s} {'sc':4s} {'n':>2s} {'sg':>3s} {'L/R':>5s} {'MN syn':>7s} {'pm syn':>7s} {'out L':>7s} {'out R':>7s} {'cross':>5s} {'Kcontra':>8s} {'K anti':>8s} {'K lm-rm+lf-rf':>13s} {'Kipsi':>8s} {'Ki anti':>8s} {'bilat':>7s} {'census c/i':>13s}  sets")
    for r in sorted(rows, key=lambda r: r[key] if rev else -r[key])[:k]:
        print(f"{r['t']:16s} {r['sc'][:4]:4s} {r['n']:2d} {r['sign']:>3s} {r['somaL']:2d}/{r['somaR']:<2d} {r['mn']:7.0f} {r['pmo']:7.0f} {r['outL']:7.0f} {r['outR']:7.0f} {r['cross']:5.2f} {r['Kc']:8.1f} {r['Kc_anti']:8.1f} {r['Kc_obj']:13.1f} {r['Ki']:8.1f} {r['Ki_anti']:8.1f} {r['bil']:7.0f} {r['cen_c']:6.0f}/{r['cen_i']:<6.0f}  {','.join(r['sets'])}")
    print()
show("== ranked by contralateral ANTIPHASE crossed coupling (sum of negative K over lf-rf, lm-rm, lh-rh, both directions; synapses x input share)", "Kc_anti", rev=True)
show("== ranked by net contralateral crossed coupling, most antiphase first", "Kc", rev=True)
show("== ranked by net contralateral crossed coupling, most IN-PHASE first", "Kc")
show("== ranked by bilateral opposite-sign output (one side to swing, the other to stance, by its own output)", "bil")
show("== ranked by ipsilateral ANTIPHASE crossed coupling (lf-lm, lm-lh, rf-rm, rm-rh)", "Ki_anti", rev=True)
show("== ranked by net ipsilateral crossed coupling, most in-phase first", "Ki")
show("== ranked by census contralateral flow (unsigned)", "cen_c")
show("== ranked by synapses onto leg MNs + leg-local premotor cells", "pmo", k=15)

NAMED = ["AN19B009", "IN19B005", "IN19A011", "IN19A012", "IN19A001", "IN19A016", "IN19B003", "IN19B012", "IN19B021", "IN18B021", "IN14B005",
         "IN14B010", "IN14B011", "IN19B004", "IN18B006", "INXXX036", "IN07B001", "IN07B002", "IN07B006", "IN07B007", "IN12B002", "IN12A001",
         "IN19A006", "IN19A010", "IN19A009", "IN01A009", "IN03A001", "IN02A003", "IN13B013", "IN13B006", "IN13B004", "IN14A008", "GFC2", "IN08B004",
         "IN17A001", "INXXX466", "IN19A007", "IN16B036", "IN09A002", "INXXX464", "IN20A.22A001", "IN20A.22A007", "IN04B031", "IN04B027", "IN19A010", "IN17A017"]
print("== the literature's and the census's named cells (docs/physiology/interleg.md), and the sets' own cells")
by = {r["t"]: r for r in rows}
print(f"{'type':16s} {'n':>2s} {'sg':>3s} {'MN':>6s} {'pm':>6s} {'cross':>5s} {'Kc':>7s} {'Kc anti':>8s} {'Ki':>7s} {'Ki anti':>8s} {'bilat':>6s}  pout per leg (lf lm lh rf rm rh)")
for t in NAMED:
    r = by.get(t)
    if r is None: print(f"{t:16s} (under 200 leg-output synapses or absent: {int((ty == t).sum())} cells)"); continue
    print(f"{t:16s} {r['n']:2d} {r['sign']:>3s} {r['mn']:6.0f} {r['pmo']:6.0f} {r['cross']:5.2f} {r['Kc']:7.1f} {r['Kc_anti']:8.1f} {r['Ki']:7.1f} {r['Ki_anti']:8.1f} {r['bil']:6.0f}  " + " ".join(f"{v:+6.0f}" for v in r["pout"]) + f"  {','.join(r['sets'])}")

tot_c = sum(r["Kc"] for r in rows); tot_ca = sum(r["Kc_anti"] for r in rows); tot_i = sum(r["Ki"] for r in rows); tot_ia = sum(r["Ki_anti"] for r in rows)
print(f"\nwhole file: contralateral K net {tot_c:.0f} (antiphase part {tot_ca:.0f}, in-phase part {tot_c - tot_ca:.0f}); ipsilateral K net {tot_i:.0f} (antiphase {tot_ia:.0f})")
for nm, m in SETS.items():
    print(f"  set {nm:8s}: Kc {Kc[m].sum():8.1f} (anti {Kc[m][Kc[m] < 0].sum():7.1f})  Ki {Ki[m].sum():8.1f} (anti {Ki[m][Ki[m] < 0].sum():7.1f})  bilat {bil[m].sum():6.0f}")
np.savez("/tmp/claude-1000/-home-nate-code-fly-afterlife/3b9ae0bc-b084-4552-908f-32720c832286/scratchpad/coord.npz", Kc=Kc, Ki=Ki, bil=bil, pout=pout, pin=pin, out=out)

show("== ranked by the OBJECTIVE's pairs only (lf-rf + lm-rm), most antiphase first", "Kc_obj", rev=True)
show("== ranked by the objective's pairs, most in-phase first", "Kc_obj")

def detail(title, T):
    print(f"\n{title}")
    print(f"{'type':16s} {'n':>2s} {'sg':>3s} {'|pin| max':>9s} {'lf->rf':>7s} {'rf->lf':>7s} {'lm->rm':>7s} {'rm->lm':>7s} {'lh->rh':>7s} {'rh->lh':>7s} | {'f->m':>7s} {'m->f':>7s} {'m->h':>7s} {'h->m':>7s}  (both sides summed)")
    tot = np.zeros(10); n = 0
    for t in T:
        m = np.flatnonzero(cand & (ty == t)); n += len(m)
        k = lambda a, c: K[m, L[a], L[c]].sum()
        v = np.array([k("lf", "rf"), k("rf", "lf"), k("lm", "rm"), k("rm", "lm"), k("lh", "rh"), k("rh", "lh"),
                      k("lf", "lm") + k("rf", "rm"), k("lm", "lf") + k("rm", "rf"), k("lm", "lh") + k("rm", "rh"), k("lh", "lm") + k("rh", "rm")]); tot += v
        print(f"{t:16s} {len(m):2d} {'+' if sg[m[0]] > 0 else '-':>3s} {abs(pin[m]).max():9.3f} " + " ".join(f"{x:7.1f}" for x in v[:6]) + " | " + " ".join(f"{x:7.1f}" for x in v[6:]))
    print(f"{'TOTAL':16s} {n:2d}     {'':9s} " + " ".join(f"{x:7.1f}" for x in tot[:6]) + " | " + " ".join(f"{x:7.1f}" for x in tot[6:]))
detail("candidate coordC (contralateral antiphase on the objective's pairs), directed K", ["AN19B004", "IN08A010", "IN14B011", "IN04B018", "AN06B004", "IN01A041", "IN08A003", "IN19B005", "AN19B014", "IN07B006", "IN19A002"])
detail("the in-phase contralateral carriers (a gain DOWN would help)", ["ANXXX006", "AN12B008", "IN06B015", "IN08A026", "IN01A040", "INXXX089", "IN01A023", "INXXX036", "IN07B009"])
detail("candidate coordI (ipsilateral antiphase), directed K", ["IN02A003", "IN01A007", "IN01A010", "IN01A009", "IN03A001", "IN19A009", "IN07B014", "IN17A052"])
detail("the ipsilateral in-phase carriers", ["IN19A003", "IN04B074", "IN21A001", "IN21A017", "IN01A015"])
detail("the literature's named cells", ["AN19B009", "IN19B005", "IN19A011", "IN19A012", "IN19A001", "IN19A016", "IN19B003", "IN19A006", "IN19A010", "IN12A001", "IN19B021", "IN18B021", "IN14B005", "IN07B001", "IN07B002", "IN12B002", "IN13B013", "IN13B006", "IN13B004", "IN13B001"])
# what each candidate set reaches among the solver's sets (does it fight them?)
def onto_sets(T):
    m = np.isin(ty, T) & cand; e = m[pre]; res = []
    for nm, mm in SETS.items():
        ee = e & mm[post]; E = w[ee][sg[pre[ee]] > 0].sum(); I = w[ee][sg[pre[ee]] < 0].sum()
        if E + I >= 100: res.append(f"{nm} +{E:.0f}/-{I:.0f}")
    return "; ".join(res)
COORDC = ["IN04B018", "IN07B006", "AN19B014", "AN19B004", "IN08A010", "IN08A003", "AN06B004"]; COORDI = ["IN02A003", "IN01A007", "IN01A010", "IN01A009", "IN03A001"]
detail("the proposed coordC", COORDC); detail("the proposed coordI", COORDI)
detail("the middle pair's in-phase carriers", ["AN12B008", "IN06B015", "IN08A026", "IN07B009", "IN01A023"])
for nm, T in [("coordC", COORDC), ("coordI", COORDI), ("coordC_in (middle in-phase)", ["AN12B008", "IN06B015", "IN08A026", "IN07B009", "IN01A023"])]:
    m = np.isin(ty, T) & cand
    print(f"\n{nm}: {m.sum()} cells ({(sg[m] > 0).sum()} E / {(sg[m] < 0).sum()} I), soma L {(side[m] == 'L').sum()} / R {(side[m] == 'R').sum()}; Kc {Kc[m].sum():.1f} (objective pairs {Kc_obj[m].sum():.1f}), Ki {Ki[m].sum():.1f}; direct MN syn {toMN[m].sum():.0f}, onto leg-local premotor {(out[m] - toMN[m]).sum():.0f}")
    print(f"   onto the solver's sets (>= 100): {onto_sets(T)}")
    # overlap with the sets
    print(f"   already in a set: {sorted({s for i in np.flatnonzero(m) for s in in_set.get(i, [])}) or 'none'}")

# ---- a null for K: the premotor cells' phase rows (sP) shuffled among premotor cells of the same leg (leg-local) or among the multi-leg
# premotor cells, 200 draws; per type the share of draws whose K on the objective's pairs (or the ipsilateral pairs) is as antiphase as the real
rng = np.random.default_rng(0)
groups = [np.flatnonzero(local & (pleg == j)) for j in range(6)] + [np.flatnonzero(pm & ~local)]
TT = ["AN19B004", "IN08A010", "IN14B011", "IN04B018", "AN06B004", "IN01A041", "IN08A003", "IN19B005", "AN19B014", "IN07B006", "IN19A002",
      "IN02A003", "IN01A007", "IN01A010", "IN01A009", "IN03A001", "IN19A009", "IN19A010", "IN12A001", "AN19B009", "ANXXX006", "IN19A003", "IN04B074"]
M_T = {t: np.flatnonzero(cand & (ty == t)) for t in TT}
real = {t: (Kc_obj[m].sum(), Ki[m].sum()) for t, m in M_T.items()}
cnt = {t: [0, 0] for t in TT}; D = 200; nullc = {t: [] for t in TT}; nulli = {t: [] for t in TT}
for d in range(D):
    sP2 = sP.copy()
    for g in groups: sP2[g] = sP[rng.permutation(g)]
    po = sg[:, None] * ((toSW - toST) + W @ sP2); pi = (W.T @ (sg[:, None] * sP2)) / np.maximum(tin, 1)[:, None]
    for t, m in M_T.items():
        kk = pi[m][:, :, None] * po[m][:, None, :]
        kc = sum(kk[:, L[a], L[c]] + kk[:, L[c], L[a]] for a, c in [("lf", "rf"), ("lm", "rm")]).sum()
        ki = sum(kk[:, L[a], L[c]] + kk[:, L[c], L[a]] for a, c in IPSI).sum()
        nullc[t].append(kc); nulli[t].append(ki)
print(f"\n== the null ({D} draws, premotor phases shuffled within leg): real K against the null's 2.5-97.5 % band")
print(f"{'type':16s} {'Kc obj real':>11s} {'null band':>17s} {'p(anti)':>7s} | {'Ki real':>8s} {'null band':>17s} {'p(anti)':>7s}")
for t in TT:
    c = np.array(nullc[t]); i = np.array(nulli[t])
    print(f"{t:16s} {real[t][0]:11.1f} {np.percentile(c, 2.5):8.1f}..{np.percentile(c, 97.5):7.1f} {(c <= real[t][0]).mean():7.3f} | {real[t][1]:8.1f} {np.percentile(i, 2.5):8.1f}..{np.percentile(i, 97.5):7.1f} {(i <= real[t][1]).mean():7.3f}")
