#!/usr/bin/env python3
# prereg_eval_lp3.py — LP3 frozen evaluator (studies/07-lp3-wedge/PREREGISTERED_lp3.md).
# Single scoring execution at window close. SETTLE basis only (no exit). Day-cluster bootstrap CI.
#
# COST MODEL (fees / slippage / comms) — all three catered for, none assumed away:
#  * FEES: maker entry charged MAKER_FEE_A * p*(1-p) per contract (default 0.0 = KXHIGH maker-free,
#    but configurable so a fee change cannot flatter the result). No exit fee (hold to settle).
#  * SLIPPAGE: settlement is binary (no exit slippage). Entry slippage is reported as entry price
#    minus the touch we should have rested at; a positive number is adverse. It does NOT enter P&L
#    (we rested, we did not cross) but is printed so the reader sees the real fill quality.
#  * COMMS: fills whose entry book was staler than TOL, or whose METAR was stale at decision time,
#    are counted and reported; P5 gates on feed health. P1 counts only fills that passed both.
#
# Usage: python3 -I prereg_eval_lp3.py [DATA_DIR=data/lp3] [EVALL=data/lp3/evALL.jsonl]
import json, sys, os, collections, datetime as dt
import numpy as np

D = sys.argv[1] if len(sys.argv) > 1 else "data/lp3"
EV = sys.argv[2] if len(sys.argv) > 2 else f"{D}/evALL.jsonl"
SEED = 20261221; NB = 3000; TOL = 30.0
MAKER_FEE_A = float(os.environ.get("MAKER_FEE_A", "0.0"))   # $/contract max at p=.5; 0 = maker-free
rng = np.random.default_rng(SEED)

res = {}
for l in open(EV):
    r = json.loads(l); res[r["ticker"]] = r

# decision lookup: entry book age + metar age per trade id (comms quality)
dec = {}
for l in open(f"{D}/decisions.jsonl"):
    d = json.loads(l)
    dec[d["id"]] = d

fills = []
for l in open(f"{D}/fills.jsonl"):
    f = json.loads(l)
    if f.get("model") != "SETTLE": continue
    r = res.get(f["tk"])
    if r is None: continue
    d = dec.get(f["id"], {})
    bk_age = d.get("bk_age_s"); metar_age = d.get("metar_age_s")
    comms_ok = (bk_age is not None and bk_age <= TOL and metar_age is not None and metar_age <= 300)
    win = (r["result"] == "yes")
    # maker side is explicit in the fill row (finding 11 I1). maker_long_yes -> win iff result==yes.
    mly = f.get("maker_long_yes")
    if mly is None:                       # fallback for old rows: isy was the taker side (opposite)
        mly = not f["isy"]
    payoff = (1.0 if win else 0.0) if mly else (0.0 if win else 1.0)
    gross = (payoff - f["yp"]) * 100.0
    fee = MAKER_FEE_A * f["yp"] * (1.0 - f["yp"]) * 100.0     # ¢/ct maker fee
    e = gross - fee
    # entry slippage: our fill price vs the touch we should have rested at (bid for a long YES)
    touch = d.get("bb")
    slip = (f["yp"] - touch) * 100.0 if touch is not None else None
    day = dt.datetime.utcfromtimestamp(f["ts"]).strftime("%Y%m%d")
    fills.append({"tier": f["tier"], "ev": f["ev"], "day": day, "q": f["q"], "e": e,
                  "gross": gross, "fee": fee, "slip": slip, "comms_ok": comms_ok})

MID_BASE = float(os.environ.get("WEDGE_MID_BASELINE", "0.0"))

def boot(rows):
    by = collections.defaultdict(list)
    for r in rows: by[r["day"]].append(r)
    days = list(by)
    if not days: return (float("nan"), float("nan"))
    est = []
    for _ in range(NB):
        pick = rng.choice(days, size=len(days), replace=True)
        s = sum(r["e"] * r["q"] for d in pick for r in by[d])
        n = sum(r["q"] for d in pick for r in by[d])
        if n > 0: est.append(s / n)
    est.sort()
    return (est[int(0.025 * len(est))], est[int(0.975 * len(est))])

print(f"=== LP3 EVAL {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} ===")
print(f"data={D} evall={EV} seed={SEED} NB={NB} maker_fee_a={MAKER_FEE_A} mid_baseline={MID_BASE}\n")

for tier in ("T600", "T1000", "T2500"):
    allrows = [f for f in fills if f["tier"] == tier]
    rows = [r for r in allrows if r["comms_ok"]]          # P1 counts comms-clean fills only
    dropped = len(allrows) - len(rows)
    ct = sum(r["q"] for r in rows)
    exp = (sum(r["e"] * r["q"] for r in rows) / ct) if ct else float("nan")
    gross = (sum(r["gross"] * r["q"] for r in rows) / ct) if ct else float("nan")
    fee = (sum(r["fee"] * r["q"] for r in rows) / ct) if ct else float("nan")
    slips = [r["slip"] for r in rows if r["slip"] is not None]
    slip = sum(slips) / len(slips) if slips else float("nan")
    lo, hi = boot(rows)
    evs = len(set(r["ev"] for r in rows))
    byday = collections.defaultdict(float)
    for r in rows: byday[r["day"]] += r["e"] * r["q"]
    pos = sum(1 for v in byday.values() if v > 0); nd = len(byday)
    eq = 0.0; peak = 0.0; dd = 0.0
    for d in sorted(byday):
        eq += byday[d]; peak = max(peak, eq); dd = max(dd, peak - eq)
    p1 = (lo == lo and lo > 0.35 and ct >= 3000 and evs >= 15)
    p2 = (exp == exp and exp - MID_BASE >= 5.0)
    p3 = (nd > 0 and pos / nd >= 0.70)
    p4 = (dd <= {"T600": 600, "T1000": 1000, "T2500": 2500}[tier])
    print(f"[{tier}] n={len(rows)} (dropped_stale={dropped}) ct={ct:.1f} net={exp:.2f}¢/ct "
          f"CI[{lo:.2f},{hi:.2f}] gross={gross:.2f} fee={fee:.2f} slip={slip:.2f}¢ "
          f"events={evs} posdays={pos}/{nd} maxDD={dd:.0f}¢")
    print(f"   P1={'PASS' if p1 else 'FAIL'} P2={'PASS' if p2 else 'FAIL'} "
          f"P3={'PASS' if p3 else 'FAIL'} P4={'PASS' if p4 else 'FAIL'}  "
          f"-> {'CAPITAL-COMMIT-GRADE' if (p1 and p2 and p3 and p4) else 'NOT PROVEN'}")
print("\nP5/P6 (ops/liveness) assessed separately from state.jsonl per prereg.")
print("Costs: net = gross − maker fee. slip is entry-vs-touch (adverse +), reported not charged.")
