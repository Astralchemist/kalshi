#!/usr/bin/env python3
# shadow_filter_lab.py — LP2 WINDOW-C CANDIDATE LAB (2026-12-06, EXPLORATORY).
# Live engine untouched/hash-frozen; counterfactual replay over the data/lp2 tape ONLY.
#
# Question: does the CROSS30 P&L concentrate in a fill cohort the current gate does not
# select for, and does that cohort survive realistic exit friction?
#
# Cohort (the "filtered" set) = fill is ALL of:
#   MAKER-AT-TOUCH  entry price sits on our own side of the book (short sold at ask / long bought
#                   at bid) within 1e-9  -> we were the resting maker, not a taker into the spread
#   WIDE            entry book spread >= SP_MIN cents
#   NOT-1.00        not (LONG and entry >= 0.995)   (no upside left, only the down-tick)
# Optional extra cuts (reported separately, not in the base cohort):
#   SIZE            fill q >= Q_MIN
#   CITY            city in CITY_ALLOW
#   MOM             decision mom sign agrees with side
#
# Exit = frozen CROSS model (first book >= rel within TOL, long sells bb / short covers ba,
# ceil taker fee) PLUS a per-run exit slippage SLIP cents applied against us, to stress the
# fact that a real cross does not always fill at the touch.
#
# Output: per-arm cohort vs rest, per-city, per-price-bucket, and a SLIP sweep on the cohort.
# This is NOT evidence (spent Window-A tape); it is the sizing/feasibility input for Window C.
import json, os, sys, collections, datetime as dt, math, bisect

D   = os.environ.get("DATA", os.path.expanduser("~/kalshi/data/lp2"))
OUT = os.environ.get("OUT",
      f"{os.path.dirname(os.path.dirname(os.path.abspath(__file__)))}/docs/raw-outputs/"
      f"shadow_filter_lab_{dt.datetime.now(dt.timezone.utc):%Y%m%d_%H%M}.txt")
SP_MIN   = float(os.environ.get("SP_MIN", "2"))      # min entry spread, cents
EXIT_SP_MIN = float(os.environ.get("EXIT_SP_MIN", "3"))  # min exit-book spread, cents
Q_MIN    = float(os.environ.get("Q_MIN", "2"))       # min fill size for the SIZE cut
CITY_ALLOW = set(os.environ.get("CITY_ALLOW", "KXHIGHAUS KXHIGHLAX").split())
TOL      = 30.0
MODEL    = os.environ.get("MODEL", "CROSS30")
SLIPS    = [float(x) for x in os.environ.get("SLIPS", "0 1 2 3").split()]
BOOK_AGE = 5.0   # entry book must be this fresh to classify maker/touch honestly

def log(m): print(f"[{dt.datetime.now(dt.timezone.utc):%H:%M:%S}] {m}", flush=True)
def fee(q, px): return math.ceil(0.07 * q * px * (1.0 - px) * 10000) / 10000.0

books = collections.defaultdict(list)
for l in open(f"{D}/books.jsonl"):
    b = json.loads(l); books[b["tk"]].append((b["ts"], b["bb"], b["ba"]))
for v in books.values(): v.sort()
log(f"books: {sum(len(v) for v in books.values()):,} rows / {len(books)} markets")

mom = {}
for l in open(f"{D}/decisions.jsonl"):
    r = json.loads(l); mom[r["id"]] = r.get("mom")

fills = []
for l in open(f"{D}/fills.jsonl"):
    f = json.loads(l)
    if f.get("model") != MODEL: continue
    fills.append(f)
log(f"fills ({MODEL}): {len(fills):,}")

def exit_px(tk, rel, side):
    b = books.get(tk, [])
    i = bisect.bisect_left(b, (rel,))
    for j in range(i, min(i + 50, len(b))):
        if b[j][0] - rel > TOL: break
        if b[j][0] >= rel:
            return b[j][2] if side == "LONG" else b[j][1]
    return None

def classify(f):
    """Return (cohort_bool, dict_of_tags) or None if entry book too stale to judge."""
    side = "SHORT" if f["isy"] else "LONG"
    b = books.get(f["tk"], [])
    i = bisect.bisect_left(b, (f["ts"],))
    if i == 0: return None
    ets, ebb, eba = b[i - 1]
    if f["ts"] - ets > BOOK_AGE: return None
    ep = f["yp"]; q = f["q"]
    sp = round((eba - ebb) * 100)
    maker = (ep >= eba - 1e-9) if side == "SHORT" else (ep <= ebb + 1e-9)
    at_touch = (abs(ep - eba) < 1e-9) if side == "SHORT" else (abs(ep - ebb) < 1e-9)
    not_one = not (side == "LONG" and ep >= 0.995)
    m = mom.get(f["id"])
    mom_ok = (m is not None and ((m > 0 and side == "LONG") or (m < 0 and side == "SHORT")))
    city = f["tk"].split("-")[0]
    base = maker and at_touch and sp >= SP_MIN and not_one
    tags = dict(side=side, sp=sp, city=city, ep=ep, q=q,
                size_ok=q >= Q_MIN, city_ok=city in CITY_ALLOW, mom_ok=mom_ok)
    return base, tags

def run(slip, cohort_fn, label):
    """cohort_fn(tags)->bool. Returns (n, ct, net$, unres)."""
    n = 0; ct = 0.0; net = 0.0; unres = 0
    for f in fills:
        c = classify(f)
        if c is None: continue
        base, t = c
        if not cohort_fn(base, t): continue
        px = exit_px(f["tk"], f["rel"], t["side"])
        if px is None: unres += 1; continue
        ep = f["yp"]; q = f["q"]
        px2 = px - slip / 100 if t["side"] == "LONG" else px + slip / 100
        pnl = ((px2 - ep) if t["side"] == "LONG" else (ep - px2)) * q
        net += pnl - fee(q, px2); ct += q; n += 1
    return n, ct, net, unres

def line(label, r):
    n, ct, net, unres = r
    cct = (net / ct * 100) if ct else float("nan")
    print(f"  {label:<34} n={n:>5}  ct={ct:>8.1f}  net=${net:>8.2f}  c/ct={cct:>7.3f}  unres={unres}")
    return cct, ct, net

print(f"=== SHADOW FILTER LAB | {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} | data={D}")
print(f"model={MODEL}  SP_MIN={SP_MIN}c  Q_MIN={Q_MIN}  CITY_ALLOW={sorted(CITY_ALLOW)}")
print("EXPLORATORY — spent Window-A tape, not evidence.\n")

print("--- cohort vs rest, at 0c slippage ---")
c_ct, c_net = line("COHORT (maker+touch+wide+not1.00)", run(0, lambda b, t: b, "c"))[0:2]
line("REST", run(0, lambda b, t: not b, "r"))

print("\n--- cohort + extra cuts (0c slip) ---")
line("+ size>=Q_MIN", run(0, lambda b, t: b and t["size_ok"], "c"))
line("+ city in allow", run(0, lambda b, t: b and t["city_ok"], "c"))
line("+ mom agrees", run(0, lambda b, t: b and t["mom_ok"], "c"))
line("+ size+city", run(0, lambda b, t: b and t["size_ok"] and t["city_ok"], "c"))
line("+ size+city+mom (ALL)", run(0, lambda b, t: b and t["size_ok"] and t["city_ok"] and t["mom_ok"], "c"))

print("\n--- SLIP SWEEP on cohort ---")
for s in SLIPS: line(f"cohort @ {s:g}c slip", run(s, lambda b, t: b, "c"))
print("\n--- SLIP SWEEP on cohort+size+city ---")
for s in SLIPS: line(f"size+city @ {s:g}c slip", run(s, lambda b, t: b and t["size_ok"] and t["city_ok"], "c"))

# exit-spread cut: the exit book must ALSO be wide enough to cross without giving back the edge
def exit_spread(f):
    b = books.get(f["tk"], []); j = bisect.bisect_left(b, (f["rel"],))
    for k in range(j, min(j + 50, len(b))):
        if b[k][0] - f["rel"] > TOL: break
        if b[k][0] >= f["rel"]: return round((b[k][2] - b[k][1]) * 100)
    return None
print("\n--- SLIP SWEEP on cohort + exit-spread>=EXIT_SP_MIN ---")
for s in SLIPS:
    n = 0; ct = 0.0; net = 0.0
    for f in fills:
        c = classify(f)
        if c is None or not c[0]: continue
        es = exit_spread(f)
        if es is None or es < EXIT_SP_MIN: continue
        px = exit_px(f["tk"], f["rel"], c[1]["side"])
        if px is None: continue
        ep = f["yp"]; q = f["q"]; side = c[1]["side"]
        px2 = px - s / 100 if side == "LONG" else px + s / 100
        pnl = ((px2 - ep) if side == "LONG" else (ep - px2)) * q
        net += pnl - fee(q, px2); ct += q; n += 1
    line(f"cohort+exitsp>={EXIT_SP_MIN:g} @ {s:g}c slip", (n, ct, net, 0))

print("\n--- cohort by city (0c slip) ---")
cities = sorted({t["city"] for _, t in (classify(f) or (None, None) for f in fills) if t})
for city in cities:
    line(city, run(0, lambda b, t, c=city: b and t["city"] == c, "c"))

print("\n--- cohort by price bucket (0c slip) ---")
def bucket(ep): return "<.15" if ep < .15 else ".15-.35" if ep < .35 else ".35-.65" if ep < .65 else ".65-.85" if ep < .85 else ">.85"
for bk in ["<.15", ".15-.35", ".35-.65", ".65-.85", ">.85"]:
    line(bk, run(0, lambda b, t, k=bk: b and bucket(t["ep"]) == k, "c"))

print("\n--- cohort volume / feasibility ---")
n, ct, net, _ = run(0, lambda b, t: b, "c")
span_h = (max(f["ts"] for f in fills) - min(f["ts"] for f in fills)) / 3600.0
print(f"  cohort ct={ct:.0f} over {span_h:.1f}h -> {ct/span_h:.1f} ct/h -> {ct/span_h*24*7:.0f} ct/7d "
      f"(P1 floor 8000)")
print(f"  cohort share of fills: {n/len(fills)*100:.1f}%")
