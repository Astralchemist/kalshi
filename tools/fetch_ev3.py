# Fetch settled per-market results for the data/s4-maker-switch event window (public, unauthenticated, read-only;
# post-scoring lane - Study 4 already scored once on 2026-11-27). Writes ONE line per MARKET to
# forecast/gapstudy/ev3.jsonl: {"ticker", "result" ("yes"/"no"), "expiration_value", "event",
# "floor_strike"(opt), "cap_strike"(opt), "strike_type"(opt), "fetched_ts"}.
# Events covered: all KXHIGH* dailies 2026-11-20 .. 2026-11-26 (the scored capture's trading dates;
# their settlement lands next morning). Rerun-safe: skips events already present.
import json, time, urllib.request, datetime as dt, os, sys

B="https://api.elections.kalshi.com/trade-api/v2"
SERIES=["KXHIGHNY","KXHIGHLAX","KXHIGHMIA","KXHIGHCHI","KXHIGHTDAL","KXHIGHTBOS","KXHIGHAUS","KXHIGHTATL"]
DAYS=sys.argv[1:] if len(sys.argv)>1 else [f"26NOV{d}" for d in range(20,27)]
OUT=os.path.expanduser("~/kalshi/forecast/gapstudy/ev3.jsonl")
os.makedirs(os.path.dirname(OUT),exist_ok=True)
have=set()
if os.path.exists(OUT):
    for l in open(OUT):
        try:
            d=json.loads(l)
            if str(d.get("result","")) not in ("", "None"):   # only count resolved as done
                have.add(d["event"])
        except Exception: pass
print(f"=== fetch_ev3 | {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} | days={DAYS} | already-have {len(have)} RESOLVED events ===",flush=True)
todo=[f"{s}-{d}" for d in DAYS for s in SERIES if f"{s}-{d}" not in have]
print(f"to fetch: {len(todo)} events",flush=True)
out=open(OUT,"a"); nmk=0; fail=0
for ev in todo:
    try:
        u=f"{B}/markets?event_ticker={ev}&limit=100"
        req=urllib.request.Request(u,headers={"User-Agent":"kalshi-research-ev3/0.1"})
        with urllib.request.urlopen(req,timeout=30) as r:
            ms=json.load(r).get("markets",[])
        if not ms:
            print(f"  {ev}: NO MARKETS (not yet archived?)",flush=True); fail+=1
            time.sleep(0.3); continue
        for m in ms:
            out.write(json.dumps(dict(ticker=m["ticker"], result=str(m.get("result","")).lower(),
                expiration_value=m.get("expiration_value"), event=ev,
                floor_strike=m.get("floor_strike"), cap_strike=m.get("cap_strike"),
                strike_type=m.get("strike_type"),
                fetched_ts=f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}"))+"\n")
            nmk+=1
        evs=set(str(m.get("expiration_value")) for m in ms)
        print(f"  {ev}: {len(ms)} markets, EV={sorted(evs)[:2]}",flush=True)
    except Exception as e:
        print(f"  {ev}: FAIL {e}",flush=True); fail+=1
    time.sleep(0.4)
out.close()
print(f"DONE: {nmk} market rows -> {OUT}; failed/unarchived events: {fail}")
