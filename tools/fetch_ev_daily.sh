#!/usr/bin/env bash
# Nightly settle fetch for LP1 (run by ops/kalshiP-ev.timer). Pulls the previous two UTC
# calendar days' KXHIGH events per series (settlement lands next morning) and appends any
# NEW market rows to ~/kalshi/data/lp1/evALL.jsonl. Idempotent, append-only, dedupes on ticker.
set -u
cd "$(dirname "$0")/.." || exit 1
# FIX 2026-11-28: event tickers are UPPER-CASE (26NOV27); `date +%b` yields title case (Nov).
# Uppercase the day-codes before use. (Bug found via fetch_ev_daily.log: first nightly run
# fetched "KXHIGHNY-26Nov27" -> NO MARKETS for all 24 events, so zero lots realized.)
D1=$(date -u -d "2 days ago" +%y%b%d); D1=${D1^^}
D2=$(date -u -d "1 days ago" +%y%b%d); D2=${D2^^}
TODAY=$(date -u +%y%b%d); TODAY=${TODAY^^}
echo "[fetch_ev_daily] $(date -u +'%Y-%m-%d %H:%M:%SZ') fetching D1=$D1 D2=$D2 TODAY=$TODAY"
mkdir -p data/lp1
python3 -I tools/fetch_ev3.py "$D1" "$D2" "$TODAY" >> docs/raw-outputs/fetch_ev_daily.log 2>&1
# fetch_ev3.py writes to forecast/gapstudy/ev3.jsonl; mirror into data/lp1/evALL.jsonl w/ dedup
python3 - <<'EOF'
import json, os
have = set()
p_all = "data/lp1/evALL.jsonl"
if os.path.exists(p_all):
    for l in open(p_all):
        try: have.add(json.loads(l)["ticker"])
        except Exception: pass
n = 0
if os.path.exists("forecast/gapstudy/ev3.jsonl"):
    with open(p_all, "a") as out:
        for l in open("forecast/gapstudy/ev3.jsonl"):
            try: r = json.loads(l)
            except Exception: continue
            if r["ticker"] in have or not str(r.get("result", "")):
                continue
            have.add(r["ticker"]); out.write(l); n += 1
print(f"ev_daily: +{n} rows -> {p_all} (total {len(have)} tickers)")
EOF