#!/usr/bin/env python3
# dashserv.py — LP1 dashboard snapshot generator (daemon behind ops/kalshiP-dash.service).
# Tails engine tapes in ~/kalshi/data/lp1 every ~5s, maintains in-memory incremental state,
# writes ATOMIC dashboard/public/snapshot.json for the frontend.
# Read-only vs engine data. On restart: open ledgers rebuilt from fills.jsonl (last 36h);
# settled-realized P&L counts are preserved via recomputing all fills older-than-now against evALL.
#
# Frozen-LP1-consistent accounting:
#   lock$/lot  = max(ep, 1-ep) * q          (venue posts max loss = our worst case)
#   short YES @yp (taker bought yes) : pnl = (yp - W) * q     where W∈{1,0} payout
#   long  YES @cost yp (taker bought no): pnl = (W - yp) * q
#   realized_settle uses ONLY resolved results from data/lp1/evALL.jsonl. Nothing intraday is guessed.
import json, os, re, sys, time, collections, datetime as dt

D       = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/kalshi/data/lp1")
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
EVAL_FROM  = dt.datetime(2026, 12, 1, 0, 0, tzinfo=dt.timezone.utc).timestamp()   # frozen P-window start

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
DAYCT=collections.Counter()             # (tier,model,"YYYY-MM-DD") -> contracts filled that UTC day
def _day_ct(f):
    d=dt.datetime.fromtimestamp(f["ts"],dt.timezone.utc).strftime("%Y-%m-%d")
    DAYCT[(f["tier"],f["model"],d)]+=float(f["q"])
# Virtual halt ladder (TELEMETRY ONLY — paper mode has NO halts by frozen design).
# Prereg amendment A1 (2026-11-27, additive, pre-first-settle): ladder thresholds prorated
# linearly by deposit: tier_ladder = dep/1000 x {-150/day, -400/week, -600/month}.
LADDER={"day":-150.0,"week":-400.0,"month":-600.0}
TRIPS=collections.Counter(); LASTTRIP={}
PREV_EVQ=[None]        # [len(EVQ) of previous tick] -> detects nightly EVF arrivals
# frozen-criteria progress accumulators (gated to fills ts >= EVAL_FROM):
CR_M={}; CR_Q={}; CR_WL={}; CR_EV={}; CR_DAYS={}; CR_DAYN={}
CR_EQ={}; CR_PK={}; CR_DDV={}

load_evs()
log(f"boot: evALL={len(EVQ):,} resolved markets")

def _realize_tally(f,win):
    ep=float(f["yp"]); q=float(f["q"]); isy=bool(f["isy"])
    pnl=((ep-(1.0 if win else 0.0))*q) if isy else (((1.0 if win else 0.0)-ep)*q)
    REAL_T[f["tier"]]+=pnl
    day=dt.datetime.fromtimestamp(f["ts"],dt.timezone.utc).strftime("%Y-%m-%d")
    k=(f["tier"],day)
    REAL_D[k]=REAL_D.get(k,0.0)+pnl
    WL[(f["tier"],"W" if pnl>0 else ("L" if pnl<0 else "Z"),f["model"])]+=1
    # ---- frozen-criteria progress accumulators: only fills INSIDE the P-window count ----
    if f["ts"]>=EVAL_FROM:
        kk=(f["tier"],f["model"])
        CR_M[kk]=CR_M.get(kk,0.0)+pnl
        CR_Q[kk]=CR_Q.get(kk,0.0)+q
        wl=CR_WL.setdefault(kk,[0,0])
        if pnl>0: wl[0]+=1
        elif pnl<0: wl[1]+=1
        CR_EV.setdefault(kk,set()).add(f["ev"])
        if f["model"]=="PROPT":                    # P3 day-robustness is defined on PROPT
            dk=(f["tier"],day)
            CR_DAYS[dk]=CR_DAYS.get(dk,0.0)+pnl
            CR_DAYN[f["tier"]]=CR_DAYN.get(f["tier"],set())|{day}
        _upd_maxdd(f["tier"],pnl,day)
    return pnl

# criterion-state helpers (in-window only) -----------------------------------
def _upd_maxdd(tier,pnl,day):
    """running peak/trough of the IN-WINDOW cumulative settle series per tier (P4 proxy)."""
    days=CR_EQ.setdefault(tier,[])
    if not days or days[-1][0]!=day:
        days.append([day,(days[-1][1] if days else 0.0)+pnl])
    else:
        days[-1][1]=days[-1][1]+pnl
    cur=days[-1][1]
    CR_PK[tier]=max(CR_PK.get(tier,cur),cur)
    CR_DDV[tier]=min(CR_DDV.get(tier,0.0),cur-CR_PK[tier])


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

# ---------------------------------------------------------------------------
# Engine coverage / outage accounting (telemetry only; verdict unaffected).
# A "gap" is any stretch > GAP_S with no book snapshot. For each gap we estimate
# what the engine would have filled had it been up, using the hour-of-day fill
# rate observed while it WAS up (fills per covered-second per UTC clock-hour).
# ---------------------------------------------------------------------------
GAP_S = 600.0
_TS_RE = re.compile(rb'"ts":\s*([0-9.]+)')
def _scan_book_ts(path):
    """yield book timestamps cheaply (no full json parse)."""
    with open(path, "rb") as fh:
        for ln in fh:
            m = _TS_RE.search(ln, 0, 40)
            if m:
                try: yield float(m.group(1))
                except ValueError: pass
def _covered_intervals(path):
    iv=[]; a=None; prev=None
    for ts in _scan_book_ts(path):
        if prev is None: a=ts
        elif ts-prev>GAP_S:
            iv.append((a,prev)); a=ts
        prev=ts
    if a is not None and prev is not None: iv.append((a,prev))
    return iv
def _hour_profile(intervals):
    """fills/contracts per covered-second for each UTC clock-hour, from non-MISS fills inside covered intervals."""
    cov=[0.0]*24
    for a,b in intervals:
        t=a
        while t<b:
            h=int((t%86400)//3600); nxt=min(b,(t//3600+1)*3600)
            cov[h]+=nxt-t; t=nxt
    nf=[0.0]*24; nq=[0.0]*24
    ivs=sorted(intervals); j=0
    for l in open(f"{D}/fills.jsonl"):
        try: f=json.loads(l)
        except Exception: continue
        if f.get("model")=="MISS": continue
        ts=f["ts"]
        while j<len(ivs) and ivs[j][1]<ts: j+=1
        if j>=len(ivs) or ts<ivs[j][0]: continue   # fill outside covered time (shouldn't happen)
        h=int((ts%86400)//3600); nf[h]+=1; nq[h]+=float(f["q"])
    rf=[(nf[h]/cov[h]) if cov[h]>3600 else 0.0 for h in range(24)]
    rq=[(nq[h]/cov[h]) if cov[h]>3600 else 0.0 for h in range(24)]
    return rf,rq,sum(cov)
def _expect(a,b,rf,rq):
    ef=eq=0.0; t=a
    while t<b:
        h=int((t%86400)//3600); nxt=min(b,(t//3600+1)*3600)
        ef+=rf[h]*(nxt-t); eq+=rq[h]*(nxt-t); t=nxt
    return ef,eq
COV={"iv":[], "rf":[0.0]*24, "rq":[0.0]*24, "gaps":[], "open":None, "last_ts":None, "built":0.0}
def _build_coverage():
    t0=time.time()
    iv=_covered_intervals(f"{D}/books.jsonl")
    if not iv: return
    rf,rq,covs=_hour_profile(iv)
    gaps=[]
    for (a0,b0),(a1,b1) in zip(iv,iv[1:]):
        ef,eq=_expect(b0,a1,rf,rq)
        gaps.append(dict(a=round(b0,1),b=round(a1,1),dur_s=round(a1-b0,1),exp_fills=round(ef),exp_ct=round(eq),open=False))
    COV.update(iv=iv,rf=rf,rq=rq,gaps=gaps,last_ts=iv[-1][1],built=time.time(),cov_s=covs)
    log(f"coverage: {len(iv)} covered intervals, {len(gaps)} gaps >{GAP_S:.0f}s, profile from {covs/3600:.1f}h up-time ({time.time()-t0:.1f}s)")
def _coverage_tick(T0,new_book_ts):
    """live gap tracking: open a gap when books go quiet; close + estimate when they resume."""
    if new_book_ts:
        if COV["open"] is not None:
            a=COV["open"]; b=min(new_book_ts); ef,eq=_expect(a,b,COV["rf"],COV["rq"])
            COV["gaps"].append(dict(a=round(a,1),b=round(b,1),dur_s=round(b-a,1),exp_fills=round(ef),exp_ct=round(eq),open=False))
            COV["open"]=None
            ACT.append(dict(t=T0,kind="ENGINE",msg=f"books resumed after {(b-a)/3600:.1f}h gap — ≈{ef:,.0f} fills / {eq:,.0f} ct not observed"))
        COV["last_ts"]=max(new_book_ts)
    elif COV["open"] is None and COV["last_ts"] is not None and T0-COV["last_ts"]>GAP_S:
        COV["open"]=COV["last_ts"]
        ACT.append(dict(t=T0,kind="ENGINE",msg=f"no books for {(T0-COV['last_ts'])/60:.0f} min — engine gap opened"))
def coverage_out(T0):
    gaps=list(COV["gaps"])
    if COV["open"] is not None:
        a=COV["open"]; ef,eq=_expect(a,T0,COV["rf"],COV["rq"])
        gaps.append(dict(a=round(a,1),b=round(T0,1),dur_s=round(T0-a,1),exp_fills=round(ef),exp_ct=round(eq),open=True))
    since=COV["iv"][0][0] if COV["iv"] else T0
    down=sum(g["dur_s"] for g in gaps); span=max(1.0,T0-since)
    return dict(since=round(since,1),span_s=round(span,1),down_s=round(down,1),
                uptime_pct=round(100.0*(1-down/span),2),
                gaps=gaps[-20:],n_gaps=len(gaps),
                lost_fills=round(sum(g["exp_fills"] for g in gaps)),
                lost_ct=round(sum(g["exp_ct"] for g in gaps)),
                profile_h=round(COV.get("cov_s",0)/3600,1),
                rate_fph=[round(r*3600,1) for r in COV["rf"]],
                basis=f"gap = no book snapshot for >{GAP_S:.0f}s; estimate = observed hour-of-day fill rate while up × gap seconds (non-MISS fills)")

cutoff=time.time()-36*3600
for l in open(f"{D}/fills.jsonl"):
    try: f=json.loads(l)
    except Exception: continue
    if f.get("model")=="MISS": MISSES[f["tier"]]+=1; continue
    FILLS_TOT[f"{f['tier']}/{f['model']}"]+=1; _day_ct(f)
    rel=f["ts"]+H
    if rel<=time.time():
        # already released before boot — realize it now against evALL if resolvable
        tk=f["tk"]; win=EVQ.get(tk)
        if win is not None:
            _realize_tally(f,win)
        else:
            PENDING.append(f)
    else:
        OPEN[(f["tier"],f["model"])].append(f)

books=Tape(f"{D}/books.jsonl"); trades=Tape(f"{D}/trades.jsonl")
_build_coverage()
decs=Tape(f"{D}/decisions.jsonl"); fills=Tape(f"{D}/fills.jsonl")
BKBUF={}; BKBUF_S=20*60
DECW=[]; TRW=[]
R=dict(equity=Ring(240,120), mid_now=Ring(360,10), lock_hist=Ring(720,30),
       pulse_books=Ring(400,5), pulse_trades=Ring(400,5), dec_mix=Ring(400,5))
ACT=collections.deque(maxlen=24)
# per-account series (no pooling): settle-cum equity + committed$ history
RT={t:dict(equity=Ring(240,120), lock_hist=Ring(720,30), unreal=Ring(720,30), total=Ring(720,30)) for t in TIERS}

def _mid(tk):
    """latest book mid for a strike (None if no book in the 20-min buffer)"""
    v=BKBUF.get(tk)
    if not v: return None
    _,bb,ba=v[-1][:3]
    if bb is None or ba is None: return None
    return (bb+ba)/2.0

def _unreal(fs):
    """mark-to-mid of unsettled lots. maker long YES (taker bought NO, isy False): (mid-ep)*q;
       maker short YES (isy True): (ep-mid)*q. Telemetry only — verdict is settle-basis."""
    u=0.0; marked=0; n=0
    for f in fs:
        n+=1; m=_mid(f["tk"])
        if m is None: continue
        ep=float(f["yp"]); q=float(f["q"])
        u+=((ep-m)*q) if f["isy"] else ((m-ep)*q); marked+=1
    return u,marked,n

while True:
    T0=time.time(); load_evs()
    if PREV_EVQ[0] is not None and len(EVQ)>PREV_EVQ[0]:
        ACT.append(dict(t=T0,kind="EVF",
                        msg=f"+{len(EVQ)-PREV_EVQ[0]} settled markets fetched → realizing lots into P&L books"))
    PREV_EVQ[0]=len(EVQ)

    nb=0; _nbts=[]
    for b in books.read_new():
        BKBUF.setdefault(b["tk"],[]).append((b["ts"],b["bb"],b["ba"],b.get("bsz"),b.get("asz"))); nb+=1; _nbts.append(b["ts"])
    _coverage_tick(T0,_nbts)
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
        FILLS_TOT[f"{f['tier']}/{f['model']}"]+=1; _day_ct(f)
        if f["ts"]+H>T0: OPEN[(f["tier"],f["model"])].append(f)
        else:
            win=EVQ.get(f["tk"])
            if win is not None: _realize_tally(f,win)
            else: PENDING.append(f)

    tot_open=0.0; tot_lock=0.0; tiers_out={}; wl_all=[0,0]
    posEv=collections.defaultdict(lambda:{t:0.0 for t in TIERS})
    posLockE=collections.defaultdict(float)
    posLockT=collections.defaultdict(lambda:{t:0.0 for t in TIERS})   # ev -> tier -> committed$ (both bands)
    posQT=collections.defaultdict(lambda:{t:0.0 for t in TIERS})      # ev -> tier -> ct (both bands)
    LOTS_T={t:collections.defaultdict(lambda: {"lock":0.0,"ev":None,
                                           "Lq":collections.defaultdict(float),"Sq":collections.defaultdict(float),
                                           "Lc":collections.Counter(),"Sc":collections.Counter(),
                                           "n":0}) for t in TIERS}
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
                LT=LOTS_T[t][f["tk"]]
                if f["isy"]:
                    sq+=q; sl+=(1.0-ep)*q
                    LOTS[f["tk"]]["Sq"][m]+=q
                    LOTS[f["tk"]]["Sc"][m]+=q*ep   # avg on entry-price basis
                    LT["Sq"][m]+=q; LT["Sc"][m]+=q*ep
                else:
                    lq+=q; llq+=ep*q
                    LOTS[f["tk"]]["Lq"][m]+=q; LOTS[f["tk"]]["Lc"][m]+=q*ep
                    LT["Lq"][m]+=q; LT["Lc"][m]+=q*ep
                LOTS[f["tk"]]["lock"]+=l; LOTS[f["tk"]]["ev"]=f["ev"]; LOTS[f["tk"]]["n"]+=1
                LT["lock"]+=l; LT["ev"]=f["ev"]; LT["n"]+=1
                posLockT[f["ev"]][t]+=l; posQT[f["ev"]][t]+=q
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
        # ---- frozen-criterion live progress (P-window only; verdict is eval-script-only) --
        def _crit_for(m):
            kk=(t,m)
            M=CR_M.get(kk,0.0); Q=CR_Q.get(kk,0.0); wl=CR_WL.get(kk,[0,0])
            evs=len(CR_EV.get(kk,set()))
            exp_c=(100.0*M/Q) if Q>0 else None          # cents/contract realized
            return dict(model=m,settled_pnl=round(M,2),ct=round(Q,1),
                        exp_c=(round(exp_c,3) if exp_c is not None else None),
                        wl=wl,events=evs,
                        pct_of_ct_min=round(100*Q/8000,1))   # progress toward P1 ct>=8,000
        crit=dict(
            in_window=time.time()>=EVAL_FROM,
            window="DEC01–26",
            sweep=_crit_for("SWEEP"), propt=_crit_for("PROPT"),
            p1_thr={"exp_c":0.35,"ct":8000,"events":20},
            days={d:round(v,2) for (tt,d),v in CR_DAYS.items() if tt==t},
            days_pos=sum(1 for d,v in ((d,v) for (tt,d),v in CR_DAYS.items() if tt==t) if v>0),
            days_tot=len(CR_DAYN.get(t,set())),
            maxdd=round(CR_DDV.get(t,0.0),2),       # negative $ ; P4 guard: |maxdd| <= deposit
        )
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
        _today=dt.datetime.fromtimestamp(T0,dt.timezone.utc).strftime("%Y-%m-%d")
        _ur=_unreal([f for m_ in ("SWEEP","PROPT") for f in OPEN[(t,m_)]]+[f for f in PENDING if f["tier"]==t])
        tiers_out[t]=dict(deposit=dep,cap_tot=cap,conc_ev=conc,open=tq,lock=tl,worst_case=tl,
                          fills_tot=FILLS_TOT[f"{t}/SWEEP"]+FILLS_TOT[f"{t}/PROPT"],
                          misses=MISSES[t],
                          wl=[sum(WL[(t,"W",m)] for m in ("SWEEP","PROPT")),
                              sum(WL[(t,"L",m)] for m in ("SWEEP","PROPT"))],
                          realized_settle=REAL_T[t],ledgers=led,anatomy=anatomy,crit=crit,
                          # released lots still waiting on next-morning settled results (this account only)
                          day_ct={m_:round(DAYCT[(t,m_,_today)],1) for m_ in ("SWEEP","PROPT")},
                          unreal=round(_ur[0],2), unreal_cov=round(_ur[1]/_ur[2],3) if _ur[2] else 1.0,
                          pending=dict(n=sum(1 for f in PENDING if f["tier"]==t),
                                       ct=round(sum(float(f["q"]) for f in PENDING if f["tier"]==t),1)))
        tot_open+=tq; tot_lock+=tl
        wl_all[0]+=tiers_out[t]["wl"][0]; wl_all[1]+=tiers_out[t]["wl"][1]

    rowsP=[]
    for ev in posLockT: posEv[ev]            # touch: PROPT-only events get a row too
    for ev,qs in posEv.items():
        pin=False
        for t,(dep,cap,conc) in TIERS.items():
            if qs[t]>=conc*0.999: pin=True; break
        rowsP.append(dict(ev=ev,
                          city=ev.split("-")[0].replace("KXHIGHT","").replace("KXHIGH",""),
                          q={t:qs[t] for t in TIERS}, lock=posLockE[ev],
                          lock_t={t:round(posLockT[ev][t],2) for t in TIERS},
                          q_all={t:round(posQT[ev][t],1) for t in TIERS},
                          worst=posLockE[ev], pinned=pin))
    rowsP.sort(key=lambda r:-r["lock"])

    # strike-level LOTS roster (full grain across bands): top by lock$
    def _lot_rows(src):
        def avg(c,q):
            tot=sum(c.values()); qv=sum(q.values())
            return round(tot/qv,3) if qv else 0.0
        rows=[dict(tk=tk,ev=a["ev"],lock=round(a["lock"],2),
                   sqLq=round(a["Lq"]["SWEEP"],1),sqSq=round(a["Sq"]["SWEEP"],1),
                   ptLq=round(a["Lq"]["PROPT"],1),ptSq=round(a["Sq"]["PROPT"],1),
                   avgLq=avg(a["Lc"],a["Lq"]),avgSq=avg(a["Sc"],a["Sq"]),
                   n=a["n"]) for tk,a in src.items()]
        rows.sort(key=lambda r:-r["lock"])
        return rows
    lots_rows=_lot_rows(LOTS)
    lots_t={t:_lot_rows(LOTS_T[t])[:16] for t in TIERS}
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
    for t in TIERS:
        RT[t]["equity"].push(T0,REAL_T[t])
        RT[t]["lock_hist"].push(T0,tiers_out[t]["lock"])
        RT[t]["unreal"].push(T0,tiers_out[t]["unreal"])
        RT[t]["total"].push(T0,REAL_T[t]+tiers_out[t]["unreal"])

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
              tiers=tiers_out,positions=rowsP[:14],markets=mkts[:16],lots=lots_rows[:22],lots_t=lots_t,
              rings_t={t:{k:[{"t":x,"v":v} for x,v in buf.buf] for k,buf in RT[t].items()} for t in TIERS},
              ladder=ladder,day_realized=day_real,
              rings={k:[{"t":t,"v":v} for t,v in buf.buf] for k,buf in R.items()},
              activity=list(ACT)[-8:],
              coverage=coverage_out(T0))
    tmp=OUT+".tmp"
    with open(tmp,"w") as fh: json.dump(snap,fh,separators=(",",":"))
    os.replace(tmp,OUT)
    try:
        with open(OUT2+".tmp","w") as fh: fh.write(open(OUT).read())
        os.replace(OUT2+".tmp",OUT2)
    except Exception: pass
    time.sleep(max(0.0,TICK-(time.time()-T0)))
