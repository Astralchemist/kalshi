#!/usr/bin/env python3
# dashserv.py — LP1 dashboard snapshot generator (daemon behind deploy/kalshiP-dash.service).
# Tails engine tapes in ~/kalshi/datap every ~5s, maintains in-memory incremental state,
# writes ATOMIC dashboard/public/snapshot.json for the frontend.
# Read-only vs engine data. On restart: open ledgers rebuilt from fills.jsonl (last 36h);
# settled-realized P&L counts are preserved via recomputing all fills older-than-now against evALL.
#
# Frozen-LP1-consistent accounting:
#   lock$/lot  = max(ep, 1-ep) * q          (venue posts max loss = our worst case)
#   short YES @yp (taker bought yes) : pnl = (yp - W) * q     where W∈{1,0} payout
#   long  YES @cost yp (taker bought no): pnl = (W - yp) * q
#   realized_settle uses ONLY resolved results from datap/evALL.jsonl. Nothing intraday is guessed.
import json, os, sys, time, collections, datetime as dt

D       = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/kalshi/datap")
OUT     = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dashboard", "public", "snapshot.json")
OUT2    = OUT.replace("/public/", "/dist/")        # served copy for built preview
os.makedirs(os.path.dirname(OUT), exist_ok=True)
os.makedirs(os.path.dirname(OUT2), exist_ok=True)
TICK = 5.0
H = 300                                   # frozen release horizon
TIERS = {"T600": (600, 80, 10), "T1000": (1000, 400, 40), "T2500": (2500, 1000, 80)}  # dep,cap,conc_ev
VERDICT_TS = dt.datetime(2026, 12, 27, 14, 0, tzinfo=dt.timezone.utc).timestamp()
XMAS_TS    = dt.datetime(2026, 12, 19, tzinfo=dt.timezone.utc).timestamp()
POST_TS    = dt.datetime(2026, 12, 27, tzinfo=dt.timezone.utc).timestamp()

def log(m): print(f"[{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M:%S}] {m}", flush=True)

class Tape:
    def __init__(self, path):
        self.path = path
        if not os.path.exists(path): open(path, "a").close()
        self.pos = os.path.getsize(path)          # boot at current end; rates start fresh
    def read_new(self):
        rows = []
        with open(self.path, "rb") as fh:
            fh.seek(self.pos); chunk = fh.read(); self.pos += len(chunk)
        for ln in chunk.splitlines():
            try: rows.append(json.loads(ln))
            except Exception: pass
        return rows

class Ring:
    def __init__(self, cap, period):
        self.buf=[]; self.period=period; self._last=0; self.cap=cap
    def push(self,t,v):
        if t-self._last < self.period: return False
        self.buf.append((round(t,1),v)); self._last=t
        if len(self.buf)>self.cap: self.buf.pop(0)
        return True

EVQ={}
def load_evs():
    EVQ.clear()
    try:
        for l in open(f"{D}/evALL.jsonl"):
            try:
                r=json.loads(l)
                if str(r.get("result","")) not in ("","None"):
                    EVQ[r["ticker"]]=(str(r["result"]).lower()=="yes")
            except Exception: pass
    except FileNotFoundError: pass

PENDING=[]          # released-but-not-yet-resolved lots [{tier,model,ev,tk,isy,yp,q}]
OPEN=collections.defaultdict(list)      # (tier,model)->[fill dicts]
REAL_T=collections.defaultdict(float)   # tier->$ settled
REAL_D={}                              # (tier,"YYYY-MM-DD") -> $ settled  [virtual-ladder day buckets]
WL=collections.Counter()                # (tier,W|L|Z,model)
FILLS_TOT=collections.Counter(); MISSES=collections.Counter()
# Virtual halt ladder (TELEMETRY ONLY — paper mode has NO halts by frozen design).
# Prereg amendment A1 (2026-11-27, additive, pre-first-settle): ladder thresholds prorated
# linearly by deposit: tier_ladder = dep/1000 x {-150/day, -400/week, -600/month}.
LADDER={"day":-150.0,"week":-400.0,"month":-600.0}
TRIPS=collections.Counter(); LASTTRIP={}
PREV_EVQ=[None]        # [len(EVQ) of previous tick] -> detects nightly EVF arrivals

load_evs()
log(f"boot: evALL={len(EVQ):,} resolved markets")

cutoff=time.time()-36*3600
for l in open(f"{D}/fills.jsonl"):
    try: f=json.loads(l)
    except Exception: continue
    if f.get("model")=="MISS": MISSES[f["tier"]]+=1; continue
    FILLS_TOT[f"{f['tier']}/{f['model']}"]+=1
    rel=f["ts"]+H
    if rel<=time.time():
        # already released before boot — realize it now against evALL if resolvable
        tk=f["tk"]; win=EVQ.get(tk)
        if win is not None:
            _realize_tally(f,win,add_pnl=True)
        else:
            PENDING.append(f)
    else:
        OPEN[(f["tier"],f["model"])].append(f)

def _realize_tally(f,win):
    ep=float(f["yp"]); q=float(f["q"]); isy=bool(f["isy"])
    pnl=((ep-(1.0 if win else 0.0))*q) if isy else (((1.0 if win else 0.0)-ep)*q)
    REAL_T[f["tier"]]+=pnl
    day=dt.datetime.fromtimestamp(f["ts"],dt.timezone.utc).strftime("%Y-%m-%d")
    k=(f["tier"],day)
    REAL_D[k]=REAL_D.get(k,0.0)+pnl
    WL[(f["tier"],"W" if pnl>0 else ("L" if pnl<0 else "Z"),f["model"])]+=1
    return pnl

def ladder_state():
    """virtual-ladder telemetry per tier from REAL_D buckets (settle-basis, lag-aware)"""
    out={}
    for t,(dep,cap,conc) in TIERS.items():
        s=dep/1000.0
        days={d:v for (tt,d),v in REAL_D.items() if tt==t}
        today=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        d_val=days.get(today,0.0)
        w_keys=sorted(days)[-7:]
        w_val=sum(days[k] for k in w_keys)
        m_val=sum(days.values())
        st={}
        for kind,tot in (("day",d_val),("week",w_val),("month",m_val)):
            thr=LADDER[kind]*s
            tripped = tot<=thr
            key=(t,kind)
            if tripped and TRIPS[key]==0:
                TRIPS[key]+=1; LASTTRIP[key]=time.time()
                try:
                    ACT.append(dict(t=time.time(),kind="HALT-VIRTUAL",
                                    msg=f"{t} {kind} settle ${tot:.2f} ≤ ladder ${thr:.2f}"))
                except NameError:
                    pass
            st[kind]=dict(val=round(tot,2),thr=round(thr,2),
                          used=(round(max(0.0,min(1.0,tot/thr)),3) if thr<0 else 0),
                          trips=TRIPS.get(key,0),tripped=bool(tripped))
        out[t]=st
    return out

books=Tape(f"{D}/books.jsonl"); trades=Tape(f"{D}/trades.jsonl")
decs=Tape(f"{D}/decisions.jsonl"); fills=Tape(f"{D}/fills.jsonl")
BKBUF={}; BKBUF_S=20*60
DECW=[]; TRW=[]
R=dict(equity=Ring(240,120), mid_now=Ring(360,10), lock_hist=Ring(720,30),
       pulse_books=Ring(400,5), pulse_trades=Ring(400,5), dec_mix=Ring(400,5))
ACT=collections.deque(maxlen=24)

while True:
    T0=time.time(); load_evs()
    if PREV_EVQ[0] is not None and len(EVQ)>PREV_EVQ[0]:
        ACT.append(dict(t=T0,kind="EVF",
                        msg=f"+{len(EVQ)-PREV_EVQ[0]} settled markets fetched → realizing lots into P&L books"))
    PREV_EVQ[0]=len(EVQ)

    nb=0
    for b in books.read_new():
        BKBUF.setdefault(b["tk"],[]).append((b["ts"],b["bb"],b["ba"],b.get("bsz"),b.get("asz"))); nb+=1
    cutT=T0-BKBUF_S
    for tk,v in list(BKBUF.items()):
        v[:] = [r for r in v if r[0]>=cutT]

    ntr=0
    DECTK=[]
    for tr in trades.read_new(): TRW.append(tr["recv_ts"]); ntr+=1
    TRW[:] = [t for t in TRW if t>T0-600]
    ndec=0
    for d in decs.read_new():
        DECW.append((d["ts"], bool(d.get("ON")), bool(d.get("chasing")), bool(d.get("thin"))))
        DECTK.append((d["ts"], d["tk"], bool(d.get("ON")))); ndec+=1
    DECW[:] = [x for x in DECW if x[0]>T0-3600]
    DECTK[:] = [x for x in DECTK if x[0]>T0-3600]
    perTKprint=collections.Counter()
    for t_,tk_,on_ in DECTK:
        if t_>T0-3600: perTKprint[tk_]+=1


    newf=fills.read_new()
    released=0
    for key in list(OPEN.keys()):
        lst=OPEN[key]; keep=[]
        for f in lst:
            if f["ts"]+H>T0: keep.append(f); continue
            win=EVQ.get(f["tk"])
            if win is not None: _realize_tally(f,win); released+=1
            else: PENDING.append(f); released+=1
        OPEN[key]=keep
    still=[]
    for f in PENDING:
        win=EVQ.get(f["tk"])
        if win is None: still.append(f); continue
        _realize_tally(f,win)
    PENDING=still
    for f in newf:
        if f.get("model")=="MISS": MISSES[f["tier"]]+=1; continue
        FILLS_TOT[f"{f['tier']}/{f['model']}"]+=1
        if f["ts"]+H>T0: OPEN[(f["tier"],f["model"])].append(f)
        else:
            win=EVQ.get(f["tk"])
            if win is not None: _realize_tally(f,win)
            else: PENDING.append(f)

    tot_open=0.0; tot_lock=0.0; tiers_out={}; wl_all=[0,0]
    posEv=collections.defaultdict(lambda:{t:0.0 for t in TIERS})
    posLockE=collections.defaultdict(float)
    LOTS=collections.defaultdict(lambda: {"lock":0.0,"ev":None,
                                           "Lq":collections.defaultdict(float),"Sq":collections.defaultdict(float),
                                           "Lc":collections.Counter(),"Sc":collections.Counter(),
                                           "n":0})
    for t,(dep,cap,conc) in TIERS.items():
        tq=0.0; tl=0.0; led={}
        t_long_q=t_short_q=0.0; t_long_l=t_short_l=0.0
        for m in ("SWEEP","PROPT"):
            mq=0.0; ml=0.0; ne=set(); lq=sq=llq=sl=0.0
            for f in OPEN[(t,m)]:
                ep=float(f["yp"]); q=float(f["q"])
                # EXACT committed capital by KNOWN orientation:
                #   long  (taker bought NO, f.isy False): cash paid = ep*q  (at risk if settles 0)
                #   short (taker bought YES,f.isy True ): margin posted = (1-ep)*q (paid if YES wins)
                l=(ep*q) if not f["isy"] else ((1.0-ep)*q)
                mq+=q; ml+=l; ne.add(f["ev"])
                # orientation grain: maker BOUGHT YES (taker bought NO -> f["isy"]==False)
                # pays ep*q cash upfront; maker SOLD YES posts (1-ep)*q venue margin
                if f["isy"]:
                    sq+=q; sl+=(1.0-ep)*q
                    LOTS[f["tk"]]["Sq"][m]+=q
                    LOTS[f["tk"]]["Sc"][m]+=q*ep   # avg on entry-price basis
                else:
                    lq+=q; llq+=ep*q
                    LOTS[f["tk"]]["Lq"][m]+=q; LOTS[f["tk"]]["Lc"][m]+=q*ep
                LOTS[f["tk"]]["lock"]+=l; LOTS[f["tk"]]["ev"]=f["ev"]; LOTS[f["tk"]]["n"]+=1
                if m=="SWEEP":
                    posEv[f["ev"]][t]+=q; posLockE[f["ev"]]+=l
            led[m]=dict(q_open=mq,lock=ml,n_ev=len(ne),fills=FILLS_TOT[f"{t}/{m}"],
                        long_q=lq,long_lock=round(llq,2),short_q=sq,short_lock=round(sl,2))
            tq+=mq; tl+=ml
            t_long_q+=lq; t_short_q+=sq; t_long_l+=llq; t_short_l+=sl
        # deposit anatomy — EXACT venue economics by KNOWN orientation:
        # longs pay p·ct cash upfront; shorts post (1−p)·ct venue margin.
        # committed = Σ exact per-lot capital (max loss == amount committed per lot).
        wc_theoretical=cap*2                                   # both bands at 100% fills
        obs_ratio=(tl/tq) if tq>50 else None                    # live observed committed-$/ct
        realistic_max_lock=round((obs_ratio if obs_ratio else 0.75)*wc_theoretical,2)
        anatomy=dict(free=round(dep-tl,2),
                     committed=round(tl,2),
                     long_cash=round(t_long_l,2), short_margin=round(t_short_l,2),
                     long_q=round(t_long_q,1), short_q=round(t_short_q,1),
                     wc_theoretical=wc_theoretical,
                     realistic_max_lock=realistic_max_lock,
                     safety_multiple=round(dep/realistic_max_lock,2) if realistic_max_lock else None,
                     working="entries rest as maker fee=$0. LONGS pay p·ct cash upfront "
                             "(taker bought NO); SHORTS post (1−p)·ct venue margin "
                             "(taker bought YES). Each band (SWEEP upper / PROPT lower "
                             "fill-model) is an independent bound-book capped at CAP_TOT; the "
                             "one notional deposit backs BOTH books. Settle next morning: "
                             "$1 winners / $0 losers, no exit transaction.")
        tiers_out[t]=dict(deposit=dep,cap_tot=cap,conc_ev=conc,open=tq,lock=tl,worst_case=tl,
                          fills_tot=FILLS_TOT[f"{t}/SWEEP"]+FILLS_TOT[f"{t}/PROPT"],
                          misses=MISSES[t],
                          wl=[sum(WL[(t,"W",m)] for m in ("SWEEP","PROPT")),
                              sum(WL[(t,"L",m)] for m in ("SWEEP","PROPT"))],
                          realized_settle=REAL_T[t],ledgers=led,anatomy=anatomy)
        tot_open+=tq; tot_lock+=tl
        wl_all[0]+=tiers_out[t]["wl"][0]; wl_all[1]+=tiers_out[t]["wl"][1]

    rowsP=[]
    for ev,qs in posEv.items():
        pin=False
        for t,(dep,cap,conc) in TIERS.items():
            if qs[t]>=conc*0.999: pin=True; break
        rowsP.append(dict(ev=ev,
                          city=ev.split("-")[0].replace("KXHIGHT","").replace("KXHIGH",""),
                          q={t:qs[t] for t in TIERS}, lock=posLockE[ev],
                          worst=posLockE[ev], pinned=pin))
    rowsP.sort(key=lambda r:-r["lock"])

    # strike-level LOTS roster (full grain across bands): top by lock$
    lots_rows=[]
    for tk,a in LOTS.items():
        def avg(c,q):
            tot=sum(c.values()); qv=sum(q.values())
            return round(tot/qv,3) if qv else 0.0
        lots_rows.append(dict(tk=tk,ev=a["ev"],lock=round(a["lock"],2),
                              sqLq=round(a["Lq"]["SWEEP"],1),sqSq=round(a["Sq"]["SWEEP"],1),
                              ptLq=round(a["Lq"]["PROPT"],1),ptSq=round(a["Sq"]["PROPT"],1),
                              avgLq=avg(a["Lc"],a["Lq"]),avgSq=avg(a["Sc"],a["Sq"]),
                              n=a["n"]))
    lots_rows.sort(key=lambda r:-r["lock"])
    ladder=ladder_state()
    day_real={}
    for t in TIERS:
        day_real[t]={d:round(v,2) for (tt,d),v in REAL_D.items() if tt==t}

    mkts=[]
    for tk,v in BKBUF.items():
        if not v: continue
        last=v[-1]; m_now=(last[1]+last[2])/2.0
        old=None
        cut5=T0-300
        for r in v:
            if r[0]<=cut5: old=r
        d_mid=None if old is None else (m_now-(old[1]+old[2])/2.0)
        bsz=(v[-1][3] or 0); asz=v[-1][4] or 0
        hit_share=(asz/(asz+bsz)) if (asz+bsz)>0 else 0.5
        p60=perTKprint[tk]
        mkts.append(dict(tk=tk,bb=last[1],ba=last[2],spread_c=(last[2]-last[1])*100,
                         mid=m_now,d_mid_5m=d_mid,hit_share=hit_share,
                         age_s=T0-last[0],prints60=p60,on60=p60))
    mkts.sort(key=lambda m:(-m["prints60"],-m["hit_share"]))

    R["equity"].push(T0,sum(REAL_T.values()))
    R["lock_hist"].push(T0,tot_lock)
    R["pulse_books"].push(T0,sum(len(v) for v in BKBUF.values()))
    R["pulse_trades"].push(T0,len(TRW))
    onr=(sum(1 for x in DECW if x[1])/max(1,len(DECW)))
    R["dec_mix"].push(T0,onr)
    R["mid_now"].push(T0,sum(REAL_T.values()))

    hb_age=999; cyc=0; err=0
    try:
        lines=open(f"{D}/state.jsonl").read().strip().splitlines()
        if lines:
            j=json.loads(lines[-1]); hb_age=T0-j.get("ts",0); cyc=j.get("cyc",0); err=j.get("err",0)
    except Exception: pass
    regime="PREXMAS" if T0<XMAS_TS else ("XMASWK" if T0<POST_TS else "POST")
    days=int(max(0,(VERDICT_TS-T0)//86400))

    pb=R["pulse_books"].buf
    books_ps=round(((pb[-1][1]-pb[0][1])/(pb[-1][0]-pb[0][0]))if len(pb)>1 and pb[-1][0]>pb[0][0]+4 else nb/TICK,2)
    span=(TRW[-1]-TRW[0]) if len(TRW)>1 else 0
    trades_pm=round(len(TRW)/max(span,TICK*4)*60*(span>30),1) if TRW else 0.0
    snap=dict(v=1,t=round(T0,3),engine_hb_age=round(hb_age,1),cyc=cyc,err=err,
              regime=regime,days_to_verdict=days,
              books_ps=books_ps,trades_pm=trades_pm,
              dec_pm=None,on_rate_1h=onr,on_total_dec=len(DECW),
              off_chase_1h=sum(1 for x in DECW if x[2]),off_thin_1h=sum(1 for x in DECW if x[3]),
              kpi=dict(deposits_tot=sum(v[0] for v in TIERS.values()),lock_tot=tot_lock,
                       lock_pct_base=(tot_lock/sum(v[0] for v in TIERS.values())),
                       open_ct=tot_open,cap_tot_all=sum(v[1]*2 for v in TIERS.values()),
                       realized_settle=sum(REAL_T.values()),wl=wl_all,
                       worst_case_tot=tot_lock),
              tiers=tiers_out,positions=rowsP[:14],markets=mkts[:16],lots=lots_rows[:22],
              ladder=ladder,day_realized=day_real,
              rings={k:[{"t":t,"v":v} for t,v in buf.buf] for k,buf in R.items()},
              activity=list(ACT)[-8:])
    tmp=OUT+".tmp"
    with open(tmp,"w") as fh: json.dump(snap,fh,separators=(",",":"))
    os.replace(tmp,OUT)
    try:
        with open(OUT2+".tmp","w") as fh: fh.write(open(OUT).read())
        os.replace(OUT2+".tmp",OUT2)
    except Exception: pass
    time.sleep(max(0.0,TICK-(time.time()-T0)))
