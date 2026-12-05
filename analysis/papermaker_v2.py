# papermaker_v2.py — LP2 two-window edge study (STUDY PRE-REGISTERED A4, studies/05-live-paper/).
# Window A = CROSS-FAST (exit at H_exit by crossing, taker fee + half-spread), Window B = SETTLE.
# FRESH tapes in data/lp2/. Nothing inherited from LP1. Same frozen gate/hygiene as LP1.
# Usage: python3 -I papermaker_v2.py <WINDOW A|B> <DUR_s> [BOOK_INT] [NMKT] [WORKERS]
#   WINDOW A -> CROSS ledgers for H_exit in {30,60,120}; WINDOW B -> SETTLE ledger (hold to settle).
# P7 max-open-lots hard stop + data-staleness kill-switch live here (enclosure primitives, always on).
import json, os, sys, time, urllib.request, datetime as dt, heapq, collections, math
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "kalshi-research-papermaker-LP2/0.1"}
B = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = ("KXHIGHNY","KXHIGHLAX","KXHIGHMIA","KXHIGHCHI","KXHIGHTDAL","KXHIGHTBOS","KXHIGHAUS","KXHIGHTATL")
WINDOW = (sys.argv[1] if len(sys.argv) > 1 else "A").upper()
DUR = int(sys.argv[2]) if len(sys.argv) > 2 else 7*86400
BOOK_INT = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
NMKT = int(sys.argv[4]) if len(sys.argv) > 4 else 10
WORKERS = int(sys.argv[5]) if len(sys.argv) > 5 else 5
TRADE_EVERY = 8; REFRESH = 1800
S = 0.10; H = 300; TOL = 30.0; CHASE_C = 0.5; THIN_V = 0.3
H_EXITS = (30, 60, 120)                       # Window A sub-arms (primary = 30)
STALE_KILL_S = 180.0                          # kill-switch: no fresh book for this long -> stop admitting
P7_MULT = 3                                   # max-open-lots hard stop = P7_MULT * CAP_TOT
# Window A caps shrunk to fast turnover, same ~2.9x safety; Window B reuses LP1 SETTLE caps.
if WINDOW == "A":
    TIERS = {"T100": (4, 1), "T600": (25, 3), "T1000": (120, 12), "T2500": (300, 30)}
    MODELS = tuple(f"CROSS{h}" for h in H_EXITS)
else:
    TIERS = {"T100": (40, 4), "T600": (80, 10), "T1000": (400, 40), "T2500": (1000, 80)}
    MODELS = ("SETTLE",)

def now(): return time.time()
def log(m): print(f"[{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M:%S}] {m}", flush=True)

def get(u, tries=3):
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20))
        except Exception:
            if i == tries - 1: raise
            time.sleep(1.0 * (i + 1))

def pick(n):
    out = []
    for srs in SERIES:
        try:
            ms = get(f"{B}/markets?series_ticker={srs}&status=open&limit=80")["markets"]
        except Exception:
            continue
        for m in ms:
            try:
                yb = 1 - float(m["no_ask_dollars"]); ya = 1 - float(m["no_bid_dollars"])
                v = float(m.get("volume_24h_fp") or 0)
            except Exception:
                continue
            if ya > yb and v > 0:
                out.append((v, m["ticker"], (yb + ya) / 2))
    out.sort(reverse=True)
    sel = []; seen = set()
    for r in out[:max(n - 3, 1)] + [x for x in sorted(out, key=lambda r: abs(r[2] - 0.5))][:3]:
        if r[1] not in seen:
            seen.add(r[1]); sel.append(r[1])
    return sel[:n]

def fetch_book(tk):
    d = get(f"{B}/markets/{tk}/orderbook").get("orderbook_fp") or {}
    yes = [(float(p), float(s)) for p, s in (d.get("yes_dollars") or [])]
    no = [(float(p), float(s)) for p, s in (d.get("no_dollars") or [])]
    bb = max((p for p, _ in yes), default=0.0); ba = 1 - max((p for p, _ in no), default=1.0)
    bsz = sum(s for p, s in yes if p == bb)
    asz = sum(s for p, s in no if abs(p - (1 - ba)) < 1e-9)
    return {"ts": now(), "tk": tk, "bb": bb, "ba": ba, "bsz": bsz, "asz": asz}

def taker_fee(q, px):                          # same formula as paper_quote_sim.py:101
    return math.ceil(0.07 * q * px * (1.0 - px) * 10000) / 10000.0

def strike_tags(tk):
    try:
        suffix = tk.rsplit("-", 1)[1]; kind = suffix[0]; strike = float(suffix[1:])
    except Exception:
        return 0.0, 1.0, False, 0
    dist = abs(strike - round(strike)); is_boundary = dist < 0.26
    wedge = 0  # filled in by caller (needs isy)
    return strike, dist, is_boundary, wedge

deadline_f = ".papermaker_v2.deadline"
END = float(open(deadline_f).read()) if os.path.exists(deadline_f) else (now() + DUR)
open(deadline_f, "w").write(str(END))

bf = open("books.jsonl", "a"); tf = open("trades.jsonl", "a")
df_ = open("decisions.jsonl", "a"); fl_ = open("fills.jsonl", "a"); st_ = open("state.jsonl", "a")
xf_ = open("exits.jsonl", "a") if WINDOW == "A" else None
log(f"papermaker_v2 LP2 WINDOW={WINDOW} start dur={(END-now())/86400:.2f}d book_int={BOOK_INT}s "
    f"nmkt={NMKT} workers={WORKERS} share={S} H={H}s tol={TOL}s tiers={TIERS} models={MODELS}")

sel = pick(NMKT); last_ref = now(); cyc = 0; err = 0; killed = False; last_book_ts = now()
lastB = {}; prevB = {}; seen_tr = set()
if os.path.exists("trades.jsonl"):
    for l in open("trades.jsonl"):
        try: seen_tr.add(json.loads(l)["id"])
        except Exception: pass
log(f"resume: seen_trades={len(seen_tr)}")

K2 = [(t, m) for t in TIERS for m in MODELS]
openQ = {k: [] for k in K2}; openTot = {k: 0.0 for k in K2}; openEv = {k: {} for k in K2}
nfill_rows = collections.Counter(); p7_trips = collections.Counter()
# resume: replay fills tail to rebuild open ledgers (Window A also needs exit schedule)
if os.path.exists("fills.jsonl"):
    cutoff = now() - 36 * 3600
    for l in open("fills.jsonl"):
        try: f = json.loads(l)
        except Exception: continue
        if f.get("model") not in MODELS or f["ts"] < cutoff: continue
        k = (f["tier"], f["model"])
        rel = f.get("rel", f["ts"] + H)
        if rel <= now(): continue
        heapq.heappush(openQ[k], [rel, f["ev"], f["q"]])
        openTot[k] += f["q"]; openEv[k][f["ev"]] = openEv[k].get(f["ev"], 0) + f["q"]
log("resume open: " + ", ".join(f"{t}/{m}: tot={round(openTot[(t,m)])}" for t, m in K2))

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
    for k in K2:
        release_due(k, c0)
    if now() - last_ref > REFRESH:
        try:
            new = pick(NMKT)
            if new: sel = new; log(f"refreshed -> {len(sel)} markets")
        except Exception: pass
        last_ref = now()
    try:
        for r in ex.map(lambda tk: fetch_book(tk), sel):
            lastB[r["tk"]] = r; last_book_ts = r["ts"]
            prevB.setdefault(r["tk"], r)
            if r["ts"] - prevB[r["tk"]]["ts"] >= 55: prevB[r["tk"]] = r
            bf.write(json.dumps(r) + "\n")
    except Exception as e:
        err += 1; print(f"books batch error: {e}", flush=True)
    # kill-switch: stale book feed -> stop admitting until fresh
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
                        bp = prevB.get(tk); m_now = (b0["bb"] + b0["ba"]) / 2
                        m_prev = ((bp["bb"] + bp["ba"]) / 2) if (bp and b0["ts"] - bp["ts"] >= 40) else None
                        mom = ((m_now - m_prev) * 100 * (1 if isy else -1)) if m_prev is not None else None
                        tot = b0["bsz"] + b0["asz"]
                        hit_share = (b0["asz"] / tot) if isy else (b0["bsz"] / tot)
                        chasing = mom is not None and mom > CHASE_C
                        thin = hit_share < THIN_V
                        ON = not (chasing or thin)
                        dec.update(mom=round(mom, 3) if mom is not None else None,
                                   hit_share=round(hit_share, 3), ON=ON,
                                   chasing=bool(chasing), thin=bool(thin))
                    df_.write(json.dumps(dec) + "\n"); df_.flush()
                    if not ON: continue
                    ev = tk.rsplit("-", 1)[0]
                    depth_at_best = (b0["asz"]) if isy else (b0["bsz"])
                    strike, dist, isb, _ = strike_tags(tk)
                    wedge = (-1 if isy else +1) if isb else 0
                    for tier, (CAPTOT, CONCEV) in TIERS.items():
                        # Window A: every CROSS arm enters the same q (same print, PROPT depth cap);
                        # Window B: single SETTLE entry. Keys must match MODELS.
                        wq = min(depth_at_best * S, cp)
                        want = {m: wq for m in MODELS}
                        taken_any = False
                        for model, w in want.items():
                            k = (tier, model)
                            release_due(k, ts_recv)
                            q = min(w, CAPTOT - openTot[k], CONCEV - openEv[k].get(ev, 0))
                            # P7 max-open-lots hard stop (per tier, across models)
                            tier_open = sum(openTot[(tier, mm)] for mm in MODELS)
                            if q > 0 and tier_open >= P7_MULT * CAPTOT:
                                p7_trips[tier] += 1; q = 0
                            if q <= 0: continue
                            # Window A: schedule CROSS exit; Window B: hold to settle (H)
                            if WINDOW == "A":
                                h_exit = int(model.replace("CROSS", "")); rel = ts_recv + h_exit
                            else:
                                rel = ts_recv + H
                            heapq.heappush(openQ[k], [rel, ev, q])
                            openTot[k] += q; openEv[k][ev] = openEv[k].get(ev, 0) + q
                            fl_.write(json.dumps(dict(tier=tier, model=model, id=tid,
                                                      ts=round(ts_recv, 3), tk=tk, ev=ev,
                                                      isy=isy, yp=yp, q=q, rel=round(rel, 3),
                                                      strike=strike, dist_to_int=dist,
                                                      is_boundary=isb, wedge_side=wedge)) + "\n")
                            nfill_rows[f"{tier}/{model}"] += 1; taken_any = True
                        if not taken_any:
                            fl_.write(json.dumps(dict(tier=tier, model="MISS", id=tid,
                                                      ts=round(ts_recv, 3), tk=tk, ev=ev,
                                                      isy=isy, yp=yp, q=0)) + "\n")
            fl_.flush()
        except Exception as e:
            err += 1; print(f"trades batch error: {e}", flush=True)
    bf.flush(); tf.flush()
    if cyc % 200 == 0:
        st_.write(json.dumps({"ts": now(), "cyc": cyc, "err": err, "killed": killed,
                              "open": {f"{t}/{m}": round(openTot[(t, m)], 1) for t, m in K2},
                              "p7": dict(p7_trips), "nfills": dict(nfill_rows)}) + "\n"); st_.flush()
        log(f"cyc={cyc} err={err} killed={killed} p7={dict(p7_trips)} nfills={dict(nfill_rows)}")
    time.sleep(max(0.0, BOOK_INT - (now() - c0)))
log(f"DONE cycles={cyc} errors={err} p7={dict(p7_trips)}")
