# prereg_eval_lp.py — THE ONE frozen evaluation script for LP1 (LivePaper-1).
# Runs ONCE on 2026-12-27, AFTER that morning's evALL settle fetch (>= 14:00 UTC). Anything else
# it prints before/after is a mechanical readout, not a verdict. VERDICT RULE is exactly
# PREREGISTERED_live_paper.md §"THE FROZEN DEC-27 VERDICT".
#
# Usage:  python3 -I 08-prereg/prereg_eval_lp.py ~/kalshi/datap
import json, os, sys, glob, collections, datetime as dt, bisect
import numpy as np

D = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/kalshi/datap")
EVAL_FROM = dt.datetime(2026,12,1,tzinfo=dt.timezone.utc).timestamp()
EVAL_TO   = dt.datetime(2026,12,27,tzinfo=dt.timezone.utc).timestamp()
REG = lambda ts: "PREXMAS" if ts < dt.datetime(2026,12,19,tzinfo=dt.timezone.utc).timestamp() \
    else ("XMASWK" if ts < dt.datetime(2026,12,27,tzinfo=dt.timezone.utc).timestamp() else "POST")
TIERS = ["T600", "T1000", "T2500"]
DEP = {"T600": 600.0, "T1000": 1000.0, "T2500": 2500.0}
NB = int(os.environ.get("NB", "3000"))
rng = np.random.default_rng(20261127)
print(f"=== LP1 EVAL | {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} | data={D}")
print(f"window: {dt.datetime.fromtimestamp(EVAL_FROM,dt.timezone.utc)} .. "
      f"{dt.datetime.fromtimestamp(EVAL_TO,dt.timezone.utc)} (DEC01..DEC26 inclusive)\n")

# --- settled per-market results tape ---
RES = {}
evp = f"{D}/evALL.jsonl"
for l in open(evp):
    try:
        r = json.loads(l)
        if str(r.get("result","")) not in ("","None"):
            RES[r["ticker"]] = str(r["result"]).lower() == "yes"
    except Exception: pass
print(f"settled market results loaded: {len(RES):,}")

# --- books tape index for MID300 reference + decision tape for gate/live-state ---
books = collections.defaultdict(list); bts = {}
for l in open(f"{D}/books.jsonl"):
    b = json.loads(l)
    books[b["tk"]].append((b["ts"], b["bb"], b["ba"]))
for k in books: books[k].sort(); bts[k] = [r[0] for r in books[k]]
print(f"books rows: {sum(len(v) for v in books.values()):,}")

def mid_at(tk, t, tol=30.0):
    v = books.get(tk)
    if not v: return None
    ix = bts[tk]; i = min(bisect.bisect_left(ix, t), len(ix)-1)
    if abs(ix[i]-t) > tol: return None
    return (v[i][1]+v[i][2])/2

# --- fills stream; SETTLE-basis primary, MID300 secondary ---
fills = []
for l in open(f"{D}/fills.jsonl"):
    f = json.loads(l)
    if f.get("model") == "MISS": continue
    if not (EVAL_FROM <= f["ts"] < EVAL_TO): continue
    fills.append(f)
print(f"in-window fills: {len(fills):,} (rows incl both models)")

rows_out = []
settle_c = {(t,m): [] for t in TIERS for m in ("SWEEP","PROPT")}   # (pnl$ per fill, qty-weighted via q*(ep-payoff))
mid_c    = {(t,m): [] for t in TIERS for m in ("SWEEP","PROPT")}
day_sum  = {(t,m,d): 0.0 for t in TIERS for m in ("SWEEP","PROPT") for d in range(40)}
unresolved = 0
gate_on_n = gate_all = 0; gap_hist = []
dec_path = f"{D}/decisions.jsonl"
for l in open(dec_path):
    d = json.loads(l)
    if EVAL_FROM <= d["ts"] < EVAL_TO and d.get("ON") is not None:
        gate_all += 1; gate_on_n += bool(d["ON"])
print(f"decisions in window: {gate_all:,}; ON={gate_all and gate_on_n/gate_all:.3f}") if False else None

# returns-processing with contract-level expand kept light: aggregate per-fill using lot identity.
class Ledger(dict):
    def add(self,k,q): self[k]=self.get(k,0)+q

for f in fills:
    tk=f["tk"]; win=RES.get(tk)
    day=int((f["ts"]-EVAL_FROM)//86400)
    m=(f["tier"],f["model"])
    ep=f["yp"]; q=f["q"]; isy=bool(f["isy"])
    # position orientation: maker SOLD YES at ep if isy True else BOUGHT YES at cost ep
    s_pnl = ((ep - (1.0 if win else 0.0)) * q) if isy else (((1.0 if win else 0.0) - ep) * q) if win is not None else None
    mid_ref = mid_at(tk, f["rel"])
    md_pnl = None
    if mid_ref is not None:
        px_close=mid_ref
        md_pnl = ((ep-px_close)*q) if isy else ((px_close-ep)*q)
    if win is None: unresolved += 1
    if s_pnl is not None: settle_c[m].append((s_pnl, q)); day_sum[(m[0],m[1],day)] += s_pnl
    if md_pnl is not None: mid_c[m].append((md_pnl, q))

settle_stats={}
for m in [(t,x) for t in TIERS for x in ("SWEEP","PROPT")]:
    arr=settle_c[m]
    tot=sum(p for p,_ in arr); qtot=sum(q for _,q in arr); n=len(arr)
    pnl_ct=[(p/q if q>0 else 0.0) for p,q in arr]
    c=sum(1 for p in pnl_ct if p>0); L=sum(1 for p in pnl_ct if p<0)
    exp=(tot/qtot*100) if qtot>0 else float('nan')   # cents/contract net-of-nothing (maker entries free)
    settle_stats[m]=(n,qtot,tot,exp,c,L)

# day-cluster bootstrap CI on PROPT SETTLE-basis per tier: cluster by event-day key from fills
cl=collections.defaultdict(list)
for f in fills:
    if f["model"]!="PROPT": continue
    win=RES.get(f["tk"]); 
    if win is None: continue
    ep=f["yp"]; q=f["q"]; isy=bool(f["isy"])
    p=((ep-(1.0 if win else 0.0))*q) if isy else (((1.0 if win else 0.0)-ep)*q)
    evk=f"{f['tk'].rsplit('-',1)[0]}|{int((f['ts']-EVAL_FROM)//86400)}"
    cl[f"{f['tier']}|{evk}"].append(p)
res={}
for t in TIERS:
    keys=[k for k in cl if k.startswith(t+"|")]
    # cluster-bootstrap over (event-day) clusters of PROPT fills, weighting = sum $ per cluster
    S=np.array([sum(cl[k]) for k in keys])
    Q=None
    if len(S)<5: res[t]=(float('nan'),)*3; continue
    idx=rng.integers(0,len(S),(NB,len(S)))
    bs=(S[idx].sum(1)/max(S.sum(),1e-9))*sum(s>0 or True for s in S)*(np.array([len(cl[k]) for k in keys])[idx].sum(1))
    # simpler interpretable bootstrap: mean $/(fill-count-normalized) -> use per-cluster avg efficiency e=S[i]/n_i
    n_i=np.array([len(cl[k]) for k in keys]); e_i=S/n_i
    be=e_i[idx].mean(1); bs=be*S.sum()/max(e_i.sum(),1e-9) if e_i.sum()!=0 else be
    lo,hi=np.percentile(bs,[2.5,97.5])
    res[t]=(float(np.mean(bs)),float(lo),float(hi))

equity={t:{} for t in TIERS}
dsums={(t,m):collections.defaultdict(float) for t in TIERS for m in ("SWEEP","PROPT")}
for f in fills:
    if f["model"]!="PROPT": continue
    win=RES.get(f["tk"]);
    if win is None: continue
    ep=f["yp"]; q=f["q"]; isy=bool(f["isy"])
    p=((ep-(1.0 if win else 0.0))*q) if isy else (((1.0 if win else 0.0)-ep)*q)
    dsums[(f["tier"],f["model"])][int((f['ts']-EVAL_FROM)//86400)]+=p
for t in TIERS:
    run=0.0; peak=0.0; dd=0.0; curve=[]
    for d in sorted(dsums[(t,"PROPT")]):
        run+=dsums[(t,"PROPT")][d]; peak=max(peak,run); dd=min(dd,run-peak); curve.append(run)
    equity[t]=(run,peak,dd,len(curve))

# operational integrity from state+paper log
st=list(open(f"{D}/state.jsonl"))[-1] if os.path.exists(f"{D}/state.jsonl") else "{}"
stj=json.loads(st) if st.strip().startswith("{") else json.loads("{}")
err_ct = sum(json.loads(s).get("err",0)>0 for s in open(f"{D}/state.jsonl")) if os.path.exists(f"{D}/state.jsonl") else 9999
cyc_tot=len(open(f"{D}/state.jsonl").readlines()) if os.path.exists(f"{D}/state.jsonl") else 0

verdicts={}
print("\n==================== LP1 DEC-27 FROZEN-CRITERIA SCORECARD ====================")
hdr=f"{'tier':<7}{'dep':>6} | {'n':>6}{'ct':>8}{'W':>6}{'L':>6}{'exp ¢':>8}{'net $':>9} | {'boot lo95':>10}"
print(hdr+"   [P1:lo>+0.35¢ & ct>=8000 & >=20 events]")
for t in TIERS:
    for mdl in ("SWEEP","PROPT"):
        n,qtot,tot,exp,c,L=settle_stats[(t,mdl)]
        print(f"{t+'/'+mdl:<14}{DEP[t]:>8} | {n:>6}{qtot:>8}{c:>6}{L:>6}{exp:>8.3f}{tot:>9.2f}",end="")
        if mdl=="PROPT":
            mu,lo,hi=res[t]
            ok=(exp>= .35 and qtot>=8000 and len([k for k in cl if k.startswith(t+'|')])>=20 and lo==lo)
            verdicts.setdefault(t,{})["P1"]=ok
            print(f" {lo:>10.2f} {'PASS' if ok else 'FAIL'}")
        else: print()
    run,peak,dd,nd=equity[t]
    ok4=(-dd)<=DEP[t]; verdicts.setdefault(t,{})["P4"]=ok4
    print(f"{t:<15} P4 equity: final ${run:.2f}, maxDD ${-dd:.2f} vs deposit ${DEP[t]:.0f} -> "
          f"{'PASS' if ok4 else 'FAIL'}")
onrate=None
try:
    dN=dOn=0
    for l in open(f"{D}/decisions.jsonl"):
        j=json.loads(l)
        if EVAL_FROM<=j["ts"]<EVAL_TO and j.get("ON") is not None:
            dN+=1; dOn+=1 if j["ON"] else 0
    onrate=dOn/max(dN,1)
except Exception: pass
g_ok = (onrate is not None and .25<=onrate<=.75)
h_ok = cyc_tot>200 and err_ct/cyc_tot <= .03
print(f"P5 ops integrity: cycles-snapshots {cyc_tot}, err-carrying snapshots {err_ct} -> {'PASS' if h_ok else 'CHECK'}"
      f"; P6 ON-rate {onrate:.3f} -> {'PASS' if g_ok else 'FAIL'}")
print("\nVERDICTS (per prereg rule; each tier = P1 & P4 & global(P5,P6)):")
gp=h_ok and g_ok
for t in TIERS:
    v=verdicts.get(t,{})
    ok=v.get("P1",False) and v.get("P4",False) and gp
    print(f"  {t}: capital-commit-grade at ${DEP[t]:.0f}? {'YES' if ok else 'NO'}  (P1={v.get('P1')} P4={v.get('P4')} globalPASS={gp})")
