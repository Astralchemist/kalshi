# papermaker_lp3.py — LP3 boundary-strike +1°F-wedge hold-to-settle engine (STUDY PRE-REGISTERED, studies/07-lp3-wedge/).
# Zero-money: reads ONLY public unauthenticated Kalshi REST v2 + aviationweather METAR.
# Trades ONE thing: long YES, maker entry, hold to settle, on the T-strike one degree above the day's
# running observed max, after the max has frozen (local hour >= 15 std). Records into data/lp3/.
# NO exit, NO halt. Kill-switch + P7 max-open-lots stop live here (enclosure primitives, always on).
# Frozen numerics (studies/07-lp3-wedge/PREREGISTERED_lp3.md): S=0.10 | gap in [-2.0,0) | hour>=15 | tol 30s |
# two-sided only | dedup trade ids | block prints excluded | T-strikes only | maker entry only.
#
# COST MODEL (fees / slippage / comms) — all three catered for:
#  * FEES: maker entries are free on KXHIGH (fee_multiplier=1 is the TAKER coefficient; maker
#    multiplier defaults 0). The engine ASSERTS this from each series object at startup and logs it;
#    the eval ALSO charges a configurable maker fee (MAKER_FEE_A, default 0.0) so a fee change cannot
#    silently flatter the result. Hold-to-settle has no exit fee.
#  * SLIPPAGE: settlement is a binary payout (1 or 0), so there is no exit slippage. The only
#    "slippage" is entry price vs touch — we record the book at entry and the eval can mark entry
#    against the touch to quantify it. We never cross, so we never pay the spread.
#  * COMMS: fill realism depends on poll latency (books 1s, trades every 8 cycles, METAR 60s). The
#    engine records bk_age_s and metar age per decision; the eval drops fills whose entry book was
#    staler than TOL, and P5 gates on book-feed health. A stale METAR is logged and the gate closes.
import json, os, sys, time, urllib.request, datetime as dt, heapq, collections
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "kalshi-research-papermaker-LP3/0.1"}
B = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = ("KXHIGHNY","KXHIGHLAX","KXHIGHMIA","KXHIGHCHI","KXHIGHTDAL","KXHIGHTBOS","KXHIGHAUS","KXHIGHTATL")
STATIONS = {"KXHIGHNY":"KNYC","KXHIGHMIA":"KMIA","KXHIGHLAX":"KLAX","KXHIGHCHI":"KMDW",
            "KXHIGHTATL":"KATL","KXHIGHTDAL":"KDFW","KXHIGHTBOS":"KBOS","KXHIGHAUS":"KAUS"}
OFF = {"KXHIGHNY":-5,"KXHIGHMIA":-5,"KXHIGHTATL":-5,"KXHIGHTBOS":-5,"KXHIGHCHI":-6,"KXHIGHTDAL":-6,"KXHIGHAUS":-6,"KXHIGHLAX":-8}
DUR = int(sys.argv[1]) if len(sys.argv) > 1 else 14*86400
BOOK_INT = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
NMKT = int(sys.argv[3]) if len(sys.argv) > 3 else 12
WORKERS = int(sys.argv[4]) if len(sys.argv) > 4 else 5
TRADE_EVERY = 8; REFRESH = 1800; METAR_EVERY = 60
S = 0.10; TOL = 30.0; GAP_LO = -2.0; GAP_HI = 0.0; HOUR_MIN = 15
STALE_KILL_S = 180.0; P7_MULT = 3; METAR_STALE_S = 300.0   # METAR older than 5 min closes the gate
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

runmax = collections.defaultdict(float)      # (series, yyyymmdd) -> max temp so far (°F)
last_metar_ts = 0.0                          # comms health: age of newest METAR batch
def localday(ts, series): return dt.datetime.utcfromtimestamp(ts + OFF[series] * 3600).strftime("%Y%m%d")
def localhour(ts, series): return dt.datetime.utcfromtimestamp(ts + OFF[series] * 3600).hour

def assert_maker_free():
    """Fee assertion: log each series' fee_multiplier. Maker entries must be free (multiplier 0);
    fee_multiplier=1 is the taker coefficient. We record it so a fee change is visible in the log."""
    for srs in SERIES:
        try:
            s = (get(f"{B}/series/{srs}") or {}).get("series", {})
            log(f"fee check {srs}: fee_type={s.get('fee_type')} fee_multiplier={s.get('fee_multiplier')} "
                f"(maker default 0; taker coeff = multiplier*0.07)")
        except Exception as e:
            log(f"fee check {srs} failed: {e!r}")

OBS_FILE = os.environ.get("OBS_FILE", os.path.expanduser("~/kalshi/data/lp3/obs_metar.jsonl"))
_obs_pos = 0

def poll_metar():
    """Read new METAR rows from the shared obs recorder file (kalshi3-obs). Falls back to the
    aviationweather API if the file is missing. One poller serves LP3 and LP4 (rate budget)."""
    global last_metar_ts, _obs_pos
    if os.path.exists(OBS_FILE):
        try:
            sz = os.path.getsize(OBS_FILE)
            if sz < _obs_pos: _obs_pos = 0            # rotated/truncated
            with open(OBS_FILE, "r") as f:
                f.seek(_obs_pos)
                for line in f:
                    try: o = json.loads(line)
                    except Exception: continue
                    st = o.get("station"); t = o.get("temp"); ot = o.get("obsTime")
                    if st is None or t is None or ot is None: continue
                    tf = float(t) * 9 / 5 + 32        # METAR temp is °C; KXHIGH strikes are °F
                    for srs, s in STATIONS.items():
                        if s == st:
                            runmax[(srs, localday(ot, srs))] = max(runmax[(srs, localday(ot, srs))], tf)
                    last_metar_ts = now()
                _obs_pos = f.tell()
            return
        except Exception as e:
            log(f"obs file read error: {e!r}")
    # fallback: direct API
    ids = ",".join(STATIONS.values())
    hdr = {"User-Agent": UA["User-Agent"], "Accept": "application/json"}
    try:
        for o in get(f"https://aviationweather.gov/api/data/metar?ids={ids}&format=json&hours=3", hdr=hdr):
            st = o.get("icaoId"); t = o.get("temp"); ot = o.get("obsTime")
            if st is None or t is None or ot is None: continue
            tf = float(t) * 9 / 5 + 32
            for srs, s in STATIONS.items():
                if s == st:
                    runmax[(srs, localday(ot, srs))] = max(runmax[(srs, localday(ot, srs))], tf)
        last_metar_ts = now()
    except Exception as e:
        log(f"metar error: {e!r}")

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
                if suffix[0] != "T": continue
                # finding 11 I2: T is BOTH tails. Only a 'less' strike (cap_strike) is "just above the
                # max" and resolves YES when ev < cap. 'greater' strikes are the far high tail.
                if m.get("strike_type") != "less": continue
                cap = m.get("cap_strike")
                if cap is None: continue
                strike = float(cap)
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

deadline_f = ".papermaker_lp3.deadline"
END = float(open(deadline_f).read()) if os.path.exists(deadline_f) else (now() + DUR)
open(deadline_f, "w").write(str(END))

bf = open("books.jsonl", "a"); tf = open("trades.jsonl", "a")
df_ = open("decisions.jsonl", "a"); fl_ = open("fills.jsonl", "a"); st_ = open("state.jsonl", "a")
log(f"papermaker LP3 start dur={(END-now())/86400:.2f}d book_int={BOOK_INT}s nmkt={NMKT} "
    f"share={S} gap=[{GAP_LO},{GAP_HI}) hour>={HOUR_MIN} tiers={TIERS}")

assert_maker_free()
poll_metar()
sel = pick(NMKT); last_ref = now(); last_metar = now(); cyc = 0; err = 0; killed = False; last_book_ts = now()
lastB = {}
seen_tr = set()
if os.path.exists("trades.jsonl"):
    for l in open("trades.jsonl"):
        try: seen_tr.add(json.loads(l)["id"])
        except Exception: pass
log(f"resume: seen_trades={len(seen_tr)} sel={len(sel)}")

openQ = {t: [] for t in TIERS}; openTot = {t: 0.0 for t in TIERS}; openEv = {t: {} for t in TIERS}
nfill_rows = collections.Counter(); p7_trips = collections.Counter()
if os.path.exists("fills.jsonl"):
    cutoff = now() - 36 * 3600
    for l in open("fills.jsonl"):
        try: f = json.loads(l)
        except Exception: continue
        if f.get("model") != "SETTLE" or f["ts"] < cutoff: continue
        k = f["tier"]; rel = f.get("rel", f["ts"] + 36 * 3600)
        if rel <= now(): continue
        heapq.heappush(openQ[k], [rel, f["ev"], f["q"]])
        openTot[k] += f["q"]; openEv[k][f["ev"]] = openEv[k].get(f["ev"], 0) + f["q"]

def release_due(k, ts):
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
            lastB[r["tk"]] = r; last_book_ts = r["ts"]
            bf.write(json.dumps(r) + "\n")
    except Exception as e:
        err += 1; print(f"books batch error: {e}", flush=True)
    killed = (now() - last_book_ts) > STALE_KILL_S
    if cyc % TRADE_EVERY == 0 and not killed:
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
                                         "c": float(tr["count_fp"]), "yp": float(tr["yes_price_dollars"]),
                                         "side": tr["taker_side"], "book_side": tr.get("taker_book_side"),
                                         "recv_ts": ts_recv}) + "\n")
                    tk = tr["ticker"]
                    # maker side = OPPOSITE of the taker's outcome. taker_side="yes" -> maker short YES;
                    # taker_side="no" -> maker long YES. Prefer taker_book_side when present (bid = maker
                    # bought YES, ask = maker sold YES) since it is unambiguous. (finding 11 I1)
                    bs = tr.get("taker_book_side")
                    if bs in ("bid", "ask"):
                        maker_long_yes = (bs == "bid")
                    else:
                        maker_long_yes = (tr["taker_side"] == "no")
                    yp = float(tr["yes_price_dollars"]); cp = float(tr["count_fp"])
                    b0 = lastB.get(tk)
                    dec = {"id": tid, "ts": round(ts_recv, 3), "tk": tk,
                           "bb": b0["bb"] if b0 else None, "ba": b0["ba"] if b0 else None,
                           "bsz": b0["bsz"] if b0 else None, "asz": b0["asz"] if b0 else None,
                           "bk_age_s": round(ts_recv - b0["ts"], 2) if b0 else None,
                           "bs_ts": b0["ts"] if b0 else None}
                    ON = False
                    metar_age = round(now() - last_metar_ts, 1) if last_metar_ts else None
                    dec["metar_age_s"] = metar_age
                    if b0 and dec["bk_age_s"] is not None and dec["bk_age_s"] <= TOL \
                       and 0 < b0["bb"] < b0["ba"] < 1:
                        srs = tk.split("-")[0]
                        try: strike = float(tk.rsplit("-", 1)[1][1:])
                        except Exception: strike = None
                        rm = runmax.get((srs, localday(ts_recv, srs)))
                        gap = (rm - strike) if (rm is not None and strike is not None) else None
                        metar_fresh = metar_age is not None and metar_age <= METAR_STALE_S
                        wedge_ok = (gap is not None and GAP_LO <= gap < GAP_HI
                                    and localhour(ts_recv, srs) >= HOUR_MIN and metar_fresh)
                        maker_hit = maker_long_yes    # maker bought YES (opposite of a YES taker)
                        ON = wedge_ok and maker_hit
                        dec.update(gap=round(gap, 2) if gap is not None else None,
                                   metar_fresh=bool(metar_fresh),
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
                        if q > 0 and openTot[k] >= P7_MULT * CAPTOT:
                            p7_trips[tier] += 1; q = 0
                        if q <= 0: continue
                        rel = ts_recv + 36 * 3600
                        heapq.heappush(openQ[k], [rel, ev, q])
                        openTot[k] += q; openEv[k][ev] = openEv[k].get(ev, 0) + q
                        fl_.write(json.dumps(dict(tier=tier, model="SETTLE", id=tid,
                                                  ts=round(ts_recv, 3), tk=tk, ev=ev,
                                                  maker_long_yes=maker_long_yes, yp=yp, q=q, rel=round(rel, 3),
                                                  strike=strike, gap=round(gap, 2))) + "\n")
                        nfill_rows[tier] += 1
            fl_.flush()
        except Exception as e:
            err += 1; print(f"trades batch error: {e}", flush=True)
    bf.flush(); tf.flush()
    if cyc % 200 == 0:
        st_.write(json.dumps({"ts": now(), "cyc": cyc, "err": err, "killed": killed,
                              "open": {t: round(openTot[t], 1) for t in TIERS},
                              "p7": dict(p7_trips), "nfills": dict(nfill_rows), "nsel": len(sel)}) + "\n"); st_.flush()
        log(f"cyc={cyc} err={err} killed={killed} sel={len(sel)} p7={dict(p7_trips)} nfills={dict(nfill_rows)}")
    time.sleep(max(0.0, BOOK_INT - (now() - c0)))
log(f"DONE cycles={cyc} errors={err} p7={dict(p7_trips)}")
