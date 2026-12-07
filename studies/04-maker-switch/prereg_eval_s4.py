# Study 4 scoring script: maker quoting switch ("off when the taker chases the move or hits the thin side").
# Pre-registered in studies/04-maker-switch/PREREGISTERED_maker_switch.md. Run ONCE on data/s4-maker-switch after the capture ends.
#   python3 studies/04-maker-switch/prereg_eval_s4.py ~/kalshi/data/s4-maker-switch            <- the one scoring run
#   python3 studies/04-maker-switch/prereg_eval_s4.py ~/kalshi/data/s2-yes-side --selftest <- mechanics check on already-seen data only
# Features copy analysis/confluence_explore.py with PRE=1 (book strictly before the trade).
import json, bisect, collections, datetime as dt, os, sys
import numpy as np

D = sys.argv[1]; SELFTEST = "--selftest" in sys.argv
H = 300; NB = 10000; SEED = 20261120
rng = np.random.default_rng(SEED)


def pt(s):
    s = s.replace('Z', '').split('+')[0]
    for f in ('%Y-%m-%dT%H:%M:%S.%f', '%Y-%m-%dT%H:%M:%S'):
        try: return dt.datetime.strptime(s, f).replace(tzinfo=dt.timezone.utc).timestamp()
        except ValueError: pass


B = collections.defaultdict(list); T0 = None
for l in open(f"{D}/books.jsonl"):
    b = json.loads(l); T0 = b["ts"] if T0 is None else min(T0, b["ts"])
    B[b["tk"]].append((b["ts"], b["bb"], b["ba"], b["bsz"], b["asz"]))
for v in B.values(): v.sort()
IDX = {k: [r[0] for r in v] for k, v in B.items()}


def book(tk, t, before=False):
    if tk not in IDX: return None
    if before:
        i = bisect.bisect_left(IDX[tk], t) - 1
        if i < 0: return None
    else:
        i = min(bisect.bisect_left(IDX[tk], t), len(IDX[tk]) - 1)
    r = B[tk][i]
    if abs(r[0] - t) > 30 or not (0 < r[1] < r[2] < 1): return None
    return r


recs = []; seen = set()
for l in open(f"{D}/trades.jsonl"):
    t = json.loads(l)
    if t["id"] in seen: continue
    seen.add(t["id"]); ts = pt(t["ct"])
    if ts is None or ts < T0: continue
    b0 = book(t["tk"], ts, True); b1 = book(t["tk"], ts + H); bp = book(t["tk"], ts - 60, True)
    if not b0 or not b1: continue
    m0 = (b0[1] + b0[2]) / 2; m1 = (b1[1] + b1[2]) / 2; yp = t["yp"]
    pnl = ((yp - m1) if t["side"] == "yes" else (m1 - yp)) * 100          # maker P&L, cents/contract, + = maker wins
    imb = b0[3] / (b0[3] + b0[4]) if (b0[3] + b0[4]) > 0 else 0.5
    imb_t = (1 - imb) if t["side"] == "yes" else imb                      # share of depth on the side the taker hits
    mom = None if not bp else (m0 - (bp[1] + bp[2]) / 2) * 100 * (1 if t["side"] == "yes" else -1)
    chasing = mom is not None and mom > 0.5
    thin = imb_t < 0.3
    recs.append(dict(ev=t["tk"].rsplit("-", 1)[0], ts=ts, pnl=pnl, c=t["c"], on=not (chasing or thin),
                     spread=round((b0[2] - b0[1]) * 100), mid=m0,
                     city=t["tk"].split("-")[0].replace("KXHIGHT", "").replace("KXHIGH", ""),
                     hour=dt.datetime.fromtimestamp(ts, dt.timezone.utc).hour))


def clus(rows):
    """mean and event-cluster bootstrap 95% CI of the per-trade mean"""
    g = collections.defaultdict(lambda: [0., 0])
    for r in rows: g[r["ev"]][0] += r["pnl"]; g[r["ev"]][1] += 1
    s = np.array([v[0] for v in g.values()]); n = np.array([v[1] for v in g.values()])
    if len(s) < 2: return float("nan"), float("nan"), float("nan"), len(s)
    idx = rng.integers(0, len(s), (NB, len(s)))
    bs = s[idx].sum(1) / n[idx].sum(1)
    return s.sum() / n.sum(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), len(s)


def diff(a, b):
    """mean(a) - mean(b) with a joint event-cluster bootstrap"""
    evs = sorted({r["ev"] for r in a} | {r["ev"] for r in b})
    def agg(rows):
        g = collections.defaultdict(lambda: [0., 0])
        for r in rows: g[r["ev"]][0] += r["pnl"]; g[r["ev"]][1] += 1
        return np.array([g[e][0] for e in evs]), np.array([g[e][1] for e in evs])
    sa, na = agg(a); sb, nb = agg(b)
    idx = rng.integers(0, len(evs), (NB, len(evs)))
    with np.errstate(invalid="ignore", divide="ignore"):
        bs = sa[idx].sum(1) / na[idx].sum(1) - sb[idx].sum(1) / nb[idx].sum(1)
    bs = bs[np.isfinite(bs)]
    return sa.sum() / na.sum() - sb.sum() / nb.sum(), np.percentile(bs, 2.5), np.percentile(bs, 97.5)


ON = [r for r in recs if r["on"]]; OFF = [r for r in recs if not r["on"]]
print(f"=== Study 4 maker switch | data={D} | {'SELFTEST (seen data, no verdict)' if SELFTEST else 'SCORING RUN'} | "
      f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC}")
print(f"T0={dt.datetime.fromtimestamp(T0, dt.timezone.utc):%Y-%m-%d %H:%M:%S} UTC  trades scored={len(recs):,}  "
      f"events={len({r['ev'] for r in recs})}  ON={len(ON):,} ({len(ON) / max(1, len(recs)):.0%})  OFF={len(OFF):,}")

res = {}
m, lo, hi, ne = clus(ON)
res["P1"] = len(ON) >= 5000 and ne >= 30 and lo > 0
print(f"P1 ON-trades maker P&L 300s: n={len(ON)} events={ne} mean={m:+.3f}c cluster95=[{lo:+.3f},{hi:+.3f}]  "
      f"need n>=5000, events>=30, lo>0 -> {'PASS' if res['P1'] else 'FAIL'}")

d, dlo, dhi = diff(ON, OFF)
res["P2"] = dlo > 0
print(f"P2 switch adds value, mean(ON)-mean(OFF): {d:+.3f}c cluster95=[{dlo:+.3f},{dhi:+.3f}]  need lo>0 -> "
      f"{'PASS' if res['P2'] else 'FAIL'}")

blocks = []
for k in range(7):
    rows = [r for r in ON if T0 + k * 86400 <= r["ts"] < T0 + (k + 1) * 86400]
    if len(rows) >= 500: blocks.append((k, len(rows), np.mean([r["pnl"] for r in rows])))
pos = sum(1 for b in blocks if b[2] > 0)
res["P3"] = len(blocks) >= 5 and pos >= 5
print("P3 per-24h blocks (ON, n>=500): " + "; ".join(f"blk{k}: n={n} mean={mm:+.3f}" for k, n, mm in blocks) +
      f"  need >=5 qualifying blocks and >=5 with mean>0 -> {'PASS' if res['P3'] else 'FAIL'}")

one = [r for r in ON if r["spread"] == 1]
m1 = np.mean([r["pnl"] for r in one]) if one else float("nan")
res["P4"] = len(one) >= 1000 and m1 > 0
print(f"P4 ON trades in 1c-spread books: n={len(one)} mean={m1:+.3f}c  need n>=1000 and mean>0 -> "
      f"{'PASS' if res['P4'] else 'FAIL'}")

print(f"\nVERDICT: {'(selftest, no verdict)' if SELFTEST else ('CONFIRMED' if all(res.values()) else 'REJECTED')}")

print("\n--- Reported, not judged")
w = sum(r["pnl"] * r["c"] for r in ON) / max(1e-9, sum(r["c"] for r in ON))
print(f"  ON contract-weighted mean: {w:+.3f}c   OFF mean: {np.mean([r['pnl'] for r in OFF]):+.3f}c")
for name, key in (("city", lambda r: r["city"]), ("hour band UTC", lambda r: f"{r['hour'] // 3 * 3:02d}-{r['hour'] // 3 * 3 + 2:02d}"),
                  ("mid", lambda r: "<.10" if r["mid"] < .1 else ".10-.35" if r["mid"] < .35 else ".35-.65" if r["mid"] < .65 else ".65-.90" if r["mid"] < .9 else ">.90"),
                  ("spread", lambda r: f"{min(r['spread'], 4)}c{'+' if r['spread'] >= 4 else ''}")):
    g = collections.defaultdict(list)
    for r in ON: g[key(r)].append(r)
    print(f"  ON by {name}: " + "; ".join(f"{k} n={len(v)} {np.mean([r['pnl'] for r in v]):+.2f}" for k, v in sorted(g.items())))
