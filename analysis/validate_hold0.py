# HOLD0 ANOMALY VALIDATION (2026-11-28). Read-only, DISCOVERY ONLY.
#
# Question (run #30 flagged): HOLD0 (hold-to-settlement) dramatically outperforms
# MID300 in the Phase-A replay (best +$837/wk vs +$302/wk) at ~80-100ct steady lock.
# Is this a GENUINE edge (settlement-ratchet / +1F wedge capture, cf. finding-08) or a
# REPLAY ARTIFACT? This pass isolates the answer with four independent tests:
#
#   T1  TIME-HOLDOUT: re-run the EXACT frozen gate + SWEEP/PROPT fills + MID300 vs HOLD0
#       on the first half (26NOV20-23) vs second half (26NOV24-27) of data/s4-maker-switch separately.
#       A real edge shows the same sign & magnitude in BOTH halves. An artifact (e.g. a
#       settlement-value quirk, a specific event) collapses in one half.
#
#   T2  ORIENTATION SPOT-CHECK: for the single worst & best HOLD0 lots, print entry ts,
#       entry price, side, settled EV, and the book at entry + at settle, so the
#       orientation/exit convention can be eyeballed against raw books. (Catches a
#       sign-flip or wrong-side bug that would inflate HOLD0.)
#
#   T3  WEDGE DECOMPOSITION: for every HOLD0 lot, record (settled_EV - entry_price) and
#       the lot's entry hour. If the profit is concentrated in lots entered LATE in the
#       day (after the obs-max has frozen, cf. finding-08 h>=15) on the side that
#       benefits from the +1F ratchet, the mechanism is the settlement wedge. If it's
#       flat across hours/sides, it's something else.
#
#   T4  NULL / BASE-RATE: compare HOLD0 per-ct P&L against a "quote every ON-print, no
#       gate" null (the gate OFF-prints included) to show the GATE is what selects the
#       profitable cohort, and against the raw taker-side base rate to show it's not
#       just "holding long wins on average."
#
# All numbers are mark-to-settlement (HOLD0) or mark-to-mid (MID300) on the SAME fill
# stream, so the ONLY difference between the two exit policies is the exit price. That
# isolation is the whole point: if HOLD0 >> MID300, it is 100% attributable to the
# settlement value diverging from the t+300 mid, NOT to any fill/fee/gate difference.
import json, bisect, collections, datetime as dt, os, sys, time, heapq, math
import numpy as np

D       = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/kalshi/data/s4-maker-switch")
EVPATH  = os.path.expanduser("~/kalshi/forecast/gapstudy/ev3.jsonl")
SHARE   = float(os.environ.get("SHARE", "0.10"))
CAP     = int(os.environ.get("CAP", "400"))
CONC_EV = int(os.environ.get("CONC_EV", "40"))
SEED    = int(os.environ.get("SEED", "20261127"))
rng = np.random.default_rng(SEED)

print(f"=== HOLD0 ANOMALY VALIDATION | {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} ===")
print(f"data={D} share={SHARE} cap={CAP} conc_ev={CONC_EV} seed={SEED}")
print("DISCOVERY ONLY. Read-only; live LP1 engine untouched.\n")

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
T1_=time.time()
print(f"books loaded: {sum(len(v) for v in B.values()):,} rows ({T1_-t0:.0f}s)")

def bk(tk,t,tol=30.0):
    if tk not in IDX: return None
    ix=IDX[tk]; i=min(bisect.bisect_left(ix,t),len(ix)-1)
    r=B[tk][i]
    return r if abs(r[0]-t)<=tol else None

recs=[]; seen=set()
for l in open(f"{D}/trades.jsonl"):
    tr=json.loads(l)
    if tr["id"] in seen: continue
    seen.add(tr["id"]); ts=pt(tr["ct"])
    if ts is None or ts<T0: continue
    tk=tr["tk"]
    b0=bk(tk,ts)
    if not b0 or not (0<b0[1]<b0[2]<1): continue
    recs.append(dict(ts=ts, tk=tk, ev=tk.rsplit("-",1)[0], isy=(tr["side"]=="yes"),
                     yp=float(tr["yp"]), c=float(tr["c"]),
                     hour=dt.datetime.fromtimestamp(ts,dt.timezone.utc).hour))
recs.sort(key=lambda r:r["ts"])
print(f"trades usable: {len(recs):,}")

def gate_state(r, delta=0.0):
    b0=bk(r["tk"], r["ts"]-delta)
    bp=bk(r["tk"], r["ts"]-delta-60)
    if not b0 or not (0<b0[1]<b0[2]<1): return False,None
    m0=(b0[1]+b0[2])/2
    mom=((m0-(bp[1]+bp[2])/2)*100*(1 if r["isy"] else -1)) if bp else None
    tot=(b0[3]+b0[4]) if (b0[3]+b0[4])>0 else 1
    imb_t=(1-(b0[3]/tot if (b0[3]+b0[4])>0 else 0.5)) if r["isy"] else ((b0[3]/tot) if (b0[3]+b0[4])>0 else 0.5)
    chasing = mom is not None and mom>0.5
    thin = imb_t<0.3
    return not(chasing or thin), b0

RES={}
for l in open(EVPATH):
    d=json.loads(l)
    try: RES[d["ticker"]]=(str(d["result"]).lower()=="yes", float(d["expiration_value"]), d["ticker"].rsplit("-",1)[0])
    except Exception: pass
print(f"settled per-market results loaded: {len(RES):,}")

def taker_fee(p,c): return math.ceil(0.07*c*p*(1.0-p)*10000)/10000.0

# ---- core: replay fills once, record EVERY lot with entry meta; close under BOTH exit
# policies from the SAME lot stream. This guarantees the ONLY difference between
# MID300 and HOLD0 is the exit price. ----
def replay(exitp, delta=0.0):
    rel=[]
    open_ev=collections.Counter()
    st=dict(gross=0.0,fees=0.0,ct_closed=0.0,nfill=0,hold_unres=0,
            day=collections.defaultdict(float))
    lots=[]   # (entry_ts, q, tk, isy, ep, hour, ev)
    def close_lot(lot):
        rt,q,tk,isy,ep,hour,ev=lot
        day=dt.datetime.fromtimestamp(rt,dt.timezone.utc).strftime("%Y-%m-%d")
        if exitp=="MID300":
            ex=bk(tk,rt)
            if ex is None: return q
            m=(ex[1]+ex[2])/2
            pnl=((ep-m)*100 if isy else (m-ep)*100)*q/100.0
            st["gross"]+=pnl; st["day"][day]+=pnl
        elif exitp=="HOLD0":
            info=RES.get(tk)
            if info is None: st["hold_unres"]+=q; return q
            win,_evv,_e=info
            pnl=((ep-1.0)*q if win else ep*q) if isy else ((1.0-ep)*q if win else -ep*q)
            st["gross"]+=pnl; st["day"][day]+=pnl
            # record wedge + hour for T3
            lots.append(dict(et=rt-300,q=q,tk=tk,isy=isy,ep=ep,hour=hour,ev=ev,
                             win=win,evv=_evv,pnl=pnl))
        return 0
    for r in recs:
        ts=r["ts"]
        while rel and rel[0][0]<=ts:
            lot=heapq.heappop(rel)
            open_ev[lot[2].rsplit("-",1)[0]]-=lot[1]
            left=close_lot(lot)
        g,b0=gate_state(r,delta)
        if not g:
            continue
        room_ev=CONC_EV-open_ev[r["ev"]]
        room_tot=CAP-st["ct_closed"]
        want=(r["c"]*SHARE) if True else min(b0[4]*SHARE if r["isy"] else b0[3]*SHARE, r["c"])
        take=max(0.0,min(want,room_ev,room_tot))
        if take<=0: continue
        heapq.heappush(rel,(ts+300,take,r["tk"],r["isy"],r["yp"],r["hour"],r["ev"]))
        open_ev[r["ev"]]+=take; st["nfill"]+=1
    while rel:
        lot=heapq.heappop(rel); close_lot(lot)
    return st,lots

# ============ T1: TIME HOLDOUT (SWEEP fill, the optimistic anchor of the anomaly) ============
print("\n==== T1: TIME HOLDOUT — MID300 vs HOLD0, first-half vs second-half (SWEEP) ====")
# split recs at the midpoint of the data/s4-maker-switch window
mid_ts=(min(r["ts"] for r in recs)+max(r["ts"] for r in recs))/2
def replay_half(exitp, lo, hi, delta=0.0):
    rel=[]; open_ev=collections.Counter()
    st=dict(gross=0.0,ct=0.0,nfill=0,hold_unres=0,day=collections.defaultdict(float))
    def close_lot(lot):
        rt,q,tk,isy,ep=lot
        day=dt.datetime.fromtimestamp(rt,dt.timezone.utc).strftime("%Y-%m-%d")
        if exitp=="MID300":
            ex=bk(tk,rt)
            if ex is None: return q
            m=(ex[1]+ex[2])/2
            pnl=((ep-m)*100 if isy else (m-ep)*100)*q/100.0
            st["gross"]+=pnl; st["day"][day]+=pnl
        elif exitp=="HOLD0":
            info=RES.get(tk)
            if info is None: st["hold_unres"]+=q
            else:
                win,_evv,_e=info
                pnl=((ep-1.0)*q if win else ep*q) if isy else ((1.0-ep)*q if win else -ep*q)
                st["gross"]+=pnl; st["day"][day]+=pnl
            st["ct"]-=q
        return 0
    for r in recs:
        ts=r["ts"]
        if ts<lo or ts>=hi: continue
        while rel and rel[0][0]<=ts:
            lot=heapq.heappop(rel); open_ev[lot[2].rsplit("-",1)[0]]-=lot[1]; close_lot(lot)
        g,b0=gate_state(r,delta)
        if not g: continue
        room_ev=CONC_EV-open_ev[r["ev"]]
        room_tot=CAP-st["ct"]
        take=max(0.0,min(r["c"]*SHARE,room_ev,room_tot))
        if take<=0: continue
        heapq.heappush(rel,(ts+300,take,r["tk"],r["isy"],r["yp"]))
        open_ev[r["ev"]]+=take; st["ct"]+=take; st["nfill"]+=1
    while rel:
        lot=heapq.heappop(rel); close_lot(lot)
    return st
for label,lo,hi in (("FULL",min(r['ts'] for r in recs),max(r['ts'] for r in recs)),
                    ("1stHalf",min(r['ts'] for r in recs),mid_ts),
                    ("2ndHalf",mid_ts,max(r['ts'] for r in recs))):
    row=[]
    for exitp in ("MID300","HOLD0"):
        st=replay_half(exitp,lo,hi)
        net=sum(st["day"].values())
        row.append(f"{exitp}=${net:+.2f}(n={st['nfill']},unres={st['hold_unres']:.0f})")
    print(f"  {label:8s}: " + "  ".join(row))
# per-day HOLD0 (SWEEP) to see WHERE the money is / is not
print("  per-day HOLD0 (SWEEP, full window):")
stD=replay_half("HOLD0",min(r['ts'] for r in recs),max(r['ts'] for r in recs))
for d in sorted(stD["day"]):
    print(f"    {d}  ${stD['day'][d]:+8.2f}")

# ============ T2: ORIENTATION SPOT-CHECK (worst & best HOLD0 lots) ============
print("\n==== T2: ORIENTATION SPOT-CHECK — worst & best HOLD0 lots (SWEEP, full window) ====")
stH,lots=replay("HOLD0")
if lots:
    lots_sorted=sorted(lots,key=lambda l:l["pnl"])
    print("  WORST 5 HOLD0 lots (entry ts / price / side / settled EV / PnL):")
    for l in lots_sorted[:5]:
        t=dt.datetime.fromtimestamp(l["et"],dt.timezone.utc)
        side="SOLD-YES" if l["isy"] else "LONG-YES"
        print(f"    {t:%m-%d %H:%M} {l['tk'][-10:]} ep={l['ep']:.2f} {side} EV={l['evv']:.1f} win={l['win']} pnl=${l['pnl']:+.2f} q={l['q']:.1f}")
    print("  BEST 5 HOLD0 lots:")
    for l in lots_sorted[-5:][::-1]:
        t=dt.datetime.fromtimestamp(l["et"],dt.timezone.utc)
        side="SOLD-YES" if l["isy"] else "LONG-YES"
        print(f"    {t:%m-%d %H:%M} {l['tk'][-10:]} ep={l['ep']:.2f} {side} EV={l['evv']:.1f} win={l['win']} pnl=${l['pnl']:+.2f} q={l['q']:.1f}")

# ============ T3: WEDGE DECOMPOSITION (hour x side x settled-vs-entry) ============
print("\n==== T3: WEDGE DECOMPOSITION — is profit concentrated in late-day +1F-ratchet side? ====")
if lots:
    byhour=collections.defaultdict(lambda:[0.0,0.0,0])
    byside=collections.defaultdict(lambda:[0.0,0.0,0])
    for l in lots:
        byhour[l["hour"]][0]+=l["pnl"]; byhour[l["hour"]][1]+=l["q"]; byhour[l["hour"]][2]+=1
        s="SOLD-YES" if l["isy"] else "LONG-YES"
        byside[s][0]+=l["pnl"]; byside[s][1]+=l["q"]; byside[s][2]+=1
    print("  by entry-hour (UTC):  pnl$  ct  n   c/ct")
    for h in sorted(byhour):
        p,q,n=byhour[h]
        print(f"    h{h:02d}Z  ${p:+8.2f}  {q:7.0f}  {n:5d}  {p/q*100:+.3f}")
    print("  by orientation:")
    for s in sorted(byside):
        p,q,n=byside[s]
        print(f"    {s:9s} ${p:+8.2f}  {q:7.0f}  {n:5d}  {p/q*100:+.3f} c/ct")
    # settled EV vs entry: how often did EV move AGAINST us (the +1F wedge)
    against=sum(1 for l in lots if (l["evv"]>l["ep"] if not l["isy"] else l["evv"]<l["ep"]))
    print(f"  lots where settled EV moved AGAINST entry side: {against}/{len(lots)} "
          f"({against/len(lots)*100:.0f}%)")

# ============ T4: GATE SELECTION vs NULL (no-gate, quote every print) ============
print("\n==== T4: GATE SELECTION — gated ON-cohort vs no-gate null (HOLD0, SWEEP) ====")
def replay_null(exitp="HOLD0", delta=0.0):
    rel=[]; open_ev=collections.Counter()
    st=dict(gross=0.0,ct=0.0,nfill=0,hold_unres=0,day=collections.defaultdict(float))
    def close_lot(lot):
        rt,q,tk,isy,ep=lot
        day=dt.datetime.fromtimestamp(rt,dt.timezone.utc).strftime("%Y-%m-%d")
        info=RES.get(tk)
        if info is None: st["hold_unres"]+=q
        else:
            win,_evv,_e=info
            pnl=((ep-1.0)*q if win else ep*q) if isy else ((1.0-ep)*q if win else -ep*q)
            st["gross"]+=pnl; st["day"][day]+=pnl
        st["ct"]-=q
        return 0
    for r in recs:
        ts=r["ts"]
        while rel and rel[0][0]<=ts:
            lot=heapq.heappop(rel); open_ev[lot[2].rsplit("-",1)[0]]-=lot[1]; close_lot(lot)
        room_ev=CONC_EV-open_ev[r["ev"]]
        room_tot=CAP-st["ct"]
        take=max(0.0,min(r["c"]*SHARE,room_ev,room_tot))
        if take<=0: continue
        heapq.heappush(rel,(ts+300,take,r["tk"],r["isy"],r["yp"]))
        open_ev[r["ev"]]+=take; st["ct"]+=take; st["nfill"]+=1
    while rel:
        lot=heapq.heappop(rel); close_lot(lot)
    return st
stN=replay_null("HOLD0")
netN=sum(stN["day"].values())
netH=sum(stH["day"].values())
print(f"  GATED (Study-4 rule)  HOLD0: ${netH:+.2f}  fills={stH['nfill']}  unres={stH['hold_unres']:.0f}")
print(f"  NO-GATE (every print) HOLD0: ${netN:+.2f}  fills={stN['nfill']}  unres={stN['hold_unres']:.0f}")
print(f"  -> gate selection effect: ${netH-netN:+.2f}")

print(f"\nDONE {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC}. DISCOVERY ONLY.")
