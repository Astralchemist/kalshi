#!/usr/bin/env python3
# prereg_eval_w.py — WEDGE-1 frozen evaluator (studies/06-wedge-1/PREREGISTERED_wedge.md).
# Single scoring execution at window close. SETTLE basis only (no exit). Day-cluster bootstrap CI.
# Usage: python3 -I prereg_eval_w.py [DATA_DIR=datap3] [EVALL=datap3/evALL.jsonl]
import json, sys, os, math, collections, datetime as dt
import numpy as np

D = sys.argv[1] if len(sys.argv) > 1 else "datap3"
EV = sys.argv[2] if len(sys.argv) > 2 else f"{D}/evALL.jsonl"
SEED = 20261221; NB = 3000
rng = np.random.default_rng(SEED)

res = {}
for l in open(EV):
    r = json.loads(l); res[r["ticker"]] = r

# load fills (SETTLE model), resolve payoff by settlement
fills = []
for l in open(f"{D}/fills.jsonl"):
    f = json.loads(l)
    if f.get("model") != "SETTLE": continue
    r = res.get(f["tk"])
    if r is None: continue
    win = (r["result"] == "yes")
    # isy=True -> taker SOLD YES -> we (maker) are LONG YES -> we win iff result==yes
    # isy=False -> taker BOUGHT YES -> we are SHORT YES -> we win iff result==no
    payoff = (1.0 if win else 0.0) if f["isy"] else (0.0 if win else 1.0)
    e = (payoff - f["yp"]) * 100.0          # ¢/ct for this fill
    day = dt.datetime.utcfromtimestamp(f["ts"]).strftime("%Y%m%d")
    fills.append({"tier": f["tier"], "ev": f["ev"], "day": day, "q": f["q"], "e": e,
                  "is_boundary": f.get("strike") is not None})

# non-boundary comparison: all fills (this engine only trades boundary, so P2 needs the mid tape)
# P2 compares against the SAME tape's non-wedge fills if present; here every fill is a wedge fill,
# so P2 uses the LP1 mid baseline passed via env WEDGE_MID_BASELINE (¢/ct). Default 0.
MID_BASE = float(os.environ.get("WEDGE_MID_BASELINE", "0.0"))

def boot(rows):
    """day-cluster bootstrap of overall ¢/ct (resample days)."""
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

print(f"=== WEDGE-1 EVAL {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} ===")
print(f"data={D} evall={EV} seed={SEED} NB={NB} mid_baseline={MID_BASE}\n")

for tier in ("T600", "T1000", "T2500"):
    rows = [f for f in fills if f["tier"] == tier]
    ct = sum(r["q"] for r in rows)
    exp = (sum(r["e"] * r["q"] for r in rows) / ct) if ct else float("nan")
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
    print(f"[{tier}] n={len(rows)} ct={ct:.1f} exp={exp:.2f}¢/ct CI[{lo:.2f},{hi:.2f}] "
          f"events={evs} posdays={pos}/{nd} maxDD={dd:.0f}¢")
    print(f"   P1={'PASS' if p1 else 'FAIL'} P2={'PASS' if p2 else 'FAIL'} "
          f"P3={'PASS' if p3 else 'FAIL'} P4={'PASS' if p4 else 'FAIL'}  "
          f"-> {'CAPITAL-COMMIT-GRADE' if (p1 and p2 and p3 and p4) else 'NOT PROVEN'}")
print("\nP5/P6 (ops/liveness) assessed separately from state.jsonl per prereg.")
