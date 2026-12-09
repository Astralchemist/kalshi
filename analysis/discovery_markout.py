"""DISCOVERY-window markouts for data/s2-yes-side (ts < T0 + 4 days only; the holdout is never read past the cut).
Same measurement as studies/02-yes-side/prereg_eval.py. Positive markout = maker adversely selected. Breakeven 0.50c."""
import json, bisect, statistics as st, collections, datetime as dt, sys
import numpy as np
D = "/home/bob/kalshi/data/s2-yes-side"; SEED = 20261106; NB = 5000; BE = 0.50
def pt(s):
    s = s.replace('Z', '')
    for f in ('%Y-%m-%dT%H:%M:%S.%f', '%Y-%m-%dT%H:%M:%S'):
        try: return dt.datetime.strptime(s, f).replace(tzinfo=dt.timezone.utc).timestamp()
        except ValueError: pass
B = collections.defaultdict(list); T0 = None
with open(f"{D}/books.jsonl") as fh:
    for l in fh:
        try: b = json.loads(l)
        except Exception: continue
        if T0 is None: T0 = b["ts"]
        T0 = min(T0, b["ts"])
        B[b["tk"]].append((b["ts"], (b["bb"] + b["ba"]) / 2))
CUT = T0 + 4 * 86400
for v in B.values(): v.sort()
IDX = {k: [r[0] for r in v] for k, v in B.items()}
def mid(tk, t):
    if tk not in IDX or t > CUT: return None
    i = bisect.bisect_left(IDX[tk], t); i = min(i, len(IDX[tk]) - 1)
    ts, m = B[tk][i]
    return m if abs(ts - t) <= 30 else None
recs = []; seen = set()
for l in open(f"{D}/trades.jsonl"):
    try: t = json.loads(l)
    except Exception: continue
    if t["id"] in seen: continue
    seen.add(t["id"]); ts = pt(t["ct"])
    if ts is None or ts < T0 or ts >= CUT: continue
    m0 = mid(t["tk"], ts)
    if m0 is None: continue
    r = dict(tk=t["tk"], ev=t["tk"].rsplit("-", 1)[0], ts=ts, m0=m0, c=t["c"], side=t["side"], day=int((ts - T0) // 86400))
    for h in (30, 120, 300):
        m1 = mid(t["tk"], ts + h)
        r[h] = None if m1 is None else ((m1 - m0) if t["side"] == "yes" else -(m1 - m0)) * 100
    recs.append(r)
def S(side=None, h=300, f=lambda r: True): return [r for r in recs if r[h] is not None and (side is None or r["side"] == side) and f(r)]
def ci(rs, h=300):
    g = collections.defaultdict(lambda: [0.0, 0])
    for r in rs: g[r["ev"]][0] += r[h]; g[r["ev"]][1] += 1
    s = np.array([v[0] for v in g.values()]); n = np.array([v[1] for v in g.values()])
    if len(s) < 2: return float("nan"), float("nan"), len(s)
    idx = np.random.default_rng(SEED).integers(0, len(s), (NB, len(s))); b = s[idx].sum(1) / n[idx].sum(1)
    return np.percentile(b, 2.5), np.percentile(b, 97.5), len(s)
def row(name, rs, h=300):
    if not rs: print(f"  {name:34} n=0"); return
    lo, hi, ne = ci(rs, h); m = st.mean(r[h] for r in rs)
    print(f"  {name:34} n={len(rs):6d} events={ne:3d} mean={m:6.3f}c  95%[{lo:6.3f},{hi:6.3f}]  {'< BE' if hi < BE else ('> BE' if lo > BE else 'unclear')}")
bk = lambda r: "<0.10" if r["m0"] < .1 else "0.10-0.35" if r["m0"] < .35 else "0.35-0.65" if r["m0"] < .65 else "0.65-0.90" if r["m0"] < .9 else ">0.90"
print(f"DISCOVERY data/s2-yes-side: {dt.datetime.utcfromtimestamp(T0):%m-%d %H:%M} -> {dt.datetime.utcfromtimestamp(min(CUT, max(r['ts'] for r in recs))):%m-%d %H:%M} UTC, scored trades {len(recs)}")
for h in (30, 120, 300):
    print(f"\n-- markout {h}s (positive = maker loses; breakeven 0.50c)")
    row("all", S(None, h), h); row("YES-takers", S("yes", h), h); row("NO-takers", S("no", h), h)
print("\n-- YES-takers 300s by day / price bucket")
for d in sorted({r["day"] for r in recs}): row(f"day {d}", S("yes", 300, lambda r, d=d: r["day"] == d))
for b in ("<0.10", "0.10-0.35", "0.35-0.65", "0.65-0.90", ">0.90"): row(f"mid {b}", S("yes", 300, lambda r, b=b: bk(r) == b))
print("\n-- NO-takers 300s by price bucket")
for b in ("<0.10", "0.10-0.35", "0.35-0.65", "0.65-0.90", ">0.90"): row(f"mid {b}", S("no", 300, lambda r, b=b: bk(r) == b))
