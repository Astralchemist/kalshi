#!/usr/bin/env python3
# shadow_exit_lab.py — LP1 SHADOW EXIT LABORATORY (run 40; added 2026-11-28 PRE-WINDOW: α-grid
# committed before DEC01 opens. Live engine untouched/hash-frozen; counterfactual replay ONLY.)
#
# Measures whether a readjust-and-cross stoploss would have avoided issue #1
# (few large held-to-settle losses) NET of real crossing costs:
#   pocket=(tier,model,market); base=Σmax(ep,1−p)·q; trigger when signed mark ≤ −α·base;
#   liquidation AT triggering snapshot prices (short covers at ask / long sells at bid)
#   + Kalshi taker fee ceil(0.07·p(1−p))·q; one-shot; post-trigger lots settle normally in
#   BOTH lanes so HOLD-vs-STOP deltas isolate exactly the triggered-cohort swap.
import json, os, sys, time, collections, datetime as dt, math

D   = os.environ.get("DATA", os.path.expanduser("~/kalshi/data/lp1"))
OUT = os.environ.get("OUT",
      f"{os.path.dirname(os.path.dirname(os.path.abspath(__file__)))}/docs/raw-outputs/"
      f"shadow_exit_lab_{dt.datetime.now(dt.timezone.utc):%Y%m%d_%H%M}.txt")
ALPHAS = [float(x) for x in os.environ.get("ALPHAS", "0.05 0.10 0.175 0.25 0.40").split()]
MIN_H  = float(os.environ.get("MIN_H", "3"))

def log(m): print(f"[{dt.datetime.now(dt.timezone.utc):%H:%M:%S}] {m}", flush=True)

EV = {}
for l in open(f"{D}/evALL.jsonl"):
    r = json.loads(l)
    if str(r.get("result", "")) not in ("", "None"):
        EV[r["ticker"]] = str(r["result"]).lower() == "yes"

byk = collections.defaultdict(list)
for l in open(f"{D}/fills.jsonl"):
    f = json.loads(l)
    if f.get("model") == "MISS": continue
    byk[f["tk"]].append((f["ts"], f["tier"], f["model"], bool(f["isy"]), float(f["yp"]), float(f["q"])))
for k in byk: byk[k].sort()
log(f"fills: {sum(len(v) for v in byk.values()):,} rows / {len(byk)} markets")

books = collections.defaultdict(list)
for l in open(f"{D}/books.jsonl"):
    b = json.loads(l)
    v = books[b["tk"]]
    if not v or b["ts"] > v[-1][0]:
        v.append((b["ts"], b["bb"], b["ba"]))
log(f"books: {sum(len(v) for v in books.values()):,} snapshots")
last_ts = max(v[-1][0] for v in books.values()) if books else 0

def fee(p, q): return math.ceil(0.07 * q * p * (1.0 - p) * 10000) / 10000.0
def settle(isy, ep, q, win):
    return ((ep - (1.0 if win else 0.0)) * q) if isy else (((1.0 if win else 0.0) - ep) * q)

A = [a for a in ALPHAS]
AGG = {a: collections.defaultdict(float) for a in A}
MOVERS = {a: [] for a in A}
gt = collections.defaultdict(float)
pending_mkts = 0

for tk, lots in byk.items():
    win = EV.get(tk)
    bk = books.get(tk)
    if win is None or not bk:
        pending_mkts += 1
        continue
    li = bi = 0
    ST = {(t, m, a): {"open": [], "trig": None}
          for t in ("T600", "T1000", "T2500") for m in ("SWEEP", "PROPT") for a in A}
    while True:
        nt_lot = lots[li][0] if li < len(lots) else None
        nt_bk  = bk[bi][0] if bi < len(bk) else None
        if nt_lot is None and nt_bk is None:
            break
        if nt_bk is not None and (nt_lot is None or nt_bk < nt_lot):
            ts, bb, ba = bk[bi]; bi += 1
            mid = (bb + ba) / 2
            for key, st in ST.items():
                if st["trig"] is not None or not st["open"]:
                    continue
                pm = pb = 0.0
                for (_, isy, ep, q) in st["open"]:
                    pm += ((ep - mid) * q) if isy else ((mid - ep) * q)
                    pb += max(ep, 1.0 - ep) * q
                if pb > 0 and pm <= -key[2] * pb:
                    st["trig"] = ts
                    while st["open"]:
                        (fts, isy, ep, q) = st["open"].pop(0)
                        px = ba if isy else bb
                        fx = fee(px, q)
                        pnl = ((ep - px) * q) if isy else ((px - ep) * q)
                        h = settle(isy, ep, q, win)
                        g = AGG[key[2]]
                        g["x_pnl"] += pnl; g["x_fees"] += fx; g["x_ct"] += q
                        g["coh_h"] += h; g["trigs"] += 1
                        MOVERS[key[2]].append(((pnl - fx) - h, tk, key[0], key[1],
                                               pnl - fx, fx, h, q, ts - fts))
        else:
            ts, ftier, fm, fisy, fep, fq = lots[li]; li += 1
            for key, st in ST.items():
                if key[0] == ftier and key[1] == fm:
                    st["open"].append((ts, fisy, fep, fq))
        # settle untriggered leftovers now (identical across alphas & lanes)
        continue
    for key, st in ST.items():
        for (_, isy, ep, q) in st["open"]:
            AGG[key[2]]["s_pnl"] += settle(isy, ep, q, win)
        st["open"] = []
    for (_, t, m, isy, ep, q) in lots:
        gt[t] += settle(isy, ep, q, win)

lines = []
lines.append(f"=== SHADOW EXIT LAB | {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} ===")
lines.append(f"data={D}")
lines.append(f"α grid pre-committed BEFORE first run: {ALPHAS}")
lines.append(f"markets scored: all resolved so far; pending-ev markets skipped this pass: {pending_mkts}")
lines.append("population preservation: deltas measure ONLY each triggered cohort "
             "(cross-at-snapshot prices + kalshi taker fees vs same-lot HOLD settles)")
lines.append(f"HOLD ground truth re-tally: " +
             " ".join(f"{t}:${gt[t]:+.2f}" for t in ("T600","T1000","T2500")) +
             f"   TOTAL ${sum(gt.values()):+.2f}\n")
hdr = (f"{'α':>6} {'pockets':>8} {'x_ct':>8} {'x_pnl':>10} {'x_fees':>9} "
       f"{'x_net':>10} {'cohHOLD':>10} {'Δ(net-hold)':>12}")
lines.append(hdr); lines.append("-" * len(hdr))
for a in A:
    g = AGG[a]
    xnet = g["x_pnl"] - g["x_fees"]
    d = xnet - g["coh_h"]
    lines.append(f"{a:>6} {int(g['trigs']):>8} {g['x_ct']:>8.0f} {g['x_pnl']:>+10.2f} "
                 f"{g['x_fees']:>9.2f} {xnet:>+10.2f} {g['coh_h']:>+10.2f} {d:>+12.2f}")
lines.append("")
for a in A:
    mv = sorted(MOVERS[a], key=lambda x: -abs(x[0]))[:6]
    lines.append(f"-- biggest cohort swaps @α={a}:  Δ(stop-net − hold) | tk | tier/band | x_net$ | fees$ | hold$ | ct | age_s_at_trig")
    for row in mv[:6]:
        dd, tk, t, m, xn, fx, h, q, age = row
        lines.append(f"     {dd:>+10.2f}  {tk:<26} {t}/{m:<5} {xn:>+8.2f} {fx:>6.2f} {h:>+8.2f} {q:>7.1f} {age:>7.0f}")
lines.append("\nNOT EVIDENCE for criteria; exploration-only telemetry feeding future Phase-B "
             "exit-arm design. Live engine remains hash-frozen.")
open(OUT, "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
print(f"\nwritten -> {OUT}")
