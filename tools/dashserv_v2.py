#!/usr/bin/env python3
# dashserv_v2.py — LP2 (STUDY A4, Window A CROSS-FAST) dashboard snapshot daemon.
# Tails data/lp2/ engine tapes every ~5s and writes ATOMIC dashboard/{public,dist}/snapshot.json (schema v2).
# Read-only vs engine data. TELEMETRY ONLY — the frozen verdict is studies/05-live-paper/prereg_eval_v2.py, run once at close.
#
# CROSS exit pricing + live criteria follow prereg_eval_v2.py as amended by A5 (2026-12-05):
#   exit book = FIRST book snapshot of that ticker with ts >= rel (bisect_left); if |book_ts - rel| > 30s -> UNRESOLVED.
#   (only if the tape has no book >= rel at all does eval fall back to the last earlier book, also within 30s.)
#   isy True  (taker bought YES, maker SHORT YES @yp): cover at ba  -> pnl = (yp - ba)*q - fee(q, ba)
#   isy False (taker bought NO,  maker LONG  YES @yp): sell  at bb  -> pnl = (bb - yp)*q - fee(q, bb)
#   fee(q,px) = ceil(0.07*q*px*(1-px)*10000)/10000
# On restart everything is rebuilt by streaming the full tapes (fills first, then books) — no state file.
import json, os, sys, time, math, heapq, random, bisect, collections, datetime as dt

D    = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/kalshi/data/lp2")
OUT  = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
         os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dashboard", "public", "snapshot.json")
OUT2 = OUT.replace("/public/", "/dist/")
for p in (OUT, OUT2): os.makedirs(os.path.dirname(p), exist_ok=True)

TICK = 5.0; TOL = 30.0; UNRES_WAIT = TOL + 15.0
TIERS = {"T100": (100.0, 4, 1), "T600": (600.0, 25, 3), "T1000": (1000.0, 120, 12), "T2500": (2500.0, 300, 30)}
MODELS = ("CROSS30", "CROSS60", "CROSS120"); PRIMARY = "CROSS30"; P7_MULT = 3
P1 = dict(exp_c=0.35, ct=8000, events=20); P3_FRAC = 0.80; P6_LO, P6_HI = 0.25, 0.75; P6_SPACING = 1.5
NB = 600

def log(m): print(f"[{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M:%S}] {m}", flush=True)
def taker_fee(q, px): return math.ceil(0.07 * q * px * (1.0 - px) * 10000) / 10000.0
def utcday(ts): return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d")

END = float(open(f"{D}/.papermaker_v2.deadline").read())
A_FROM = END - 7 * 86400

class Tape:
    def __init__(self, path):
        self.path = path; self.pos = 0
        if not os.path.exists(path): open(path, "a").close()
    def read_new(self):
        with open(self.path, "rb") as fh:
            fh.seek(self.pos); chunk = fh.read()
        cut = chunk.rfind(b"\n") + 1            # never consume a half-written line
        self.pos += cut; out = []
        for ln in chunk[:cut].splitlines():
            try: out.append(json.loads(ln))
            except Exception: pass
        return out

# ---------------- state ----------------
WAIT = collections.defaultdict(list)        # tk -> heap [rel, seq, fill]  awaiting exit book
LASTBK = {}                                 # tk -> (ts,bb,ba,bsz,asz)
BKBUF = collections.defaultdict(collections.deque)   # tk -> recent books (20 min) for market table
OPEN = collections.defaultdict(list)        # (tier,model) -> fills with rel > now
EXITS = collections.defaultdict(list)       # (tier,model) -> [(t_exit, pnl, q, fee, ev, day_idx, ts_entry)]
UNRES = collections.Counter(); MISS = collections.Counter(); NFILL = collections.Counter(); QFILL = collections.Counter()
RECENT = collections.deque(maxlen=40)       # recent resolved exits, all tiers/models
DEC = collections.deque()                   # (ts, ON, chasing, thin) last 1h
DECW = dict(n=0, on=0, last_ts=None, gaps=[])   # in-window decision stats (gaps capped list for median)
PRINTS = collections.defaultdict(collections.deque)
GAPS = dict(last=None, n120=0, s120=0.0, longest=0.0)  # book-feed gaps > 120s (P5)
ACT = collections.deque(maxlen=30)
SPACING = []                                # A5 P6: per-ticker book-poll spacing (s), in-window, <=120s
seq = 0

def on_fill(f):
    global seq
    if f.get("model") == "MISS": MISS[f["tier"]] += 1; return
    if f.get("model") not in MODELS: return
    k = (f["tier"], f["model"]); NFILL[k] += 1; QFILL[k] += float(f["q"])
    seq += 1; heapq.heappush(WAIT[f["tk"]], [f["rel"], seq, f])
    OPEN[k].append(f)

def resolve(f, bts, bb, ba):
    k = (f["tier"], f["model"])
    if bts is None or abs(bts - f["rel"]) > TOL:
        UNRES[k] += 1; return
    isy = bool(f["isy"]); ep = float(f["yp"]); q = float(f["q"])
    px = ba if isy else bb; fee = taker_fee(q, px)
    pnl = ((ep - px) * q if isy else (px - ep) * q) - fee
    day = int((f["ts"] - A_FROM) // 86400)
    EXITS[k].append((f["rel"], pnl, q, fee, f["ev"], day, f["ts"]))
    RECENT.append(dict(t=round(f["rel"], 1), tier=f["tier"], model=f["model"], tk=f["tk"],
                       side="SHORT" if isy else "LONG", ep=ep, xp=px, q=round(q, 2),
                       fee=round(fee, 4), pnl=round(pnl, 4), c_ct=round(100 * pnl / q, 2) if q else 0))

def on_book(b):
    tk = b["tk"]; ts = b["ts"]
    g = GAPS["last"]
    if g is not None and ts - g > 120:
        GAPS["n120"] += 1; GAPS["s120"] += ts - g; GAPS["longest"] = max(GAPS["longest"], ts - g)
    GAPS["last"] = ts if g is None else max(g, ts)
    h = WAIT.get(tk)
    while h and h[0][0] <= ts:
        _, _, f = heapq.heappop(h); resolve(f, ts, b["bb"], b["ba"])
    lb = LASTBK.get(tk)
    if lb and A_FROM <= ts < END and 0 < ts - lb[0] <= 120:
        SPACING.append(ts - lb[0])
        if len(SPACING) > 400000: del SPACING[:200000]
    LASTBK[tk] = (ts, b["bb"], b["ba"], b.get("bsz") or 0, b.get("asz") or 0)
    BKBUF[tk].append((ts, b["bb"], b["ba"]))

def expire_waits(now):
    """no book >= rel yet and rel is long past -> any later book is > TOL away: unresolved (same as eval)."""
    for tk, h in WAIT.items():
        while h and now - h[0][0] > UNRES_WAIT:
            _, _, f = heapq.heappop(h)
            UNRES[(f["tier"], f["model"])] += 1

def on_dec(d):
    if d.get("ON") is None: return
    ts = d["ts"]; on = bool(d["ON"])
    DEC.append((ts, on, bool(d.get("chasing")), bool(d.get("thin"))))
    PRINTS[d["tk"]].append((ts, on))
    if A_FROM <= ts < END:
        DECW["n"] += 1; DECW["on"] += on
        if DECW["last_ts"] is not None: DECW["gaps"].append(ts - DECW["last_ts"])
        DECW["last_ts"] = ts
        if len(DECW["gaps"]) > 200000: DECW["gaps"] = DECW["gaps"][-100000:]

# ---------------- boot: stream full tapes ----------------
t0 = time.time()
fills_t = Tape(f"{D}/fills.jsonl"); books_t = Tape(f"{D}/books.jsonl")
decs_t = Tape(f"{D}/decisions.jsonl"); trades_t = Tape(f"{D}/trades.jsonl")
for f in fills_t.read_new(): on_fill(f)
with open(books_t.path, "rb") as fh:
    data = fh.read(); cut = data.rfind(b"\n") + 1; books_t.pos = cut
    for ln in data[:cut].splitlines():
        try: on_book(json.loads(ln))
        except Exception: pass
    del data
for d in decs_t.read_new(): on_dec(d)
trades_t.read_new()
expire_waits(time.time())
log(f"boot {time.time()-t0:.1f}s window A {utcday(A_FROM)} -> {utcday(END)} "
    f"exits={sum(len(v) for v in EXITS.values())} unresolved={sum(UNRES.values())}")
ACT.append(dict(t=time.time(), kind="DASH", msg="dashboard daemon (re)built from full data/lp2 tapes"))

# ---------------- metrics ----------------
BOOT_CACHE = {}
def boot_ci(tier, now):
    """day×event-cluster bootstrap of CROSS30 net ¢/ct (ratio estimator). Cached 60s."""
    c = BOOT_CACHE.get(tier)
    if c and now - c[0] < 60: return c[1]
    cl = collections.defaultdict(lambda: [0.0, 0.0])
    for (_, pnl, q, _, ev, day, _) in EXITS[(tier, PRIMARY)]:
        r = cl[(ev, day)]; r[0] += pnl; r[1] += q
    keys = list(cl.values())
    if len(keys) < 5: out = None
    else:
        rng = random.Random(20261205); n = len(keys); m = []
        for _ in range(NB):
            sp = sq = 0.0
            for _ in range(n):
                a = keys[rng.randrange(n)]; sp += a[0]; sq += a[1]
            if sq > 0: m.append(100 * sp / sq)
        m.sort(); out = (round(m[int(.025 * len(m))], 3), round(m[int(.975 * len(m)) - 1], 3), n)
    BOOT_CACHE[tier] = (now, out); return out

def arm_stats(k):
    ex = EXITS[k]; net = sum(e[1] for e in ex); q = sum(e[2] for e in ex); fee = sum(e[3] for e in ex)
    w = sum(1 for e in ex if e[1] > 0); l = sum(1 for e in ex if e[1] < 0)
    return dict(n=len(ex), ct=round(q, 1), net=round(net, 2), fees=round(fee, 2), gross=round(net + fee, 2),
                exp_c=round(100 * net / q, 3) if q else None, wl=[w, l], unres=UNRES[k],
                fills=NFILL[k], ct_filled=round(QFILL[k], 1))

def equity_series(k, maxpts=300):
    ex = sorted(EXITS[k], key=lambda e: e[0]); out = []; cum = 0.0
    step = max(1, len(ex) // maxpts)
    for i, e in enumerate(ex):
        cum += e[1]
        if i % step == 0 or i == len(ex) - 1: out.append(dict(t=round(e[0], 1), v=round(cum, 4)))
    return out

def state_rows():
    try: return [json.loads(l) for l in open(f"{D}/state.jsonl") if l.strip()]
    except Exception: return []

def engine_log():
    starts = []; tail = []
    try:
        for l in open(f"{D}/paperA.log"):
            if "papermaker_v2 LP2" in l and " start " in l: starts.append(l[1:20])
            tail.append(l.rstrip())
    except Exception: pass
    return starts, tail[-6:]

PREV = dict(p7={}, starts=None, unres=0, killed=False)

while True:
    T0 = time.time()
    for f in fills_t.read_new(): on_fill(f)
    nb = 0
    for b in books_t.read_new(): on_book(b); nb += 1
    for d in decs_t.read_new(): on_dec(d)
    ntr = len(trades_t.read_new())
    expire_waits(T0)
    for k in list(OPEN): OPEN[k] = [f for f in OPEN[k] if f["rel"] > T0]
    while DEC and DEC[0][0] < T0 - 3600: DEC.popleft()
    for tk, v in BKBUF.items():
        while v and v[0][0] < T0 - 1200: v.popleft()
    for tk, v in PRINTS.items():
        while v and v[0][0] < T0 - 3600: v.popleft()

    st = state_rows(); last = st[-1] if st else {}
    starts, logtail = engine_log()
    p7 = last.get("p7", {}) or {}
    killed = bool(last.get("killed", False))
    if PREV["starts"] is not None and len(starts) > PREV["starts"]:
        ACT.append(dict(t=T0, kind="ENGINE", msg=f"engine restart #{len(starts)-1} at {starts[-1]}Z (resumed from tapes)"))
    PREV["starts"] = len(starts)
    for t, n in p7.items():
        if n > PREV["p7"].get(t, 0): ACT.append(dict(t=T0, kind="P7", msg=f"{t} max-open hard stop tripped (total {n})"))
    PREV["p7"] = dict(p7)
    if killed and not PREV["killed"]: ACT.append(dict(t=T0, kind="KILL", msg="stale-book kill-switch ENGAGED — admissions paused"))
    if PREV["killed"] and not killed: ACT.append(dict(t=T0, kind="KILL", msg="kill-switch released — books fresh"))
    PREV["killed"] = killed
    un = sum(UNRES.values())
    if un > PREV["unres"]: ACT.append(dict(t=T0, kind="UNRES", msg=f"+{un-PREV['unres']} exits UNRESOLVED (no book within ±30s)"))
    PREV["unres"] = un

    # P5 ops: errors between state rows; restarts; gaps
    errs = [s.get("err", 0) for s in st]; cyc_tot = sum(1 for _ in st) * 200
    err_cycles = sum(1 for a, b in zip([0] + errs, errs) if b > a) if errs else 0
    on_w = DECW["on"] / DECW["n"] if DECW["n"] else None
    sp = sorted(SPACING[-20000:]); med_sp = round(sp[len(sp) // 2], 3) if sp else None

    tiers = {}
    for t, (dep, cap, conc) in TIERS.items():
        arms = {m: arm_stats((t, m)) for m in MODELS}
        prim = EXITS[(t, PRIMARY)]
        days = collections.defaultdict(float)
        for e in prim: days[e[5]] += e[1]
        dd = run = pk = 0.0
        for d in sorted(days): run += days[d]; pk = max(pk, run); dd = min(dd, run - pk)
        dlist = [dict(day=d, date=utcday(A_FROM + d * 86400 + 1), net=round(v, 2)) for d, v in sorted(days.items())]
        dnz = [x for x in dlist if abs(x["net"]) > 1e-9]; dpos = sum(1 for x in dnz if x["net"] > 0)
        evs = len({e[4] for e in prim})
        ci = boot_ci(t, T0)
        a = arms[PRIMARY]
        open_by = {}
        for m in MODELS:
            fs = OPEN[(t, m)]
            long_c = sum(float(f["yp"]) * float(f["q"]) for f in fs if not f["isy"])
            short_c = sum((1 - float(f["yp"])) * float(f["q"]) for f in fs if f["isy"])
            open_by[m] = dict(lots=len(fs), ct=round(sum(float(f["q"]) for f in fs), 1),
                              committed=round(long_c + short_c, 2))
        open_ct = sum(v["ct"] for v in open_by.values())
        crit = dict(
            p1=dict(exp_c=a["exp_c"], ct=a["ct"], events=evs, ci=ci,
                    ok_text=bool(ci and ci[0] > P1["exp_c"] and a["ct"] >= P1["ct"] and evs >= P1["events"]),
                    ok_code=bool(ci and ci[0] > P1["exp_c"] and a["ct"] >= P1["ct"] and evs >= P1["events"])),
            p3=dict(pos=dpos, days=len(dnz), frac=(dpos / len(dnz)) if dnz else None,
                    ok=bool(dnz and dpos / len(dnz) >= P3_FRAC)),
            p4=dict(maxdd=round(dd, 2), ok=(-dd) <= dep),
            p7=dict(trips=int(p7.get(t, 0)), open_ct=round(open_ct, 1), limit=P7_MULT * cap,
                    ok=True))
        last_t = max((e[0] for e in prim), default=None)
        risk_now = open_by[PRIMARY]["committed"]
        risk = dict(now=risk_now, pct=round(risk_now / dep, 5), lots=open_by[PRIMARY]["lots"],
                    ct=open_by[PRIMARY]["ct"], all_arms=round(sum(v["committed"] for v in open_by.values()), 2))
        tiers[t] = dict(deposit=dep, cap_tot=cap, conc_ev=conc, arms=arms, open=open_by, crit=crit,
                        risk=risk, last_exit_t=last_t, vol_ct=a["ct_filled"],
                        days=dlist, misses=MISS[t],
                        equity={m: equity_series((t, m)) for m in MODELS})

    mkts = []
    for tk, v in BKBUF.items():
        if not v: continue
        ts, bb, ba = v[-1]; old = next((r for r in v if r[0] >= T0 - 300), None)
        lb = LASTBK.get(tk); pr = PRINTS.get(tk, ())
        tot = (lb[3] + lb[4]) if lb else 0
        mkts.append(dict(tk=tk, bb=bb, ba=ba, spread_c=round((ba - bb) * 100, 1), mid=round((bb + ba) / 2, 3),
                         d_mid_5m=round(((bb + ba) - (old[1] + old[2])) / 2 * 100, 2) if old else None,
                         bid_share=round(lb[3] / tot, 3) if tot else None, age_s=round(T0 - ts, 1),
                         prints_1h=len(pr), on_1h=sum(1 for x in pr if x[1])))
    mkts.sort(key=lambda m: (m["age_s"] > 60, -m["prints_1h"]))

    snap = dict(
        v=2, study="LP2", window="A", mode="CROSS-FAST", t=round(T0, 1),
        win_from=A_FROM, win_to=END, primary=PRIMARY, models=list(MODELS),
        engine=dict(hb_age=round(T0 - last.get("ts", 0), 1) if last else None, cyc=last.get("cyc", 0),
                    err=last.get("err", 0), killed=killed, restarts=max(0, len(starts) - 1),
                    starts=starts[-5:], log=logtail),
        ops=dict(cyc_tot=cyc_tot, err_cycles=err_cycles, gaps120=GAPS["n120"], gaps120_s=round(GAPS["s120"], 1),
                 longest_gap_s=round(GAPS["longest"], 1), books_tick=nb, trades_tick=ntr,
                 p5_ok=(len(starts) - 1) <= 6 and GAPS["s120"] <= 300),
        gate=dict(on_1h=(sum(1 for x in DEC if x[1]) / len(DEC)) if DEC else None, n_1h=len(DEC),
                  chase_1h=sum(1 for x in DEC if x[2]), thin_1h=sum(1 for x in DEC if x[3]),
                  on_window=on_w, n_window=DECW["n"], med_spacing_s=med_sp,
                  p6_ok=bool(on_w is not None and P6_LO <= 1 - on_w <= P6_HI and med_sp is not None and med_sp <= P6_SPACING)),
        thr=dict(p1=P1, p3=P3_FRAC, p6=[P6_LO, P6_HI, P6_SPACING], p7_mult=P7_MULT),
        tiers=tiers, markets=mkts[:14], recent=list(RECENT)[-20:][::-1], activity=list(ACT)[-10:][::-1])
    tmp = OUT + ".tmp"
    with open(tmp, "w") as fh: json.dump(snap, fh, separators=(",", ":"))
    os.replace(tmp, OUT)
    try:
        with open(OUT2 + ".tmp", "w") as fh: fh.write(open(OUT).read())
        os.replace(OUT2 + ".tmp", OUT2)
    except Exception: pass
    time.sleep(max(0.0, TICK - (time.time() - T0)))
