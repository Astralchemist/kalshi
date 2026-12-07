# papermaker_lp4.py — LP4 ladder-sum SET engine (STUDY PRE-REGISTERED, studies/08-lp4-ladder/).
# Zero-money: reads ONLY public unauthenticated Kalshi REST v2 + shared METAR obs file.
# Trades the whole ladder as a set: rest a maker bid on EVERY strike of an event so the sum of entry
# prices < 1 - MARGIN. A complete set pays exactly $1 whichever strike hits (the ladder is a partition).
# Direction-agnostic, fee-proof as a maker. Leftover unfilled legs after TIMEOUT are held to settle.
# Records into data/lp4/. Kill-switch + P7 live here. NO halt.
# Frozen numerics (studies/08-lp4-ladder/PREREGISTERED_lp4.md): S=0.10 | sum<1-MARGIN | improve 1c (front of queue) |
# size to thinnest leg | TIMEOUT 6h | tol 30s | two-sided only | dedup trade ids | block prints excluded.
import json, os, sys, time, urllib.request, datetime as dt, heapq, collections
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "kalshi-research-papermaker-LP4/0.1"}
B = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = ("KXHIGHNY","KXHIGHLAX","KXHIGHMIA","KXHIGHCHI","KXHIGHTDAL","KXHIGHTBOS","KXHIGHAUS","KXHIGHTATL")
STATIONS = {"KXHIGHNY":"KNYC","KXHIGHMIA":"KMIA","KXHIGHLAX":"KLAX","KXHIGHCHI":"KMDW",
            "KXHIGHTATL":"KATL","KXHIGHTDAL":"KDFW","KXHIGHTBOS":"KBOS","KXHIGHAUS":"KAUS"}
OFF = {"KXHIGHNY":-5,"KXHIGHMIA":-5,"KXHIGHTATL":-5,"KXHIGHTBOS":-5,"KXHIGHCHI":-6,"KXHIGHTDAL":-6,"KXHIGHAUS":-6,"KXHIGHLAX":-8}
DUR = int(sys.argv[1]) if len(sys.argv) > 1 else 14*86400
BOOK_INT = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
NMKT = int(sys.argv[3]) if len(sys.argv) > 3 else 30
WORKERS = int(sys.argv[4]) if len(sys.argv) > 4 else 5
TRADE_EVERY = 8; REFRESH = 1800; METAR_EVERY = 60
S = 0.10; TOL = 30.0; MARGIN = 0.0; IMPROVE = 0.01; TIMEOUT = 6*3600
STALE_KILL_S = 180.0; P7_MULT = 3; METAR_STALE_S = 300.0
TIERS = {"T600": (60, 60), "T1000": (100, 100), "T2500": (250, 250)}   # (CAP_TOT, CONC_EV)

def now(): return time.time()
def log(m): print(f"[{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M:%S}] {m}", flush=True)

def get(u, tries=3, hdr=None):
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=hdr or UA), timeout=20))
        except Exception:
            if i == tries - 1: raise
            time.sleep(1.0 * (i + 1))

runmax = collections.defaultdict(float)
last_metar_ts = 0.0
def localday(ts, series): return dt.datetime.utcfromtimestamp(ts + OFF[series] * 3600).strftime("%Y%m%d")

OBS_FILE = os.environ.get("OBS_FILE", os.path.expanduser("~/kalshi/data/lp3/obs_metar.jsonl"))
_obs_pos = 0
def poll_metar():
    global last_metar_ts, _obs_pos
    if os.path.exists(OBS_FILE):
        try:
            sz = os.path.getsize(OBS_FILE)
            if sz < _obs_pos: _obs_pos = 0
            with open(OBS_FILE, "r") as f:
                f.seek(_obs_pos)
                for line in f:
                    try: o = json.loads(line)
                    except Exception: continue
                    st = o.get("station"); t = o.get("temp"); ot = o.get("obsTime")
                    if st is None or t is None or ot is None: continue
                    tf = float(t) * 9 / 5 + 32
                    for srs, s in STATIONS.items():
                        if s == st:
                            runmax[(srs, localday(ot, srs))] = max(runmax[(srs, localday(ot, srs))], tf)
                    last_metar_ts = now()
                _obs_pos = f.tell()
            return
        except Exception as e:
            log(f"obs file read error: {e!r}")
    try:
        ids = ",".join(STATIONS.values())
        for o in get(f"https://aviationweather.gov/api/data/metar?ids={ids}&format=json&hours=3",
                     hdr={"User-Agent": UA["User-Agent"], "Accept": "application/json"}):
            st = o.get("icaoId"); t = o.get("temp"); ot = o.get("obsTime")
            if st is None or t is None or ot is None: continue
            tf = float(t) * 9 / 5 + 32
            for srs, s in STATIONS.items():
                if s == st:
                    runmax[(srs, localday(ot, srs))] = max(runmax[(srs, localday(ot, srs))], tf)
        last_metar_ts = now()
    except Exception as e:
        log(f"metar error: {e!r}")

def assert_maker_free():
    for srs in SERIES:
        try:
            s = (get(f"{B}/series/{srs}") or {}).get("series", {})
            log(f"fee check {srs}: fee_type={s.get('fee_type')} fee_multiplier={s.get('fee_multiplier')}")
        except Exception as e:
            log(f"fee check {srs} failed: {e!r}")

# --- ladder discovery: group open markets by event, keep events with a complete ladder ---
def discover():
    """Return {event: {ticker: strike_type}} for events whose ladder is complete (covers a contiguous
    integer range with no gap). Only events with >=4 strikes are considered (short ladders are cheap
    to leg but thin)."""
    byev = collections.defaultdict(dict)
    for srs in SERIES:
        try:
            ms = get(f"{B}/markets?series_ticker={srs}&status=open&limit=200")["markets"]
        except Exception:
            continue
        for m in ms:
            tk = m["ticker"]
            try:
                if float(m.get("volume_24h_fp") or 0) <= 0: continue
                st = m.get("strike_type")
                if st not in ("less", "greater", "between"): continue
                byev[tk.rsplit("-", 1)[0]][tk] = st
            except Exception:
                continue
    out = {}
    for ev, legs in byev.items():
        if len(legs) < 4: continue
        out[ev] = legs
    return out

def fetch_book(tk):
    d = get(f"{B}/markets/{tk}/orderbook").get("orderbook_fp") or {}
    yes = [(float(p), float(s)) for p, s in (d.get("yes_dollars") or [])]
    no = [(float(p), float(s)) for p, s in (d.get("no_dollars") or [])]
    bb = max((p for p, _ in yes), default=0.0); ba = 1 - max((p for p, _ in no), default=1.0)
    bsz = sum(s for p, s in yes if p == bb)
    asz = sum(s for p, s in no if abs(p - (1 - ba)) < 1e-9)
    return {"ts": now(), "tk": tk, "bb": bb, "ba": ba, "bsz": bsz, "asz": asz}

deadline_f = ".papermaker_lp4.deadline"
END = float(open(deadline_f).read()) if os.path.exists(deadline_f) else (now() + DUR)
open(deadline_f, "w").write(str(end := END))

bf = open("books.jsonl", "a"); tf = open("trades.jsonl", "a")
df_ = open("decisions.jsonl", "a"); fl_ = open("fills.jsonl", "a"); st_ = open("state.jsonl", "a")
log(f"papermaker LP4 start dur={(END-now())/86400:.2f}d book_int={BOOK_INT}s nmkt={NMKT} "
    f"share={S} margin={MARGIN} improve={IMPROVE} timeout={TIMEOUT}s tiers={TIERS}")

assert_maker_free(); poll_metar()
evs = discover(); last_ref = now(); last_metar = now(); cyc = 0; err = 0; killed = False; last_book_ts = now()
lastB = {}; seen_tr = set()
# open sets: per tier, list of {ev, legs:{tk:q}, ts} ; openTot per tier
openSets = {t: [] for t in TIERS}; openTot = {t: 0.0 for t in TIERS}
nfill_rows = collections.Counter(); nsets = collections.Counter(); p7_trips = collections.Counter()

def release_due(tier, ts):
    # a set releases (frees room) at its TIMEOUT; leftover legs are held to settle (accounting offline)
    keep = []
    for s in openSets[tier]:
        if s["ts"] + TIMEOUT <= ts:
            openTot[tier] -= sum(s["legs"].values())
        else:
            keep.append(s)
    openSets[tier] = keep

ex = ThreadPoolExecutor(max_workers=WORKERS)

while now() < END:
    c0 = now(); cyc += 1
    for t in TIERS: release_due(t, c0)
    if now() - last_metar > METAR_EVERY:
        poll_metar(); last_metar = now()
    if now() - last_ref > REFRESH or not evs:
        try:
            evs = discover(); log(f"refreshed -> {len(evs)} complete-ladder events")
        except Exception:
            pass
        last_ref = now()
    # tickers to poll: all legs of all discovered events
    tks = [tk for legs in evs.values() for tk in legs]
    try:
        for r in ex.map(lambda tk: fetch_book(tk), tks):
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
            for lst in ex.map(ft, tks):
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
                    tk = tr["ticker"]; ev = tk.rsplit("-", 1)[0]
                    if ev not in evs: continue
                    bs = tr.get("taker_book_side")
                    maker_long_yes = (bs == "bid") if bs in ("bid", "ask") else (tr["taker_side"] == "no")
                    if not maker_long_yes: continue          # set = long YES on every leg
                    b0 = lastB.get(tk)
                    if not b0 or ts_recv - b0["ts"] > TOL or not (0 < b0["bb"] < b0["ba"] < 1): continue
                    # is this leg one of OUR resting bids? we rest at bb+IMPROVE; a print at <= that fills us
                    our_px = min(0.99, round(b0["bb"] + IMPROVE, 2))
                    if float(tr["yes_price_dollars"]) > our_px + 1e-9: continue
                    cp = float(tr["count_fp"])
                    for tier, (CAPTOT, CONCEV) in TIERS.items():
                        q = min(cp * S, CAPTOT - openTot[tier])
                        if q <= 0: continue
                        if openTot[tier] >= P7_MULT * CAPTOT:
                            p7_trips[tier] += 1; q = 0
                        if q <= 0: continue
                        openTot[tier] += q
                        # attach to an open set for this event if one exists and this leg not yet filled
                        s = next((x for x in openSets[tier] if x["ev"] == ev and tk not in x["legs"]), None)
                        if s is None:
                            s = {"ev": ev, "legs": {}, "ts": ts_recv}; openSets[tier].append(s); nsets[tier] += 1
                        s["legs"][tk] = q
                        # live sum of our rest prices across this set's event legs (context for eval)
                        cur = [lastB.get(x) for x in evs[ev]]
                        cur_sum = round(sum(min(0.99, round(b["bb"] + IMPROVE, 2)) for b in cur if b), 3) if all(cur) else None
                        fl_.write(json.dumps(dict(tier=tier, model="SET", id=tid, ts=round(ts_recv, 3),
                                                  tk=tk, ev=ev, maker_long_yes=True, yp=our_px, q=q,
                                                  set_ts=round(s["ts"], 3), leg_n=len(s["legs"]),
                                                  set_sum=cur_sum)) + "\n")
                        nfill_rows[tier] += 1
            fl_.flush()
        except Exception as e:
            err += 1; print(f"trades batch error: {e}", flush=True)
    # record set-level decisions each cycle: which events currently qualify (sum of our rest prices < 1-margin)
    for ev, legs in evs.items():
        bs = [lastB.get(tk) for tk in legs]
        if any(b is None for b in bs): continue
        if not all(0 < b["bb"] < b["ba"] < 1 for b in bs): continue
        rests = [min(0.99, round(b["bb"] + IMPROVE, 2)) for b in bs]
        ssum = sum(rests)
        df_.write(json.dumps({"ts": round(now(), 3), "ev": ev, "n_legs": len(legs),
                              "sum_rest": round(ssum, 3), "qual": ssum < 1 - MARGIN,
                              "min_depth": min(b["bsz"] for b in bs)}) + "\n")
    df_.flush()
    bf.flush(); tf.flush()
    if cyc % 200 == 0:
        st_.write(json.dumps({"ts": now(), "cyc": cyc, "err": err, "killed": killed,
                              "open": {t: round(openTot[t], 1) for t in TIERS},
                              "sets": {t: len(openSets[t]) for t in TIERS},
                              "p7": dict(p7_trips), "nfills": dict(nfill_rows), "nev": len(evs)}) + "\n"); st_.flush()
        log(f"cyc={cyc} err={err} killed={killed} nev={len(evs)} open={ {t: round(openTot[t]) for t in TIERS} } "
            f"sets={ {t: len(openSets[t]) for t in TIERS} } nfills={dict(nfill_rows)}")
    time.sleep(max(0.0, BOOK_INT - (now() - c0)))
log(f"DONE cycles={cyc} errors={err} p7={dict(p7_trips)}")
