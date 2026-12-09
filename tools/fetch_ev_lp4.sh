#!/usr/bin/env bash
# Nightly settle fetch for LP4 (run by ops/kalshi5-ev.timer). Appends into data/lp4/evALL.jsonl.
set -u
cd "$(dirname "$0")/.." || exit 1
D1=$(date -u -d "2 days ago" +%y%b%d); D1=${D1^^}
D2=$(date -u -d "1 days ago" +%y%b%d); D2=${D2^^}
TODAY=$(date -u +%y%b%d); TODAY=${TODAY^^}
echo "[fetch_ev_lp4] $(date -u +'%Y-%m-%d %H:%M:%SZ') fetching D1=$D1 D2=$D2 TODAY=$TODAY"
mkdir -p data/lp4
python3 -I tools/fetch_ev3.py "$D1" "$D2" "$TODAY" >> docs/raw-outputs/fetch_ev_lp4.log 2>&1
python3 - <<'EOF'
import json, os
have = set()
p_all = "data/lp4/evALL.jsonl"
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
print(f"ev_lp4: +{n} rows -> {p_all} (total {len(have)} tickers)")
EOF
