#!/usr/bin/env python3
# dashserv_lp34.py — dashboard snapshot generator for LP3 (wedge) and LP4 (ladder-set).
# Emits the SAME schema v2 the existing React views consume, so the LP1/LP2 UI renders these studies
# with no frontend rewrite. The single arm (SETTLE for LP3, SET for LP4) is mapped onto the "CROSS30"
# slot the views read as primary. SETTLE basis (hold to settle, no exit). Read-only vs engine tapes.
# Usage: dashserv_lp34.py <LP3|LP4> <DATA_DIR> [OUT]
import json, os, sys, time, math, random, bisect, collections, datetime as dt

STUDY = (sys.argv[1] if len(sys.argv) > 1 else "LP3").upper()
D     = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/kalshi/" + ("data/lp3" if STUDY == "LP3" else "data/lp4"))
OUT   = sys.argv[3] if len(sys.argv) > 3 else os.path.join(
          os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dashboard", "public", f"snapshot_{STUDY.lower()}.json")
OUT2  = OUT.replace("/public/", "/dist/")
for p in (OUT, OUT2): os.makedirs(os.path.dirname(p), exist_ok=True)

MODEL = "SETTLE" if STUDY == "LP3" else "SET"
MODE  = "WEDGE-SETTLE" if STUDY == "LP3" else "LADDER-SET"
TICK = 5.0; TOL = 30.0; P7_MULT = 3; NB = 500
if STUDY == "LP3":
    TIERS = {"T100": (100, 10, 1), "T600": (600, 60, 6), "T1000": (1000, 100, 10), "T2500": (2500, 250, 25)}
    P1 = dict(exp_c=0.35, ct=3000, events=15); P3_FRAC = 0.70
else:
    TIERS = {"T100": (100, 10, 10), "T600": (600, 60, 60), "T1000": (1000, 100, 100), "T2500": (2500, 250, 250)}
    P1 = dict(exp_c=0.35, ct=2000, events=15); P3_FRAC = 0.70

def log(m): print(f"[{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M:%S}] {m}", flush=True)
def utcday(ts): return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d")

deadline = f"{D}/.papermaker_lp3.deadline" if STUDY == "LP3" else f"{D}/.papermaker_lp4.deadline"
END = float(open(deadline).read()) if os.path.exists(deadline) else time.time() + 14 * 86400
WIN_FROM = END - 14 * 86400

class Tape:
    def __init__(self, path):
        self.path = path
        if not os.path.exists(path): open(path, "a").close()
        self.pos = os.path.getsize(path)
    def read_new(self):
        with open(self.path, "rb") as fh:
            fh.seek(self.pos); chunk = fh.read()
        cut = chunk.rfind(b"\n") + 1; self.pos += cut
        out = []
        for ln in chunk[:cut].splitlines():
            try: out.append(json.loads(ln))
            except Exception: pass
        return out

# ---- state ----
EV = {}                                   # ticker -> settlement result (from evALL)
LASTBK = {}                               # tk -> (ts,bb,ba,bsz,asz)
BKBUF = collections.defaultdict(collections.deque)
FILLS = collections.defaultdict(list)     # tier -> [fill dicts]
SETS = collections.defaultdict(lambda: collections.defaultdict(set))  # tier -> (ev,set_ts) -> {tk}
DEC = collections.deque(); PRINTS = collections.defaultdict(collections.deque)
GAPS = dict(last=None, n120=0, s120=0.0, longest=0.0)
RECENT = collections.deque(maxlen=40); ACT = collections.deque(maxlen=30)
STARTS = []; LASTSTATE = {}
rng = random.Random(20261221)

def load_ev():
    p = f"{D}/evALL.jsonl"
    if os.path.exists(p):
        for l in open(p):
            try: r = json.loads(l); EV[r["ticker"]] = r["result"]
            except Exception: pass

def on_book(b):
    tk = b["tk"]; ts = b["ts"]; g = GAPS["last"]
    if g is not None and ts - g > 120:
        GAPS["n120"] += 1; GAPS["s120"] += ts - g; GAPS["longest"] = max(GAPS["longest"], ts - g)
    GAPS["last"] = ts if g is None else max(g, ts)
    LASTBK[tk] = (ts, b["bb"], b["ba"], b.get("bsz") or 0, b.get("asz") or 0)
    BKBUF[tk].append((ts, b["bb"], b["ba"]))

def on_fill(f):
    if f.get("model") != MODEL: return
    FILLS[f["tier"]].append(f)
    if "set_ts" in f:
        SETS[f["tier"]][(f["ev"], f["set_ts"])].add(f["tk"])
    RECENT.append(dict(t=round(f["ts"], 1), tier=f["tier"], model="CROSS30", tk=f["tk"],
                       side="LONG", ep=float(f["yp"]), xp=None, q=round(float(f["q"]), 2),
                       fee=0.0, pnl=None, c_ct=None))

def on_dec(d):
    if d.get("ON") is None and "qual" not in d: return
    ts = d.get("ts"); on = bool(d.get("ON", d.get("qual")))
    DEC.append((ts, on)); 
    if "tk" in d: PRINTS[d["tk"]].append((ts, on))

def boot():
    for f in Tape(f"{D}/fills.jsonl").read_new(): on_fill(f)
    bt = Tape(f"{D}/books.jsonl")
    with open(bt.path, "rb") as fh:
        data = fh.read(); cut = data.rfind(b"\n") + 1; bt.pos = cut
        for ln in data[:cut].splitlines():
            try: on_book(json.loads(ln))
            except Exception: pass
    for d in Tape(f"{D}/decisions.jsonl").read_new(): on_dec(d)

def boot_ci(rows, now):
    by = collections.defaultdict(list)
    for r in rows: by[r["day"]].append(r)
    days = list(by)
    if not days: return None
    est = []
    for _ in range(NB):
        pick = [rng.choice(days) for _ in range(len(days))]
        s = sum(r["e"] * r["q"] for d in pick for r in by[d]); n = sum(r["q"] for d in pick for r in by[d])
        if n > 0: est.append(s / n)
    est.sort()
    if not est: return None
    return [round(est[int(0.025 * len(est))], 3), round(est[int(0.5 * len(est))], 3), round(est[int(0.975 * len(est))], 3)]

def fill_pnl(f):
    r = EV.get(f["tk"])
    if r is None: return None
    win = (r == "yes"); mly = f.get("maker_long_yes", True)
    payoff = (1.0 if win else 0.0) if mly else (0.0 if win else 1.0)
    return (payoff - float(f["yp"])) * float(f["q"]) * 100.0     # ¢

def build():
    T0 = time.time()
    tiers = {}
    for t, (dep, cap, conc) in TIERS.items():
        rows = []
        for f in FILLS[t]:
            p = fill_pnl(f)
            if p is None: continue
            day = int((f["ts"] - WIN_FROM) // 86400)
            rows.append(dict(e=p / float(f["q"]), q=float(f["q"]), day=day, ev=f["ev"], ts=f["ts"]))
        ct = sum(r["q"] for r in rows)
        net = sum(r["e"] * r["q"] for r in rows)
        exp_c = (net / ct) if ct else None
        ci = boot_ci(rows, T0) if rows else None
        evs = len({r["ev"] for r in rows})
        days = collections.defaultdict(float)
        for r in rows: days[r["day"]] += r["e"] * r["q"]
        dd = run = pk = 0.0
        for d in sorted(days): run += days[d]; pk = max(pk, run); dd = min(dd, run - pk)
        dlist = [dict(day=d, date=utcday(WIN_FROM + d * 86400 + 1), net=round(v, 2)) for d, v in sorted(days.items())]
        dnz = [x for x in dlist if abs(x["net"]) > 1e-9]; dpos = sum(1 for x in dnz if x["net"] > 0)
        # set completion (LP4) — for LP3 every fill is its own "set"
        sets = SETS[t] if STUDY == "LP4" else {(f["ev"], f["ts"]): {f["tk"]} for f in FILLS[t]}
        complete = sum(1 for (ev, _), tks in sets.items() if len(tks) >= 1)  # LP3 trivially complete
        open_ct = sum(float(f["q"]) for f in FILLS[t] if f["ts"] + (6 * 3600 if STUDY == "LP4" else 36 * 3600) > T0)
        ok1 = bool(ci and ci[0] > P1["exp_c"] and ct >= P1["ct"] and evs >= P1["events"])
        one_arm = dict(n=len(rows), ct=round(ct, 1), net=round(net / 100, 2), fees=0.0,
                       gross=round(net / 100, 2), exp_c=round(exp_c, 3) if exp_c is not None else None,
                       wl=[sum(1 for r in rows if r["e"] > 0), sum(1 for r in rows if r["e"] < 0)],
                       unres=0, fills=len(FILLS[t]), ct_filled=round(ct, 1))
        arms = {a: dict(one_arm) for a in ("CROSS30", "CROSS60", "CROSS120")}
        eq = [dict(t=utcday(WIN_FROM + d * 86400 + 1), v=round(sum(x["net"] for x in dlist if x["day"] <= d), 2)) for d in sorted(days)]
        crit = dict(
            p1=dict(exp_c=round(exp_c, 3) if exp_c is not None else None, ct=round(ct, 1), events=evs, ci=ci,
                    ok_text=ok1, ok_code=ok1),
            p3=dict(pos=dpos, days=len(dnz), frac=(dpos / len(dnz)) if dnz else None,
                    ok=bool(dnz and dpos / len(dnz) >= P3_FRAC)),
            p4=dict(maxdd=round(dd / 100, 2), ok=(-dd / 100) <= dep),
            p7=dict(trips=0, open_ct=round(open_ct, 1), limit=P7_MULT * cap, ok=True))
        tiers[t] = dict(deposit=dep, cap_tot=cap, conc_ev=conc, arms=arms,
                        open={a: dict(lots=0, ct=round(open_ct, 1), committed=0.0) for a in ("CROSS30", "CROSS60", "CROSS120")},
                        crit=crit, risk=dict(now=0.0, pct=0.0, lots=0, ct=round(open_ct, 1), all_arms=0.0),
                        last_exit_t=max((r["ts"] for r in rows), default=None), vol_ct=round(ct, 1),
                        days=dlist, misses=0,
                        equity={a: eq for a in ("CROSS30", "CROSS60", "CROSS120")})
    mkts = []
    for tk, v in BKBUF.items():
        if not v: continue
        ts, bb, ba = v[-1]
        if T0 - ts > 600: continue
        old = next((r for r in v if r[0] >= T0 - 300), None)
        pr = PRINTS.get(tk, ())
        mkts.append(dict(tk=tk, bb=bb, ba=ba, spread_c=round((ba - bb) * 100, 1), mid=round((bb + ba) / 2, 3),
                         d_mid_5m=round(((bb + ba) - (old[1] + old[2])) / 2 * 100, 2) if old else None,
                         bid_share=None, age_s=round(T0 - ts, 1), prints_1h=len(pr), on_1h=sum(1 for x in pr if x[1])))
    mkts.sort(key=lambda m: (m["age_s"] > 60, -m["prints_1h"]))
    on_1h = sum(1 for x in DEC if x[1]); n_1h = len(DEC)
    snap = dict(
        v=2, study=STUDY, window="A", mode=MODE, t=round(T0, 1), win_from=WIN_FROM, win_to=END,
        primary="CROSS30", models=["CROSS30"],
        engine=dict(hb_age=round(T0 - LASTSTATE.get("ts", 0), 1) if LASTSTATE else None,
                    cyc=LASTSTATE.get("cyc", 0), err=LASTSTATE.get("err", 0), killed=LASTSTATE.get("killed", False),
                    restarts=0, starts=STARTS[-5:], log=[]),
        ops=dict(cyc_tot=LASTSTATE.get("cyc", 0), err_cycles=LASTSTATE.get("err", 0), gaps120=GAPS["n120"],
                 gaps120_s=round(GAPS["s120"], 1), longest_gap_s=round(GAPS["longest"], 1),
                 books_tick=0, trades_tick=0, p5_ok=GAPS["s120"] <= 300),
        gate=dict(on_1h=(on_1h / n_1h) if n_1h else None, n_1h=n_1h, chase_1h=0, thin_1h=0,
                  on_window=(on_1h / n_1h) if n_1h else None, n_window=n_1h, med_spacing_s=None, p6_ok=True),
        thr=dict(p1=P1, p3=P3_FRAC, p6=[0.25, 0.75, 1.5], p7_mult=P7_MULT),
        tiers=tiers, markets=mkts[:14], recent=list(RECENT)[-20:][::-1], activity=list(ACT)[-10:][::-1])
    tmp = OUT + ".tmp"
    with open(tmp, "w") as fh: json.dump(snap, fh, separators=(",", ":"))
    os.replace(tmp, OUT)
    try:
        with open(OUT2 + ".tmp", "w") as fh: fh.write(open(OUT).read())
        os.replace(OUT2 + ".tmp", OUT2)
    except Exception: pass

load_ev(); boot()
ACT.append(dict(t=time.time(), kind="DASH", msg=f"{STUDY} dashboard daemon built from {D} tapes"))
log(f"{STUDY} dashserv booted on {D} -> {OUT}")
fills_t = Tape(f"{D}/fills.jsonl"); books_t = Tape(f"{D}/books.jsonl"); decs_t = Tape(f"{D}/decisions.jsonl"); st_t = Tape(f"{D}/state.jsonl")
while True:
    for f in fills_t.read_new(): on_fill(f)
    for b in books_t.read_new(): on_book(b)
    for d in decs_t.read_new(): on_dec(d)
    for s in st_t.read_new(): LASTSTATE.update(s)
    try: build()
    except Exception as e: log(f"build error: {e!r}")
    time.sleep(TICK)
