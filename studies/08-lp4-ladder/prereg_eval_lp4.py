#!/usr/bin/env python3
# prereg_eval_lp4.py — LP4 frozen evaluator (studies/08-lp4-ladder/PREREGISTERED_lp4.md).
# SETTLE basis. Set completion (P2) is the make-or-break: a set is complete only if it filled every
# leg of its event. Costs: maker fee (configurable, default 0), comms gating. Day-cluster bootstrap CI.
# Usage: python3 -I prereg_eval_lp4.py [DATA_DIR=data/lp4] [EVALL=data/lp4/evALL.jsonl]
import json, sys, os, collections, datetime as dt
import numpy as np

D = sys.argv[1] if len(sys.argv) > 1 else "data/lp4"
EV = sys.argv[2] if len(sys.argv) > 2 else f"{D}/evALL.jsonl"
SEED = 20261221; NB = 3000; TOL = 30.0
MAKER_FEE_A = float(os.environ.get("MAKER_FEE_A", "0.0"))
rng = np.random.default_rng(SEED)

res = {}
for l in open(EV):
    r = json.loads(l); res[r["ticker"]] = r

# leg count per event (to judge completion)
legs = collections.defaultdict(set)
for l in open(f"{D}/decisions.jsonl"):
    d = json.loads(l)
    if "ev" in d and "n_legs" in d: legs[d["ev"]]  # seen
# full leg set per event from decisions (n_legs max seen)
nev = {}
for l in open(f"{D}/decisions.jsonl"):
    d = json.loads(l)
    if "ev" in d and "n_legs" in d: nev[d["ev"]] = max(nev.get(d["ev"], 0), d["n_legs"])

dec = {}
for l in open(f"{D}/decisions.jsonl"):
    d = json.loads(l)
    if "id" in d: dec[d["id"]] = d

fills = []
for l in open(f"{D}/fills.jsonl"):
    f = json.loads(l)
    if f.get("model") != "SET": continue
    r = res.get(f["tk"])
    if r is None: continue
    d = dec.get(f["id"], {})
    bk = d.get("bk_age_s"); ma = d.get("metar_age_s")
    comms_ok = (bk is None or bk <= TOL) and (ma is None or ma <= 300)
    win = (r["result"] == "yes")
    payoff = (1.0 if win else 0.0) if f.get("maker_long_yes", True) else (0.0 if win else 1.0)
    gross = (payoff - f["yp"]) * 100.0
    fee = MAKER_FEE_A * f["yp"] * (1.0 - f["yp"]) * 100.0
    day = dt.datetime.utcfromtimestamp(f["ts"]).strftime("%Y%m%d")
    fills.append({"tier": f["tier"], "ev": f["ev"], "set": f.get("set_ts"), "tk": f["tk"],
                  "day": day, "q": f["q"], "e": gross - fee, "comms_ok": comms_ok})

MID_BASE = float(os.environ.get("WEDGE_MID_BASELINE", "0.0"))

def boot(rows):
    by = collections.defaultdict(list)
    for r in rows: by[r["day"]].append(r)
    days = list(by)
    if not days: return (float("nan"), float("nan"))
    est = []
    for _ in range(NB):
        pick = rng.choice(days, size=len(days), replace=True)
        s = sum(r["e"] * r["q"] for d in pick for r in by[d]); n = sum(r["q"] for d in pick for r in by[d])
        if n > 0: est.append(s / n)
    est.sort()
    return (est[int(0.025 * len(est))], est[int(0.975 * len(est))])

print(f"=== LP4 EVAL {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} ===")
print(f"data={D} evall={EV} seed={SEED} NB={NB} maker_fee_a={MAKER_FEE_A}\n")

for tier in ("T600", "T1000", "T2500"):
    rows = [f for f in fills if f["tier"] == tier and f["comms_ok"]]
    ct = sum(r["q"] for r in rows)
    exp = (sum(r["e"] * r["q"] for r in rows) / ct) if ct else float("nan")
    lo, hi = boot(rows)
    evs = len(set(r["ev"] for r in rows))
    # completion: per (ev, set) group, did it fill every leg?
    sets = collections.defaultdict(set)
    for r in rows: sets[(r["ev"], r["set"])].add(r["tk"])
    complete = sum(1 for (ev, _), tks in sets.items() if len(tks) >= nev.get(ev, 999))
    comp_rate = complete / len(sets) if sets else 0.0
    byday = collections.defaultdict(float)
    for r in rows: byday[r["day"]] += r["e"] * r["q"]
    pos = sum(1 for v in byday.values() if v > 0); nd = len(byday)
    eq = 0.0; peak = 0.0; dd = 0.0
    for d in sorted(byday):
        eq += byday[d]; peak = max(peak, eq); dd = max(dd, peak - eq)
    p1 = (lo == lo and lo > 0.35 and ct >= 2000 and evs >= 15)
    p2 = (comp_rate >= 0.60)
    p3 = (nd > 0 and pos / nd >= 0.70)
    p4 = (dd <= {"T600": 600, "T1000": 1000, "T2500": 2500}[tier])
    print(f"[{tier}] n={len(rows)} ct={ct:.1f} net={exp:.2f}¢/ct CI[{lo:.2f},{hi:.2f}] events={evs} "
          f"sets={len(sets)} complete={complete} ({100*comp_rate:.0f}%) posdays={pos}/{nd} maxDD={dd:.0f}¢")
    print(f"   P1={'PASS' if p1 else 'FAIL'} P2={'PASS' if p2 else 'FAIL'} P3={'PASS' if p3 else 'FAIL'} "
          f"P4={'PASS' if p4 else 'FAIL'} -> {'CAPITAL-COMMIT-GRADE' if (p1 and p2 and p3 and p4) else 'NOT PROVEN'}")
print("\nP5/P6 assessed separately from state.jsonl per prereg.")
