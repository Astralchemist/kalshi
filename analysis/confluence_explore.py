# EXPLORATORY (not pre-registered). Confluence scan on data/s2-yes-side after the holdout was scored (run 16, REJECTED).
# Nothing here is evidence: the holdout is spent. Any cell that looks good needs a new prereg + fresh capture.
# Metric: maker P&L at 300s per contract, cents, gross of fees = what the resting side earned vs mid 300s later.
#   taker bought YES at yp -> maker sold YES: (yp - mid300)*100 ; taker bought NO -> maker bought YES at yp: (mid300 - yp)*100
# Only two-sided books (0 < bb < ba < 1) for mid. Each cell shown for DISC (first 4d) and HOLD (last 3d) separately,
# with an event-cluster bootstrap CI on the pooled 7 days. "Repeats" = both halves same sign, n>=200 each, pooled CI excludes 0.
import json, bisect, collections, datetime as dt, itertools, os, sys
import numpy as np
D=sys.argv[1] if len(sys.argv)>1 else os.path.expanduser("~/kalshi/data/s2-yes-side")
rng=np.random.default_rng(7); NB=2000; H=300
def pt(s):
    s=s.replace('Z','')
    for f in ('%Y-%m-%dT%H:%M:%S.%f','%Y-%m-%dT%H:%M:%S'):
        try: return dt.datetime.strptime(s,f).replace(tzinfo=dt.timezone.utc).timestamp()
        except ValueError: pass
B=collections.defaultdict(list); T0=None
for l in open(f"{D}/books.jsonl"):
    b=json.loads(l); T0=b["ts"] if T0 is None else min(T0,b["ts"])
    B[b["tk"]].append((b["ts"],b["bb"],b["ba"],b["bsz"],b["asz"]))
for v in B.values(): v.sort()
IDX={k:[r[0] for r in v] for k,v in B.items()}
PRE=os.environ.get("PRE")=="1"   # PRE=1: features use the last book strictly BEFORE the trade (no post-trade leakage)
def book(tk,t,before=False):
    if tk not in IDX: return None
    if before:
        i=bisect.bisect_left(IDX[tk],t)-1
        if i<0: return None
    else:
        i=bisect.bisect_left(IDX[tk],t); i=min(i,len(IDX[tk])-1)
    r=B[tk][i]
    if abs(r[0]-t)>30 or not (0<r[1]<r[2]<1): return None
    return r
HOLD=T0+4*86400
MON={m:i for i,m in enumerate(["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"],1)}
trades=[json.loads(l) for l in open(f"{D}/trades.jsonl")]
seen=set(); TT=collections.defaultdict(list)
for t in trades:
    if t["id"] in seen: continue
    seen.add(t["id"]); ts=pt(t["ct"])
    if ts and ts>=T0: TT[t["tk"]].append(ts)
for v in TT.values(): v.sort()
recs=[]; seen=set()
for t in trades:
    if t["id"] in seen: continue
    seen.add(t["id"]); ts=pt(t["ct"])
    if ts is None or ts<T0: continue
    b0=book(t["tk"],ts,PRE); b1=book(t["tk"],ts+H); bp=book(t["tk"],ts-60,PRE)
    if not b0 or not b1: continue
    m1=(b1[1]+b1[2])/2; m0=(b0[1]+b0[2])/2; yp=t["yp"]
    pnl=((yp-m1) if t["side"]=="yes" else (m1-yp))*100
    ev=t["tk"].rsplit("-",1)[0]; code=ev.split("-")[1]
    try: edate=dt.date(2000+int(code[:2]),MON[code[2:5]],int(code[5:7]))
    except Exception: continue
    tdt=dt.datetime.fromtimestamp(ts,dt.timezone.utc)
    lead=(edate-(tdt-dt.timedelta(hours=5)).date()).days   # vs US-Eastern-ish trade date
    imb=b0[3]/(b0[3]+b0[4]) if (b0[3]+b0[4])>0 else 0.5
    # imbalance from the taker's side: share of depth on the side the taker is hitting into
    imb_t=(1-imb) if t["side"]=="yes" else imb
    mom=None if not bp else ((m0-(bp[1]+bp[2])/2)*100*(1 if t["side"]=="yes" else -1))
    k=TT[t["tk"]]; burst=bisect.bisect_left(k,ts)-bisect.bisect_left(k,ts-60)
    recs.append(dict(ev=ev,pnl=pnl,half="DISC" if ts<HOLD else "HOLD",
        side=t["side"],city=ev.split("-")[0].replace("KXHIGHT","").replace("KXHIGH",""),
        hour=f"{tdt.hour:02d}",hband=["00-05","06-11","12-14","15-17","18-20","21-23"][[5,11,14,17,20,23].index(next(x for x in [5,11,14,17,20,23] if tdt.hour<=x))],
        mid="<.10" if m0<.10 else ".10-.35" if m0<.35 else ".35-.65" if m0<.65 else ".65-.90" if m0<.90 else ">.90",
        spread=f"{round((b0[2]-b0[1])*100)}c" if (b0[2]-b0[1])*100<3.5 else ">=4c",
        size="<10" if t["c"]<10 else "10-100" if t["c"]<100 else "100-1k" if t["c"]<1000 else ">=1k",
        lead="before-day" if lead>=1 else "same-day" if lead==0 else "after-day",
        imb="taker hits thin" if imb_t<0.3 else "taker hits thick" if imb_t>0.7 else "balanced",
        mom="n/a" if mom is None else "chasing" if mom>0.5 else "fading" if mom<-0.5 else "flat",
        burst="alone" if burst==0 else "1-4 prior/60s" if burst<5 else "5+ prior/60s",
        c=t["c"]))
print(f"=== EXPLORATORY confluence scan PRE={PRE} | {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} | NOT EVIDENCE (holdout spent)")
print(f"trades scored={len(recs):,} events={len({r['ev'] for r in recs})}  metric=maker P&L 300s, cents/contract, gross of fees; + = maker wins\n")
EXPORT=os.environ.get("EXPORT")   # EXPORT=<dir>: also write trades.csv (one row per trade) and cells.csv (every reported cell + cluster CI)
CELLS=[]
if EXPORT:
    import csv; os.makedirs(EXPORT,exist_ok=True)
    cols=["half","ev","side","mid","spread","hband","hour","city","lead","size","imb","mom","burst","c","pnl"]
    with open(f"{EXPORT}/trades.csv","w",newline="") as fh:
        w=csv.writer(fh); w.writerow(cols)
        for r in recs: w.writerow([round(r[k],3) if k in ("pnl","c") else r[k] for k in cols])
def cell(rs):
    g=collections.defaultdict(lambda:[0.,0]);
    for r in rs: g[r["ev"]][0]+=r["pnl"]; g[r["ev"]][1]+=1
    s=np.array([v[0] for v in g.values()]); n=np.array([v[1] for v in g.values()]); k=len(s)
    if k<3: return None
    i=rng.integers(0,k,(NB,k)); b=s[i].sum(1)/n[i].sum(1)
    return s.sum()/n.sum(), np.percentile(b,2.5), np.percentile(b,97.5), k
def avg(rs): return sum(r["pnl"] for r in rs)/len(rs) if rs else float("nan")
FEATS=["side","mid","spread","hband","city","lead","size","imb","mom","burst"]
tested=0; hits=[]
def report(title,keyf,rows=recs,minn=200):
    global tested
    g=collections.defaultdict(list)
    for r in rows: g[keyf(r)].append(r)
    out=[]
    for k,rs in sorted(g.items()):
        d=[r for r in rs if r["half"]=="DISC"]; h=[r for r in rs if r["half"]=="HOLD"]
        if len(d)<minn or len(h)<minn: continue
        c=cell(rs)
        if not c: continue
        tested+=1; m,lo,hi,ne=c; md,mh=avg(d),avg(h)
        rep=(md>0)==(mh>0) and (lo>0 or hi<0)
        flag=("REPEATS +" if md>0 else "REPEATS -") if rep else ""
        if rep: hits.append((title,k,len(rs),ne,md,mh,m,lo,hi))
        CELLS.append(dict(factors=title,cell=str(k),n=len(rs),events=ne,disc=round(md,3),hold=round(mh,3),mean=round(m,3),lo=round(lo,3),hi=round(hi,3),
                          repeats="+" if rep and md>0 else "-" if rep else "",order=len(title.split(" x "))))
        out.append(f"  {str(k):42} n={len(rs):6d} ev={ne:3d}  DISC {md:7.2f}  HOLD {mh:7.2f}  all {m:6.2f} [{lo:6.2f},{hi:6.2f}] {flag}")
    if out: print(f"-- {title}"); print("\n".join(out)); print()
print("######## single factors")
report("ALL",lambda r:"all")
for f in FEATS: report(f,lambda r,f=f:r[f])
print("######## pairs (each factor x each other factor)")
for a,b in itertools.combinations(FEATS,2): report(f"{a} x {b}",lambda r,a=a,b=b:f"{r[a]} | {r[b]}")
print("######## triples with side (side x a x b)")
for a,b in itertools.combinations([f for f in FEATS if f!="side"],2):
    report(f"side x {a} x {b}",lambda r,a=a,b=b:f"{r['side']} | {r[a]} | {r[b]}",minn=150)
print(f"\n######## SUMMARY: {tested} cells tested; at 5% about {tested*0.05:.0f} would 'repeat' by luck alone (CIs are per-cell, not corrected)")
print("Cells that REPEAT in both halves, ranked by pooled lower bound (maker-positive first):")
for t,k,n,ne,md,mh,m,lo,hi in sorted(hits,key=lambda x:-x[7]):
    print(f"  {m:6.2f} [{lo:6.2f},{hi:6.2f}] DISC {md:6.2f} HOLD {mh:6.2f} n={n:6d} ev={ne:3d}  {t}: {k}")
if EXPORT:
    with open(f"{EXPORT}/cells.csv","w",newline="") as fh:
        w=csv.DictWriter(fh,fieldnames=list(CELLS[0])); w.writeheader(); w.writerows(CELLS)
    print(f"exported {len(recs)} trades, {len(CELLS)} cells -> {EXPORT}")
