#!/usr/bin/env python3
# rescore_orientation.py — recompute settle-basis P&L from the LP1/LP2 tapes with the CORRECTED
# maker orientation (finding 11 I1). Read-only; touches no frozen hash. This is the corrected
# counterpart to the frozen evals, which used isy (taker side) as if it were the maker side.
# Usage: python3 rescore_orientation.py <DATA_DIR> <EVALL>
import json, sys, collections

D = sys.argv[1] if len(sys.argv) > 1 else "data/lp1"
EV = sys.argv[2] if len(sys.argv) > 2 else f"{D}/evALL.jsonl"
MODEL = sys.argv[3] if len(sys.argv) > 3 else "PROPT"

res = {}
for l in open(EV):
    r = json.loads(l); res[r["ticker"]] = r

def payoff_old(taker_side, result):     # what the frozen evals do: isy True -> "long YES"
    win = (result == "yes")
    return (1.0 if win else 0.0) if taker_side == "yes" else (0.0 if win else 1.0)

def payoff_corr(taker_side, result):    # maker is opposite the taker
    win = (result == "yes")
    return (1.0 if win else 0.0) if taker_side == "no" else (0.0 if win else 1.0)

for label, fn in (("OLD (frozen evals)", payoff_old), ("CORRECTED", payoff_corr)):
    pnl = 0.0; ct = 0.0; n = 0
    for l in open(f"{D}/fills.jsonl"):
        f = json.loads(l)
        if f.get("model") != MODEL: continue
        r = res.get(f["tk"])
        if r is None: continue
        ts = "yes" if f["isy"] else "no"
        pnl += (fn(ts, r["result"]) - f["yp"]) * 100 * f["q"]; ct += f["q"]; n += 1
    print(f"{label:22} n={n} ct={ct:.0f} ¢/ct={pnl/ct if ct else float('nan'):.2f}")
