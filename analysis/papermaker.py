# papermaker.py — LP1 live-paper three-tier engine (STUDY PRE-REGistered 2026-11-27, studies/05-live-paper/)
# Zero-money: reads ONLY public unauthenticated Kalshi REST v2 endpoints (same family as rec3.py),
# records decision/fill tapes into data/lp1/, enforces frozen gate & per-(tier,model) caps.
# NO halts. All accounting recomputable offline from tapes; state.jsonl enables restart-replay.
# Frozen numerics: s=0.10 | H=300s release | chase: mom60 > +0.5c toward taker | thin: hit-side
# depth share < 0.3 | book age tol 30s | two-sided only | dedup trade ids | block prints excluded.
# Live gate anchoring note (frozen pre-launch): momentum anchor uses prevB snapshot refreshed
# when >=55s stale (~55-65s lookback); exit/settle accounting is recomputed OFFLINE from tapes
# at exact frozen tolerances. The live-anchor approximation is part of engine reality under test.
import json, os, sys, time, urllib.request, datetime as dt, heapq, collections
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "kalshi-research-papermaker-LP1/0.1"}
B = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = ("KXHIGHNY","KXHIGHLAX","KXHIGHMIA","KXHIGHCHI","KXHIGHTDAL","KXHIGHTBOS","KXHIGHAUS","KXHIGHTATL")
DUR = int(sys.argv[1]) if len(sys.argv) > 1 else int((dt.datetime(2027,1,4,12,23,tzinfo=dt.timezone.utc)
                                                     - dt.datetime.now(dt.timezone.utc)).total_seconds())
BOOK_INT = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
NMKT = int(sys.argv[3]) if len(sys.argv) > 3 else 10
WORKERS = int(sys.argv[4]) if len(sys.argv) > 4 else 5
TRADE_EVERY = 8; REFRESH = 1800
S = 0.10; H = 300; TOL = 30.0; CHASE_C = 0.5; THIN_V = 0.3
TIERS = {"T600": (80, 10), "T1000": (400, 40), "T2500": (1000, 80)}   # (CAP_TOT, CONC_EV)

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

# --- A2 (2026-11-28, telemetry-only): boundary-strike / +1F-wedge tags. Additive fill
# fields; NO gate/cap/fill-model/P&L change. finding-8: settled=obs-max+1F is MODAL (52.5%),
# KXHIGH resolves strictly-greater -> integer-adjacent strikes are mispriced by a market that
# assumes a symmetric residual. wedge_side = sign of d(payoff)/d(settlement) for THIS fill:
#   +1 = position GAINS if settlement ratchets +1F vs the strike-implied level (we are on the
#       collecting side of the wedge), -1 = position PAYS for it, 0 = not boundary-adjacent.
def strike_tags(tk):
    try:
        suffix = tk.rsplit("-", 1)[1]
        kind = suffix[0]                      # 'B' (below) or 'T' (above)
        strike = float(suffix[1:])
    except Exception:
        return 0.0, 1.0, False, 0
    dist = abs(strike - round(strike))
    is_boundary = dist < 0.26                 # within a quarter-degree of an integer
    # payoff as a function of settled EV 'e' for a maker fill at yes-price yp:
    #   isy True  -> maker SOLD YES (long NO): payoff_no(e) = 1 if e <= strike else 0  (B: 'greater than' resolves YES when e>strike)
    #   isy False -> maker BOUGHT YES (long YES): payoff_yes(e) = 1 if e > strike else 0
    # d(payoff)/d(e) at e=strike: a +1F ratchet (e rising) FLIPS a B-strike from NO-wins to YES-wins.
    #   long NO (isy True)  on B: e rising HURTS  -> wedge_side -1
    #   long YES(isy False) on B: e rising HELPS  -> wedge_side +1
    #   T-strike ('above N' resolves YES when e > N is the SAME 'greater than' semantics here;
    #   KXHIGH T/B both use strictly-greater on the numeric) -> same sign as B for the ratchet.
    wedge = (-1 if isy else +1) if is_boundary else 0
    return strike, dist, is_boundary, wedge

deadline_f = ".papermaker.deadline"
END = float(open(deadline_f).read()) if os.path.exists(deadline_f) else (now() + DUR)
open(deadline_f, "w").write(str(END))

bf = open("books.jsonl", "a"); tf = open("trades.jsonl", "a")
df_ = open("decisions.jsonl", "a"); fl_ = open("fills.jsonl", "a"); st_ = open("state.jsonl", "a")
log(f"papermaker LP1 start dur={(END-now())/86400:.2f}d book_int={BOOK_INT}s nmkt={NMKT} "
    f"workers={WORKERS} share={S} H={H}s tol={TOL}s tiers={TIERS}")

sel = pick(NMKT); last_ref = now(); cyc = 0; err = 0
lastB = {}; prevB = {}
seen_tr = set()
if os.path.exists("trades.jsonl"):
    for l in open("trades.jsonl"):
        try: seen_tr.add(json.loads(l)["id"])
        except Exception: pass
log(f"resume: seen_trades={len(seen_tr)}")

# Independent ledgers per (tier, model)
K2 = [(t, m) for t in TIERS for m in ("SWEEP", "PROPT")]
openQ = {k: [] for k in K2}; openTot = {k: 0.0 for k in K2}; openEv = {k: {} for k in K2}
nfill_rows = collections.Counter()
if os.path.exists("fills.jsonl"):
    cutoff = now() - 36 * 3600
    for l in open("fills.jsonl"):
        try: f = json.loads(l)
        except Exception: continue
        if f.get("model") not in ("SWEEP", "PROPT") or f["ts"] < cutoff or f["ts"] + H <= now():
            continue
        k = (f["tier"], f["model"])
        heapq.heappush(openQ[k], [f["ts"] + H, f["ev"], f["q"]])
        openTot[k] += f["q"]; openEv[k][f["ev"]] = openEv[k].get(f["ev"], 0) + f["q"]
log("resume open positions: " +
    ", ".join(f"{t}/{m}: tot={round(openTot[(t,m)])} nEv={len(openEv[(t,m)])}" for t, m in K2))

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
    for k in K2:                      # clock-driven releases each cycle, print-independent
        release_due(k, c0)
    if now() - last_ref > REFRESH:
        try:
            new = pick(NMKT)
            if new:
                sel = new; log(f"refreshed -> {len(sel)} markets")
        except Exception:
            pass
        last_ref = now()
    try:
        for r in ex.map(lambda tk: fetch_book(tk), sel):
            lastB[r["tk"]] = r                   # decisions use strictly this pre-trade snapshot
            prevB.setdefault(r["tk"], r)
            if r["ts"] - prevB[r["tk"]]["ts"] >= 55:
                prevB[r["tk"]] = r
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
                    _strike, _dist, _isb, _wedge = strike_tags(tk)   # A2 telemetry tags
                    for tier, (CAPTOT, CONCEV) in TIERS.items():
                        want = {"SWEEP": cp * S, "PROPT": min(depth_at_best * S, cp)}
                        taken_any = False
                        for model, w in want.items():
                            k = (tier, model)
                            release_due(k, ts_recv)
                            q = min(w, CAPTOT - openTot[k], CONCEV - openEv[k].get(ev, 0))
                            if q <= 0: continue
                            heapq.heappush(openQ[k], [ts_recv + H, ev, q])
                            openTot[k] += q
                            openEv[k][ev] = openEv[k].get(ev, 0) + q
                            fl_.write(json.dumps(dict(tier=tier, model=model, id=tid,
                                                      ts=round(ts_recv, 3), tk=tk, ev=ev,
                                                      isy=isy, yp=yp,
                                                      q=q, rel=round(ts_recv + H, 3),
                                                      strike=_strike, dist_to_int=_dist,
                                                      is_boundary=_isb, wedge_side=_wedge)) + "\n")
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
        st_.write(json.dumps({"ts": now(), "cyc": cyc, "err": err,
                              "open": {f"{t}/{m}": round(openTot[(t, m)], 1) for t, m in K2},
                              "nEv": {f"{t}/{m}": len(openEv[(t, m)]) for t, m in K2},
                              "nfills": dict(nfill_rows)}) + "\n"); st_.flush()
        log(f"cyc={cyc} err={err} open=" +
            str({t: {m: round(openTot[(t, m)]) for m in ('SWEEP', 'PROPT')} for t in TIERS}) +
            f" nfills={dict(nfill_rows)}")
    time.sleep(max(0.0, BOOK_INT - (now() - c0)))
log(f"DONE cycles={cyc} errors={err}")
