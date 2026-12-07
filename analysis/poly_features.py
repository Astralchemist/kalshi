# EXPLORATORY feature extraction for the polynomial-expansion pass on data/s4-maker-switch (Study 4 is scored; discovery lane only).
# Exactly the PRE=1 book convention of studies/04-maker-switch/prereg_eval_s4.py: features from the last book strictly BEFORE
# the trade, within 30s; target from the book at +300s, within 30s. Writes one CSV row per usable trade.
#   python3 analysis/poly_features.py ~/kalshi/data/s4-maker-switch data/s4-maker-switch/_poly_trades.csv
import bisect, collections, csv, datetime as dt, json, sys

D = sys.argv[1]
OUT = sys.argv[2]
H = 300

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

MON = {m: i for i, m in enumerate(["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"], 1)}
trades = [json.loads(l) for l in open(f"{D}/trades.jsonl")]
seen = set(); TT = collections.defaultdict(list)
for t in trades:
    if t["id"] in seen: continue
    seen.add(t["id"]); ts = pt(t["ct"])
    if ts and ts >= T0: TT[t["tk"]].append(ts)
for v in TT.values(): v.sort()

cols = ["ts","day","ev","city","side","c","mid","spread_c","mom","mom_missing","imb_t","burst",
        "lead","hband","midband","spreadband","sizeband","leadband","imbband","momband","burstband","pnl"]
n = 0
with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(cols)
    seen = set()
    for t in trades:
        if t["id"] in seen: continue
        seen.add(t["id"]); ts = pt(t["ct"])
        if ts is None or ts < T0: continue
        b0 = book(t["tk"], ts, True); b1 = book(t["tk"], ts + H); bp = book(t["tk"], ts - 60, True)
        if not b0 or not b1: continue
        m0 = (b0[1] + b0[2]) / 2; m1 = (b1[1] + b1[2]) / 2; yp = t["yp"]
        pnl = ((yp - m1) if t["side"] == "yes" else (m1 - yp)) * 100
        ev = t["tk"].rsplit("-", 1)[0]; code = ev.split("-")[1]
        try: edate = dt.date(2000 + int(code[:2]), MON[code[2:5]], int(code[5:7]))
        except Exception: continue
        tdt = dt.datetime.fromtimestamp(ts, dt.timezone.utc)
        lead = (edate - (tdt - dt.timedelta(hours=5)).date()).days
        imb = b0[3] / (b0[3] + b0[4]) if (b0[3] + b0[4]) > 0 else 0.5
        imb_t = (1 - imb) if t["side"] == "yes" else imb
        mom = None if not bp else (m0 - (bp[1] + bp[2]) / 2) * 100 * (1 if t["side"] == "yes" else -1)
        k = TT[t["tk"]]; burst = bisect.bisect_left(k, ts) - bisect.bisect_left(k, ts - 60)
        spread_c = round((b0[2] - b0[1]) * 100)
        hband = ["00-05","06-11","12-14","15-17","18-20","21-23"][
            [5,11,14,17,20,23].index(next(x for x in [5,11,14,17,20,23] if tdt.hour <= x))]
        w.writerow([ts, int((ts - T0) // 86400), ev, ev.split("-")[0].replace("KXHIGHT","").replace("KXHIGH",""),
                    t["side"], t["c"], m0, spread_c, "" if mom is None else round(mom, 4), int(mom is None),
                    round(imb_t, 4), burst, lead, hband,
                    "<.10" if m0 < .10 else ".10-.35" if m0 < .35 else ".35-.65" if m0 < .65 else ".65-.90" if m0 < .90 else ">.90",
                    f"{min(spread_c,4)}c{'+' if spread_c >= 4 else ''}",
                    "<10" if t["c"] < 10 else "10-100" if t["c"] < 100 else "100-1k" if t["c"] < 1000 else ">=1k",
                    "before-day" if lead >= 1 else "same-day" if lead == 0 else "after-day",
                    "taker hits thin" if imb_t < 0.3 else "taker hits thick" if imb_t > 0.7 else "balanced",
                    "n/a" if mom is None else "chasing" if mom > 0.5 else "fading" if mom < -0.5 else "flat",
                    "alone" if burst == 0 else "1-4 prior/60s" if burst < 5 else "5+ prior/60s",
                    round(pnl, 5)])
        n += 1
print(f"wrote {n} rows -> {OUT}  T0={dt.datetime.fromtimestamp(T0, dt.timezone.utc):%Y-%m-%d %H:%M UTC}")
