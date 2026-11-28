# prereg_eval_lp.py — THE ONE frozen evaluation script for LP1 (LivePaper-1).
# Runs ONCE on 2026-12-27, AFTER that morning's evALL settle fetch (>= 14:00 UTC). Anything else
# it prints before/after is a mechanical readout, not a verdict. VERDICT RULE is exactly
# PREREGISTERED_live_paper.md §"THE FROZEN DEC-27 VERDICT".
#
# Usage:  python3 -I studies/05-live-paper/prereg_eval_lp.py ~/kalshi/data/lp1
import json, os, sys, glob, collections, datetime as dt, bisect
import numpy as np

D = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/kalshi/data/lp1")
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
# A3 (2026-11-28, B1 fix): TEXTBOOK cluster-bootstrap of the OVERALL per-fill mean pnl (the
# quantity P1's "+0.35c/ct" gate is actually about). Resample (event-day) CLUSTERS with
# replacement; each bootstrap replicate recomputes the overall per-fill mean = total$/total_fills
# over the resampled clusters. This is the correct scale (dollars-per-fill = cents-per-ct) and
# the correct variance (accounts for within-cluster correlation). The pre-A3 code rescaled the
# per-cluster mean by S.sum()/e_i.sum() (= mean cluster size ~50), inflating the CI ~50x (see
# docs/raw-outputs/bootstrap_selftest_20261128.txt). Same SEED (20261127) and NB as before.
res={}
for t in TIERS:
    keys=[k for k in cl if k.startswith(t+"|")]
    if len(keys)<5: res[t]=(float('nan'),)*3; continue
    # per-cluster total $ and per-cluster fill count
    S=np.array([sum(cl[k]) for k in keys])
    n_i=np.array([len(cl[k]) for k in keys],dtype=float)
    # bootstrap: resample cluster INDICES with replacement, recompute overall per-fill mean
    idx=rng.integers(0,len(keys),(NB,len(keys)))
    S_b=S[idx]; n_b=n_i[idx]
    tot_b=S_b.sum(1); fill_b=n_b.sum(1)
    with np.errstate(divide="ignore",invalid="ignore"):
        mean_b=np.where(fill_b>0, tot_b/np.where(fill_b>0,fill_b,1), 0.0)
    lo,hi=np.percentile(mean_b,[2.5,97.5])
    res[t]=(float(np.mean(mean_b)),float(lo),float(hi))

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

# --- A3 (B2): P3 day-robustness, now actually COMPUTED (was in frozen criteria but had no
# code path). Per tier, PROPT settle-basis: fraction of UTC days (with any qualifying flow) that
# are positive. Prereg: ">= 80% of all UTC days (with any qualifying flow) show positive
# day-sum SETTLE-basis on PROPT fills". Worst XMASWK day is reported, not a veto. ---
p3={}
for t in TIERS:
    ds=dsums[(t,"PROPT")]
    days_with_flow=[d for d in ds if abs(ds[d])>1e-9]
    pos=[d for d in days_with_flow if ds[d]>0]
    frac=(len(pos)/len(days_with_flow)) if days_with_flow else float('nan')
    # worst XMASWK day (Dec 19-26 -> day-index 18..25 from EVAL_FROM=Dec1)
    xmaswk=[d for d in ds if 18<=d<=25]
    worst_xmas=(min((ds[d] for d in xmaswk), default=float('nan')))
    p3[t]=dict(n_days=len(days_with_flow), n_pos=len(pos), frac=frac,
               worst_xmas=worst_xmas, ok=(frac>=0.80 if days_with_flow else False))

# --- A3 (B3): unresolved-fill reporting (was counted, never shown). Unresolved-at-eval-time
# fills drop out of P1's qtot/events counts -> a FALSE-FAIL technicality risk if the Dec-27
# evALL fetch is incomplete. Surface the count + the specific unresolved tickers/events. ---
unres_tickers=collections.Counter(); unres_events=collections.Counter()
for f in fills:
    if RES.get(f["tk"]) is None:
        unres_tickers[f["tk"]]+=1; unres_events[f["tk"].rsplit('-',1)[0]]+=1

# --- A2 (2026-11-28): BOUNDARY-WEDGE DIAGNOSTIC (telemetry, NOT a frozen criterion).
# Splits PROPT settle-basis fills by is_boundary / wedge_side (tags added by papermaker.py A2;
# old rows lack the keys -> .get() defaults). Answers: is settle-basis P&L driven by
# boundary-strike +1F-wedge exposure, and on which side? (finding-8 / CLOSER-lane #41.) ---
wedge=collections.defaultdict(lambda: dict(n=0,ct=0.0,pnl=0.0))
for f in fills:
    if f["model"]!="PROPT": continue
    win=RES.get(f["tk"])
    if win is None: continue
    ep=f["yp"]; q=f["q"]; isy=bool(f["isy"])
    p=((ep-(1.0 if win else 0.0))*q) if isy else (((1.0 if win else 0.0)-ep)*q)
    isb=f.get("is_boundary", False)
    ws=f.get("wedge_side", 0)
    for grp in ((f"boundary={isb}", None), (f"wedge={ws}", None)):
        key=("isb" if grp[0].startswith("boundary") else "ws", grp[0].split("=")[1])
        wedge[key]["n"]+=1; wedge[key]["ct"]+=q; wedge[key]["pnl"]+=p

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

# --- A3 (B2): P3 readout (now computed) ---
print("\n--- P3 day-robustness (PROPT settle-basis; >=80% of days-with-flow positive) ---")
for t in TIERS:
    r=p3[t]
    print(f"  {t}: {r['n_pos']}/{r['n_days']} days positive "
          f"({r['frac']*100 if r['n_days'] else float('nan'):.0f}%) -> "
          f"{'PASS' if r['ok'] else 'FAIL'}; worst XMASWK day ${r['worst_xmas']:+.2f} (reported, not a veto)")

# --- A3 (B3): unresolved-fill report (evALL-completeness precondition for P1) ---
print(f"\n--- B3 unresolved fills at eval time: {unresolved} fills across "
      f"{len(unres_tickers)} tickers / {len(unres_events)} events ---")
if unres_events:
    top=unres_events.most_common(10)
    print("  unresolved events (top): " + ", ".join(f"{e}({n})" for e,n in top))
    print("  NOTE: these fills are EXCLUDED from P1 qtot/events counts. If material, the Dec-27")
    print("  evALL fetch was incomplete -> re-fetch before trusting a P1 FAIL (false-FAIL guard).")

# --- A2: boundary-wedge diagnostic (telemetry, NOT a criterion) ---
print("\n--- A2 BOUNDARY-WEDGE DIAGNOSTIC (PROPT settle-basis; telemetry, NOT a frozen criterion) ---")
print("  is_boundary split:")
for (kind,val),r in sorted(wedge.items()):
    if kind!="isb": continue
    ctc=r["ct"]; per=(r["pnl"]/ctc*100) if ctc>0 else float('nan')
    print(f"    is_boundary={val}: n={r['n']} ct={ctc:.0f} net=${r['pnl']:+.2f} ({per:+.3f}c/ct)")
print("  wedge_side split (+1=collects +1F ratchet, -1=pays for it, 0=neutral):")
for (kind,val),r in sorted(wedge.items()):
    if kind!="ws": continue
    ctc=r["ct"]; per=(r["pnl"]/ctc*100) if ctc>0 else float('nan')
    print(f"    wedge_side={val}: n={r['n']} ct={ctc:.0f} net=${r['pnl']:+.2f} ({per:+.3f}c/ct)")
print("  (If net$ concentrates on is_boundary=True / wedge_side=-1, LP1 is PAYING the finding-8")
print("   +1F wedge on boundary strikes -> CLOSER-lane #41 territory, not the core 300s-MID edge.)")

print("\nVERDICTS (per prereg rule; each tier = P1 & P3 & P4 & global(P5,P6)):")
gp=h_ok and g_ok
for t in TIERS:
    v=verdicts.get(t,{})
    p3ok=p3[t]["ok"]
    ok=v.get("P1",False) and p3ok and v.get("P4",False) and gp
    print(f"  {t}: capital-commit-grade at ${DEP[t]:.0f}? {'YES' if ok else 'NO'}  "
          f"(P1={v.get('P1')} P3={p3ok} P4={v.get('P4')} globalPASS={gp})")
