# PHASE-A PAPER-QUOTE REPLAY (2026-11-27). Post-scoring DISCOVERY on data/s4-maker-switch (Study 4 scored once
# on 2026-11-27, run 27; data/s4-maker-switch embargoes lifted per CAPTURE_DATA3.md). NOT EVIDENCE for any new
# claim: every mechanism explored here (fill model, exit policy, latency) is exploratory until
# a fresh pre-registration + fresh capture validates it.
#
# Purpose: convert Study 4's CONFIRMED mark-to-mid result (+0.995c [+0.788,+1.181]) into a
# REALIZED-STYLE P&L projection with explicit uncertainty bands, replaying the frozen rule's
# quoting schedule against data/s4-maker-switch's real books/trades with mechanisms mark-to-mid ignored:
#
#  Fill models (labeled, not believed; truth lies between them, measurable ONLY live):
#   SWEEP : on an ON-print we are filled min(print_ct*SHARE, room) at the print price.
#           Optimistic front-of-queue upper band (same as all prior runs implicitly used).
#   PROPT : we are filled min(top_depth_at_print*SHARE, print_ct, room) -> models owning a
#           fixed fraction of the VISIBLE competing depth. Lower band.
#  Exit policies:
#   MID300    legacy convention: mark at mid(t+300). Comparability anchor with runs 16/23/27.
#   CROSS300  cross the recorded spread at t+300: sell longs to best bid / cover shorts from
#             best ask, paying the taker formula on crossed contracts. Realized-feel cost view.
#   HOLD0     hold to resolution; per-market settled RESULT decides payoff ($1 winner, $0 loser),
#             zero transaction cost at settle (binary contracts just expire). Requires
#             tools/fetch_ev3.py output (per-market result + expiration_value JSONL).
#  OFF-switch latency delta: gate evaluated on book state as of (ts - delta); {0,1,5}s sweep at
#           SWEEP/MID300 to bound reaction-lag sensitivity.
#  Fees: entries as resting maker = $0 on KXHIGH (audit runs #22-24). CROSS300 exits pay
#       roundup-style taker fees on crossed quantity at the crossed price.
import json, bisect, collections, datetime as dt, os, sys, time, heapq, math
import numpy as np

D       = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/kalshi/data/s4-maker-switch")
EVPATH  = os.path.expanduser("~/kalshi/forecast/gapstudy/ev3.jsonl")
SHARES  = [float(x) for x in os.environ.get("SHARES", "0.05 0.10 0.25").split()]
CAPS    = [int(x)   for x in os.environ.get("CAPS", "100 400").split()]
DELTAS  = [float(x) for x in os.environ.get("DELTAS", "0 1 5").split()]
CONC_EV = int(os.environ.get("CONC_EV", 40))      # max concurrent OPEN contracts per EVENT
SEED    = int(os.environ.get("SEED", "20261127"))
rng = np.random.default_rng(SEED)

print(f"=== PHASE-A paper-quote replay | {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} ===")
print(f"data={D} shares={SHARES} caps={CAPS} per-event-concurrency={CONC_EV} deltas={DELTAS}")
print("DISCOVERY ONLY on scored data/s4-maker-switch. Mechanisms exploratory until re-preregistered.\n")

def pt(s):
    s = s.replace('Z','').split('+')[0]
    for f in ('%Y-%m-%dT%H:%M:%S.%f','%Y-%m-%dT%H:%M:%S'):
        try: return dt.datetime.strptime(s,f).replace(tzinfo=dt.timezone.utc).timestamp()
        except ValueError: pass

t0=time.time()
B=collections.defaultdict(list); T0=None
for l in open(f"{D}/books.jsonl"):
    b=json.loads(l); T0=b["ts"] if T0 is None else min(T0,b["ts"])
    B[b["tk"]].append((b["ts"],b["bb"],b["ba"],b["bsz"],b["asz"]))
for v in B.values(): v.sort()
IDX={k:[r[0] for r in v] for k,v in B.items()}
print(f"books loaded: {sum(len(v) for v in B.values()):,} rows ({time.time()-t0:.0f}s)")

def bk(tk,t,tol=30.0):
    if tk not in IDX: return None
    ix=IDX[tk]; i=min(bisect.bisect_left(ix,t),len(ix)-1)
    r=B[tk][i]
    return r if abs(r[0]-t)<=tol else None

# ---- build feature-complete trade stream (one record per deduped in-window trade) ----
recs=[]; seen=set()
for l in open(f"{D}/trades.jsonl"):
    tr=json.loads(l)
    if tr["id"] in seen: continue
    seen.add(tr["id"]); ts=pt(tr["ct"])
    if ts is None or ts<T0: continue
    tk=tr["tk"]
    b0=bk(tk,ts)
    if not b0 or not (0<b0[1]<b0[2]<1): continue
    # OFF-gate states must be computable at arbitrary lag -> precompute deltas lazily per use
    recs.append(dict(ts=tk and ts, tk=tk, ev=tk.rsplit("-",1)[0], isy=(tr["side"]=="yes"),
                     yp=float(tr["yp"]), c=float(tr["c"])))
recs.sort(key=lambda r:r["ts"])
for r in recs: r.pop("_d",None)
print(f"trades usable: {len(recs):,}")

def gate_state(r, delta):
    b0=bk(r["tk"], r["ts"]-delta)
    bp=bk(r["tk"], r["ts"]-delta-60)
    if not b0 or not (0<b0[1]<b0[2]<1): return False,None
    m0=(b0[1]+b0[2])/2
    mom=((m0-(bp[1]+bp[2])/2)*100*(1 if r["isy"] else -1)) if bp else None
    # EXACT confluence/prereg semantics: depth share on the side the taker hits
    tot=(b0[3]+b0[4]) if (b0[3]+b0[4])>0 else 1
    imb_t=(1-(b0[3]/tot if (b0[3]+b0[4])>0 else 0.5)) if r["isy"] else ((b0[3]/tot) if (b0[3]+b0[4])>0 else 0.5)
    chasing = mom is not None and mom>0.5
    thin = imb_t<0.3
    return not(chasing or thin), b0

RES={}
if os.path.exists(EVPATH):
    for l in open(EVPATH):
        d=json.loads(l)
        try: RES[d["ticker"]]=(str(d["result"]).lower()=="yes", float(d["expiration_value"]), d["ticker"].rsplit("-",1)[0])
        except Exception: pass
print(f"settled per-market results loaded: {len(RES):,}" + ("" if RES else " (run tools/fetch_ev3.py for HOLD0)"))

def taker_fee(p,c): return math.ceil(0.07*c*p*(1.0-p)*10000)/10000.0

def simulate(fill="SWEEP", exitp="MID300", share=0.10, cap=400, delta=0.0):
    rel=[]                 # heap (release_ts, q, tk, isy, ep)
    open_ev=collections.Counter()
    st=dict(gross=0.0,fees=0.0,ct=0.0,nfill=0,miss_conc=0,miss_cap=0,
            day=collections.defaultdict(float),hold_unres=0)
    def close_lot(lot):
        rt,q,tk,isy,ep=lot
        day=dt.datetime.fromtimestamp(rt,dt.timezone.utc).strftime("%Y-%m-%d")
        if exitp=="MID300":
            ex=bk(tk,rt)
            if ex is None: return q
            m=(ex[1]+ex[2])/2
            pnl=((ep-m)*100 if isy else (m-ep)*100)*q/100.0
            st["gross"]+=pnl; st["day"][day]+=pnl
        elif exitp=="CROSS300":
            ex=bk(tk,rt)
            if ex is None: return q
            px=ex[1] if isy else ex[2]
            pnl=((ep-px)*100 if isy else (px-ep)*100)*q/100.0
            f=taker_fee(px,q)
            st["gross"]+=pnl-f; st["fees"]+=f; st["day"][day]+=pnl-f
        elif exitp=="HOLD0":
            info=RES.get(tk)
            if info is None: st["hold_unres"]+=q; return q
            win,_ev,_e=info
            # position orientation: isy True -> maker SOLD YES at ep -> pnl=(ep-win)*q
            #                    isy False -> maker BOUGHT YES at cost ep -> (win-ep)*q
            pnl=((ep-1.0)*q if win else ep*q) if isy else ((1.0-ep)*q if win else -ep*q)
            st["gross"]+=pnl; st["day"][day]+=pnl
        return 0
    for r in recs:
        ts=r["ts"]
        while rel and rel[0][0]<=ts:
            lot=heapq.heappop(rel)
            open_ev[lot[2].rsplit("-",1)[0]]-=lot[1]
            left=close_lot(lot); st["ct"]-=lot[1]-max(left,0)
        g,b0=gate_state(r,delta)
        if not g:
            continue
        room_ev=CONC_EV-open_ev[r["ev"]]
        room_tot=cap-st["ct"]
        want=(r["c"]*share) if fill=="SWEEP" else min(b0[4]*share if r["isy"] else b0[3]*share, r["c"])
        take=max(0.0,min(want,room_ev,room_tot))
        if take<=0:
            if room_ev<=0: st["miss_conc"]+=r["c"]
            else: st["miss_cap"]+=r["c"]
            continue
        heapq.heappush(rel,(ts+300,take,r["tk"],r["isy"],r["yp"]))
        open_ev[r["ev"]]+=take; st["ct"]+=take; st["nfill"]+=1
    leftover=0
    while rel:
        lot=heapq.heappop(rel); leftover+=close_lot(lot)
    span_days=7.02
    return st,span_days

rows=[]
print("\n==== MAIN GRID (delta=0) ====")
hdr=f"{'fill':<6}{'exit':<8}{'sh':>5}{'cap':>5} | {'net$/wk':>9}{'$/dy':>8}{'fills':>7}{'ct':>8}{'m_conc':>8}{'m_cap':>7}{'fees':>7}"
print(hdr)
for exitp in ("MID300","CROSS300","HOLD0"):
    for fill in ("SWEEP","PROPT"):
        for share in SHARES:
            for cap in CAPS:
                st,span=simulate(fill,exitp,share,cap,0.0)
                net=sum(st["day"].values())
                rows.append((fill,exitp,share,cap,st))
                print(f"{fill:<6}{exitp:<8}{share:>5.2f}{cap:>5} | {net:>9.2f}{net/span:>8.2f}{st['nfill']:>7}{st['ct']:>8.0f}{st['miss_conc']:>8.0f}{st['miss_cap']:>7.0f}{st['fees']:>7.2f}")

print("\n==== LATENCY SWEEP (SWEEP/MID300/share=0.10/cap=400) ====")
for d in DELTAS:
    st,span=simulate("SWEEP","MID300",0.10,400,d)
    net=sum(st["day"].values())
    print(f"delta={d:>4.1f}s -> net ${net:,.2f}/wk (${net/span:.2f}/dy), fills={st['nfill']}, missC={st['miss_conc']:.0f}, missCap={st['miss_cap']:.0f}")

print("\n==== DAILY NET (selected configs) ====")
for fill,exitp,share,cap,st in rows:
    if share==0.10 and cap==400:
        ds=dict(sorted(st["day"].items()))
        s=" ".join(f"{v:+.1f}" for v in ds.values())
        print(f"{fill}/{exitp}: {s}")

print(f"\nDONE {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC}. DISCOVERY ONLY.")
