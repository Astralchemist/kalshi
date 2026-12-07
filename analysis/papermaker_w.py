# papermaker_w.py — WEDGE-1 boundary-strike hold-to-settle engine (STUDY PRE-REGISTERED, studies/06-wedge-1/).
# Zero-money: reads ONLY public unauthenticated Kalshi REST v2 + aviationweather METAR.
# Trades ONE thing: long YES, maker entry, hold to settle, on the T-strike exactly one degree above
# the day's running observed max, taken after the max has frozen (local hour >= 15 std).
# Records decision/fill tapes into datap3/. NO exit, NO halt. All accounting recomputable offline.
# Frozen numerics (studies/06-wedge-1/PREREGISTERED_wedge.md): S=0.10 | wedge gap in [-2.0, 0) | local hour >= 15 |
# book age tol 30s | two-sided only | dedup trade ids | block prints excluded | T-strikes only.
import json, os, sys, time, urllib.request, datetime as dt, heapq, collections
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "kalshi-research-papermaker-WEDGE/0.1"}
B = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = ("KXHIGHNY","KXHIGHLAX","KXHIGHMIA","KXHIGHCHI","KXHIGHTDAL","KXHIGHTBOS","KXHIGHAUS","KXHIGHTATL")
STATIONS = {"KXHIGHNY":"KNYC","KXHIGHMIA":"KMIA","KXHIGHLAX":"KLAX","KXHIGHCHI":"KMDW",
            "KXHIGHTATL":"KATL","KXHIGHTDAL":"KDFW","KXHIGHTBOS":"KBOS","KXHIGHAUS":"KAUS"}
# local standard-time offsets (venue anchors to standard time year-round; finding 8)
OFF = {"KXHIGHNY":-5,"KXHIGHMIA":-5,"KXHIGHTATL":-5,"KXHIGHTBOS":-5,"KXHIGHCHI":-6,"KXHIGHTDAL":-6,"KXHIGHAUS":-6,"KXHIGHLAX":-8}
DUR = int(sys.argv[1]) if len(sys.argv) > 1 else 14*86400
BOOK_INT = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
NMKT = int(sys.argv[3]) if len(sys.argv) > 3 else 12
WORKERS = int(sys.argv[4]) if len(sys.argv) > 4 else 5
TRADE_EVERY = 8; REFRESH = 1800; METAR_EVERY = 60
S = 0.10; TOL = 30.0; GAP_LO = -2.0; GAP_HI = 0.0; HOUR_MIN = 15
TIERS = {"T600": (60, 6), "T1000": (100, 10), "T2500": (250, 25)}   # (CAP_TOT, CONC_EV)

def now(): return time.time()
def log(m): print(f"[{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M:%S}] {m}", flush=True)

def get(u, tries=3, hdr=None):
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=hdr or UA), timeout=20))
        except Exception:
            if i == tries - 1: raise
            time.sleep(1.0 * (i + 1))

# --- running observed max per (series, local-std day), from METAR ---
runmax = collections.defaultdict(float)      # (series, yyyymmdd) -> max temp so far
def localday(ts, series):
    return dt.datetime.utcfromtimestamp(ts + OFF[series] * 3600).strftime("%Y%m%d")
def localhour(ts, series):
    return dt.datetime.utcfromtimestamp(ts + OFF[series] * 3600).hour

def poll_metar():
    ids = ",".join(STATIONS.values())
    hdr = {"User-Agent": UA["User-Agent"], "Accept": "application/json"}
    try:
        for o in get(f"https://aviationweather.gov/api/data/metar?ids={ids}&format=json&hours=3", hdr=hdr):
            st = o.get("icaoId"); t = o.get("temp"); ot = o.get("obsTime")
            if st is None or t is None or ot is None: continue
            tf = float(t) * 9 / 5 + 32          # METAR temp is °C; KXHIGH strikes are °F
            for srs, s in STATIONS.items():
                if s == st:
                    runmax[(srs, localday(ot, srs))] = max(runmax[(srs, localday(ot, srs))], tf)
    except Exception as e:
        log(f"metar error: {e!r}")

# --- market selection: T-strikes only, one degree above the running max, after freeze ---
def pick(n):
    out = []
    for srs in SERIES:
        try:
            ms = get(f"{B}/markets?series_ticker={srs}&status=open&limit=80")["markets"]
        except Exception:
            continue
        for m in ms:
            tk = m["ticker"]
            try:
                suffix = tk.rsplit("-", 1)[1]
                if suffix[0] != "T": continue          # T-strikes only
                strike = float(suffix[1:])
                yb = 1 - float(m["no_ask_dollars"]); ya = 1 - float(m["no_bid_dollars"])
                v = float(m.get("volume_24h_fp") or 0)
            except Exception:
                continue
            if not (ya > yb and v > 0): continue
            rm = runmax.get((srs, localday(now(), srs)))
            if rm is None: continue
            gap = rm - strike
            if GAP_LO <= gap < GAP_HI and localhour(now(), srs) >= HOUR_MIN:
                out.append((v, tk))
    out.sort(reverse=True)
    return [tk for _, tk in out[:n]]

def fetch_book(tk):
    d = get(f"{B}/markets/{tk}/orderbook").get("orderbook_fp") or {}
    yes = [(float(p), float(s)) for p, s in (d.get("yes_dollars") or [])]
    no = [(float(p), float(s)) for p, s in (d.get("no_dollars") or [])]
    bb = max((p for p, _ in yes), default=0.0); ba = 1 - max((p for p, _ in no), default=1.0)
    bsz = sum(s for p, s in yes if p == bb)
    asz = sum(s for p, s in no if abs(p - (1 - ba)) < 1e-9)
    return {"ts": now(), "tk": tk, "bb": bb, "ba": ba, "bsz": bsz, "asz": asz}

deadline_f = ".papermaker_w.deadline"
END = float(open(deadline_f).read()) if os.path.exists(deadline_f) else (now() + DUR)
open(deadline_f, "w").write(str(END))

bf = open("books.jsonl", "a"); tf = open("trades.jsonl", "a")
df_ = open("decisions.jsonl", "a"); fl_ = open("fills.jsonl", "a"); st_ = open("state.jsonl", "a")
log(f"papermaker WEDGE start dur={(END-now())/86400:.2f}d book_int={BOOK_INT}s nmkt={NMKT} "
    f"share={S} gap=[{GAP_LO},{GAP_HI}) hour>={HOUR_MIN} tiers={TIERS}")

poll_metar()
sel = pick(NMKT); last_ref = now(); last_metar = now(); cyc = 0; err = 0
lastB = {}
seen_tr = set()
if os.path.exists("trades.jsonl"):
    for l in open("trades.jsonl"):
        try: seen_tr.add(json.loads(l)["id"])
        except Exception: pass
log(f"resume: seen_trades={len(seen_tr)} sel={len(sel)}")

openQ = {t: [] for t in TIERS}; openTot = {t: 0.0 for t in TIERS}; openEv = {t: {} for t in TIERS}
nfill_rows = collections.Counter()

def release_due(k, ts):
    # hold to settle: release only when the event's market is gone (ev not in sel) — approximated by
    # a 36h clock so a dead event frees its room; settle accounting is offline from evALL.
    guard = 0
    while openQ[k] and openQ[k][0][0] <= ts and guard < 10000:
        guard += 1
        rel, ev, q = heapq.heappop(openQ[k])
        openTot[k] -= q
        e = openEv[k].get(ev, 0) - q
        if e > 1e-9: openEv[k][ev] = e
        else: openEv[k].pop(ev, None)

ex = ThreadPoolExecutor(max_workers=WORKERS)

while now() < END:
    c0 = now(); cyc += 1
    for k in TIERS: release_due(k, c0)
    if now() - last_metar > METAR_EVERY:
        poll_metar(); last_metar = now()
    if now() - last_ref > REFRESH or not sel:
        try:
            new = pick(NMKT)
            sel = new; log(f"refreshed -> {len(sel)} markets {sel[:4]}")
        except Exception:
            pass
        last_ref = now()
    try:
        for r in ex.map(lambda tk: fetch_book(tk), sel):
            lastB[r["tk"]] = r
            bf.write(json.dumps(r) + "\n")
    except Exception as e:
        err += 1; print(f"books batch error: {e}", flush=True)
    if cyc % TRADE_EVERY == 0:
        def ft(tk):
            try:
                return get(f"{B}/markets/trades?ticker={tk}&limit=100").get("trades", [])
            except Exception:
                return []
        try:
            for lst in ex.map(ft, sel):
                for tr in lst:
                    tid = tr["trade_id"]
                    if tid in seen_tr: continue
                    seen_tr.add(tid)
                    if tr.get("is_block_trade"): continue
                    ts_recv = now()
                    tf.write(json.dumps({"id": tid, "tk": tr["ticker"], "ct": tr["created_time"],
                                         "c": float(tr["count_fp"]),
                                         "yp": float(tr["yes_price_dollars"]),
                                         "side": tr["taker_side"], "recv_ts": ts_recv}) + "\n")
                    tk = tr["ticker"]; isy = (tr["taker_side"] == "yes")
                    yp = float(tr["yes_price_dollars"]); cp = float(tr["count_fp"])
                    b0 = lastB.get(tk)
                    dec = {"id": tid, "ts": round(ts_recv, 3), "tk": tk,
                           "bb": b0["bb"] if b0 else None, "ba": b0["ba"] if b0 else None,
                           "bsz": b0["bsz"] if b0 else None, "asz": b0["asz"] if b0 else None,
                           "bk_age_s": round(ts_recv - b0["ts"], 2) if b0 else None,
                           "bs_ts": b0["ts"] if b0 else None}
                    ON = False
                    if b0 and dec["bk_age_s"] is not None and dec["bk_age_s"] <= TOL \
                       and 0 < b0["bb"] < b0["ba"] < 1:
                        # wedge gate: this ticker must still be the one above the max
                        srs = tk.split("-")[0]
                        try: strike = float(tk.rsplit("-", 1)[1][1:])
                        except Exception: strike = None
                        rm = runmax.get((srs, localday(ts_recv, srs)))
                        gap = (rm - strike) if (rm is not None and strike is not None) else None
                        wedge_ok = gap is not None and GAP_LO <= gap < GAP_HI and localhour(ts_recv, srs) >= HOUR_MIN
                        # maker entry only: we must be the resting bid, i.e. the print hit the bid
                        # (taker sold YES) — a taker-buy print crossed the spread and is not our fill.
                        maker_hit = isy
                        ON = wedge_ok and maker_hit
                        dec.update(gap=round(gap, 2) if gap is not None else None,
                                   wedge_ok=bool(wedge_ok), maker_hit=bool(maker_hit), ON=ON)
                    df_.write(json.dumps(dec) + "\n"); df_.flush()
                    if not ON: continue
                    ev = tk.rsplit("-", 1)[0]
                    depth_at_best = b0["bsz"]        # our side is the bid (we buy YES)
                    for tier, (CAPTOT, CONCEV) in TIERS.items():
                        want = min(depth_at_best * S, cp)
                        k = tier
                        release_due(k, ts_recv)
                        q = min(want, CAPTOT - openTot[k], CONCEV - openEv[k].get(ev, 0))
                        if q <= 0: continue
                        heapq.heappush(openQ[k], [ts_recv + 36 * 3600, ev, q])
                        openTot[k] += q; openEv[k][ev] = openEv[k].get(ev, 0) + q
                        fl_.write(json.dumps(dict(tier=tier, model="SETTLE", id=tid,
                                                  ts=round(ts_recv, 3), tk=tk, ev=ev,
                                                  isy=isy, yp=yp, q=q,
                                                  strike=strike, gap=round(gap, 2))) + "\n")
                        nfill_rows[tier] += 1
            fl_.flush()
        except Exception as e:
            err += 1; print(f"trades batch error: {e}", flush=True)
    bf.flush(); tf.flush()
    if cyc % 200 == 0:
        st_.write(json.dumps({"ts": now(), "cyc": cyc, "err": err,
                              "open": {t: round(openTot[t], 1) for t in TIERS},
                              "nEv": {t: len(openEv[t]) for t in TIERS},
                              "nfills": dict(nfill_rows), "nsel": len(sel)}) + "\n"); st_.flush()
        log(f"cyc={cyc} err={err} sel={len(sel)} open={ {t: round(openTot[t]) for t in TIERS} } "
            f"nfills={dict(nfill_rows)}")
    time.sleep(max(0.0, BOOK_INT - (now() - c0)))
log(f"DONE cycles={cyc} errors={err}")
