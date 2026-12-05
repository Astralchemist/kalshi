# prereg_eval_v2.py — LP2 two-window evaluation (STUDY A4, as amended by A5 2026-12-05).
# Window A = CROSS-net verdict; Window B = SETTLE context. Runs ONCE at Window A close.
# Verdict rule = PREREGISTERED_two_window_A4.md (incl. Amendment A5). Hash manifest: preregLP_A5.sha256.
# Usage: python3 -I studies/05-live-paper/prereg_eval_v2.py [DATA_DIR] [WINDOW_A_FROM_TS WINDOW_A_TO_TS]
#   bounds default to the engine's own window: deadline file END, FROM = END - 7d   (A5-fix 1)
# A5 changes vs A4 code (decision rules now match the prereg TEXT; exit pricing unchanged):
#   1 default window bounds from .papermaker_v2.deadline (A4 crashed: A_TO=1e18 -> OSError)
#   2 P1 bootstrap is ¢/ct (ratio estimator over tier|event|day clusters) and gates on CI LOWER > +0.35¢;
#     events = DISTINCT events (A4 code: point estimate + NaN check, $/fill, counted clusters)
#   3 P5 computed per text: healthy-cycle share >= 97% (restart-segmented cumulative err), >120s book gaps
#     <= 5 min/week (prorated to window length), restarts <= 6 each recovered <= 10 min
#   4 P6 median spacing computed (A4 never checked it); operationalised as median per-ticker book-poll spacing
#   5 P7 real check: never tripped, OR tripped and recovered (open < 3xCAP and admissions resumed)
#   6 not-yet-due exits (rel > A_TO or > last book) are UNRESOLVED, never priced off an earlier book
import json, os, sys, collections, datetime as dt, bisect, re
import numpy as np

D = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/kalshi/data/lp2")
if len(sys.argv) > 3:
    A_FROM, A_TO = float(sys.argv[2]), float(sys.argv[3])
else:
    A_TO = float(open(f"{D}/.papermaker_v2.deadline").read()); A_FROM = A_TO - 7 * 86400
TIERS = ["T100", "T600", "T1000", "T2500"]
DEP = {"T100": 100.0, "T600": 600.0, "T1000": 1000.0, "T2500": 2500.0}
CAP = {"T100": 4, "T600": 25, "T1000": 120, "T2500": 300}
P7_MULT = 3; TOL = 30.0
P1_LO, P1_CT, P1_EV = 0.35, 8000, 20
P3_FRAC = 0.80; P5_HEALTHY = 0.97; P5_GAP_S_PER_WK = 300.0; P5_RESTARTS = 6; P5_RECOVER_S = 600.0
P6_LO, P6_HI, P6_SPACING = 0.25, 0.75, 1.5
NB = int(os.environ.get("NB", "3000")); rng = np.random.default_rng(20261205)
utc = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc)
print(f"=== LP2 EVAL (A4+A5) | {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} | data={D}")
print(f"Window A: {utc(A_FROM)} .. {utc(A_TO)}\n")

# settled results (Window B / SETTLE context)
RES = {}
evp = f"{D}/evALL.jsonl"
if os.path.exists(evp):
    for l in open(evp):
        try:
            r = json.loads(l)
            if str(r.get("result", "")) not in ("", "None"): RES[r["ticker"]] = str(r["result"]).lower() == "yes"
        except Exception: pass
print(f"settled results loaded: {len(RES):,}")

# books index (exit pricing) + global feed timestamps (P5 gaps) + per-ticker spacing (P6)
books = collections.defaultdict(list); bts = {}; all_ts = []
for l in open(f"{D}/books.jsonl"):
    try: b = json.loads(l)
    except Exception: continue
    books[b["tk"]].append((b["ts"], b["bb"], b["ba"]))
    if A_FROM <= b["ts"] < A_TO: all_ts.append(b["ts"])
for k in books: books[k].sort(); bts[k] = [r[0] for r in books[k]]
all_ts.sort()

def book_at(tk, t, tol=TOL):
    """first book with ts >= t (A4 rule). A5: no later book on tape -> UNRESOLVED (no backward fallback)."""
    v = books.get(tk)
    if not v: return None
    ix = bts[tk]; i = bisect.bisect_left(ix, t)
    if i >= len(ix) or ix[i] - t > tol: return None
    return v[i][1], v[i][2]

def taker_fee(q, px): return np.ceil(0.07 * q * px * (1.0 - px) * 10000) / 10000.0

fills = []
for l in open(f"{D}/fills.jsonl"):
    try: f = json.loads(l)
    except Exception: continue
    if f.get("model") == "MISS": continue
    if not (A_FROM <= f["ts"] < A_TO): continue
    fills.append(f)
print(f"in-window fills: {len(fills):,}")

# CROSS-net per fill (unchanged from A4): isy True = maker SHORT YES @ep, cover at ba;
# isy False = maker LONG YES @ep, sell at bb. pnl = crossed diff * q - taker fee.
cross = {(t, m): [] for t in TIERS for m in ("CROSS30", "CROSS60", "CROSS120")}
unresolved = collections.Counter(); unres_ev = collections.Counter()
for f in fills:
    m = f["model"]
    if not m.startswith("CROSS"): continue
    b = book_at(f["tk"], f["rel"]) if f["rel"] <= A_TO + TOL else None
    if b is None:
        unresolved[(f["tier"], m)] += 1; unres_ev[f["ev"]] += 1; continue
    bb, ba = b; isy = bool(f["isy"]); ep = f["yp"]; q = f["q"]
    px = ba if isy else bb
    pnl = ((ep - px) * q if isy else (px - ep) * q) - taker_fee(q, px)
    cross[(f["tier"], m)].append(dict(pnl=float(pnl), q=q, ev=f["ev"], day=int((f["ts"] - A_FROM) // 86400)))

# P1: cluster bootstrap of ¢/ct (ratio estimator), clusters = tier|event|window-day
p1 = {}
for t in TIERS:
    arr = cross[(t, "CROSS30")]
    tot = sum(r["pnl"] for r in arr); qtot = sum(r["q"] for r in arr)
    exp = 100 * tot / qtot if qtot > 0 else float("nan")
    n_ev = len({r["ev"] for r in arr})
    cl = collections.defaultdict(lambda: [0.0, 0.0])
    for r in arr: c = cl[(r["ev"], r["day"])]; c[0] += r["pnl"]; c[1] += r["q"]
    lo = hi = float("nan")
    if len(cl) >= 5:
        P = np.array([v[0] for v in cl.values()]); Q = np.array([v[1] for v in cl.values()])
        idx = rng.integers(0, len(cl), (NB, len(cl)))
        qb = Q[idx].sum(1); mb = 100 * P[idx].sum(1) / np.where(qb > 0, qb, np.nan)
        lo, hi = np.nanpercentile(mb, [2.5, 97.5])
    ok = bool(lo == lo and lo > P1_LO and qtot >= P1_CT and n_ev >= P1_EV)
    p1[t] = dict(n=len(arr), ct=qtot, net=tot, exp=exp, ev=n_ev, cl=len(cl), lo=float(lo), hi=float(hi), ok=ok)

# P3 day robustness / P4 drawdown (30s arm)
p3 = {}; p4 = {}
for t in TIERS:
    ds = collections.defaultdict(float)
    for r in cross[(t, "CROSS30")]: ds[r["day"]] += r["pnl"]
    days = [d for d in ds if abs(ds[d]) > 1e-9]; pos = [d for d in days if ds[d] > 0]
    frac = len(pos) / len(days) if days else float("nan")
    p3[t] = dict(n_days=len(days), n_pos=len(pos), frac=frac, ok=bool(days) and frac >= P3_FRAC)
    run = peak = dd = 0.0
    for d in sorted(ds): run += ds[d]; peak = max(peak, run); dd = min(dd, run - peak)
    p4[t] = dict(maxdd=dd, ok=(-dd) <= DEP[t])

# P5 ops
stl = []
if os.path.exists(f"{D}/state.jsonl"):
    for s in open(f"{D}/state.jsonl"):
        try:
            j = json.loads(s)
            if A_FROM <= j["ts"] < A_TO + 600: stl.append(j)
        except Exception: pass
segs = []                                    # restart-segmented (cyc, err) maxima
for s in stl:
    if not segs or s["cyc"] < segs[-1][0]: segs.append([s["cyc"], s.get("err", 0)])
    else: segs[-1] = [s["cyc"], s.get("err", 0)]
cyc_tot = sum(c for c, _ in segs); err_tot = sum(e for _, e in segs)
healthy = 1 - err_tot / cyc_tot if cyc_tot else float("nan")
gaps = [(a, b) for a, b in zip(all_ts, all_ts[1:]) if b - a > 120]
gap_s = sum(b - a for a, b in gaps)
span_wk = max(1e-9, (min(A_TO, all_ts[-1] if all_ts else A_FROM) - A_FROM) / (7 * 86400))
gap_budget = P5_GAP_S_PER_WK * max(span_wk, 1.0) if span_wk >= 1 else P5_GAP_S_PER_WK
starts = []
if os.path.exists(f"{D}/paperA.log"):
    for l in open(f"{D}/paperA.log"):
        m = re.match(r"\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] papermaker_v2 LP2 WINDOW=A start", l)
        if m:
            ts = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()
            if A_FROM - 60 <= ts < A_TO: starts.append(ts)
restarts = starts[1:]; recov = []
for r in restarts:
    i = bisect.bisect_left(all_ts, r)
    before = all_ts[i - 1] if i > 0 else r; after = all_ts[i] if i < len(all_ts) else float("inf")
    recov.append(after - before)
p5_ok = bool(cyc_tot and healthy >= P5_HEALTHY and gap_s <= gap_budget
             and len(restarts) <= P5_RESTARTS and all(x <= P5_RECOVER_S for x in recov))

# P6 gate liveness
dN = dOn = 0
for l in open(f"{D}/decisions.jsonl"):
    try: j = json.loads(l)
    except Exception: continue
    if A_FROM <= j["ts"] < A_TO and j.get("ON") is not None:
        dN += 1; dOn += 1 if j["ON"] else 0
onrate = dOn / max(dN, 1); offrate = 1 - onrate
sp = []
for tk, ix in bts.items():
    w = [x for x in ix if A_FROM <= x < A_TO]
    sp.extend(b - a for a, b in zip(w, w[1:]) if b - a <= 120)   # >120s gaps belong to P5
med_sp = float(np.median(sp)) if sp else float("nan")
p6_ok = bool(dN and P6_LO <= offrate <= P6_HI and med_sp == med_sp and med_sp <= P6_SPACING)

# P7 max-open hard stop: never tripped, or tripped AND recovered
p7 = {}
for t in TIERS:
    trips = [s.get("p7", {}).get(t, 0) for s in stl]
    if not trips or max(trips) == 0:
        p7[t] = dict(trips=0, ok=True, note="never tripped"); continue
    last_inc = max(i for i in range(len(trips)) if trips[i] > (trips[i - 1] if i else 0))
    tail = stl[last_inc + 1:]
    nf = lambda s: sum(v for k, v in s.get("nfills", {}).items() if k.startswith(t + "/"))
    lim = CAP[t] * P7_MULT
    rec = any(sum(v for k, v in s.get("open", {}).items() if k.startswith(t + "/")) < lim for s in tail) \
          and bool(tail) and nf(tail[-1]) > nf(stl[last_inc])
    p7[t] = dict(trips=max(trips), ok=rec, note="tripped+recovered" if rec else "tripped, NOT recovered")

print("\n==================== LP2 WINDOW A FROZEN SCORECARD (CROSS-net, A5) ====================")
for t in TIERS:
    r = p1[t]
    print(f"{t}: n={r['n']} ct={r['ct']:.0f} events={r['ev']} clusters={r['cl']} exp={r['exp']:+.3f}c/ct net=${r['net']:+.2f} "
          f"CI95=[{r['lo']:+.3f},{r['hi']:+.3f}]c -> P1 {'PASS' if r['ok'] else 'FAIL'} "
          f"(need lo>{P1_LO} & ct>={P1_CT} & ev>={P1_EV})")
    for arm in ("CROSS60", "CROSS120"):
        a2 = cross[(t, arm)]; tt = sum(x["pnl"] for x in a2); qq = sum(x["q"] for x in a2)
        print(f"   {arm}: exp={(100*tt/qq if qq else float('nan')):+.3f}c/ct net=${tt:+.2f} (reported, not gating)")

print("\n--- P3 day robustness (CROSS30) ---")
for t in TIERS:
    r = p3[t]; fr = f"{r['frac']*100:.0f}%" if r["n_days"] else "n/a"
    print(f"  {t}: {r['n_pos']}/{r['n_days']} days pos ({fr}) -> {'PASS' if r['ok'] else 'FAIL'}")
print("\n--- P4 drawdown ---")
for t in TIERS: print(f"  {t}: maxDD ${p4[t]['maxdd']:+.2f} vs deposit ${DEP[t]:.0f} -> {'PASS' if p4[t]['ok'] else 'FAIL'}")
print("\n--- P5 ops ---")
print(f"  cycles={cyc_tot} err={err_tot} healthy={healthy*100 if cyc_tot else float('nan'):.2f}% (>= {P5_HEALTHY*100:.0f}%)")
print(f"  >120s book gaps: {len(gaps)} totalling {gap_s:.0f}s (budget {gap_budget:.0f}s)")
print(f"  restarts={len(restarts)} (<= {P5_RESTARTS}) recovery_s={[round(x) for x in recov]} (each <= {P5_RECOVER_S:.0f})")
print(f"  -> {'PASS' if p5_ok else 'FAIL'}")
print("\n--- P6 gate liveness ---")
print(f"  decisions={dN} OFF-rate={offrate:.3f} (in [{P6_LO},{P6_HI}]) median book-poll spacing={med_sp:.2f}s (<= {P6_SPACING}) "
      f"-> {'PASS' if p6_ok else 'FAIL'}")
print("\n--- P7 max-open hard stop ---")
for t in TIERS: print(f"  {t}: trips={p7[t]['trips']} limit={CAP[t]*P7_MULT}ct {p7[t]['note']} -> {'PASS' if p7[t]['ok'] else 'FAIL'}")
print(f"\n  unresolved CROSS exits (no book >= exit within 30s, or not yet due): "
      f"{sum(unresolved.values())} fills across {len(unres_ev)} events {dict((f'{a}/{b}', n) for (a, b), n in unresolved.items())}")

print("\nVERDICTS (tier = P1 & P3 & P4 & P5 & P6 & P7):")
for t in TIERS:
    ok = p1[t]["ok"] and p3[t]["ok"] and p4[t]["ok"] and p5_ok and p6_ok and p7[t]["ok"]
    print(f"  {t}: CAPITAL-COMMIT-GRADE at ${DEP[t]:.0f}? {'YES' if ok else 'NO'} "
          f"(P1={p1[t]['ok']} P3={p3[t]['ok']} P4={p4[t]['ok']} P5={p5_ok} P6={p6_ok} P7={p7[t]['ok']})")
print("\nNOTE: Window B (SETTLE) is context only; run again with Window B bounds to compare.")
