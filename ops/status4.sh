#!/bin/sh
# One-shot health summary for the LP3 capture.
cd ~/kalshi/data/lp3 || exit 1
systemctl --user is-active kalshi4-paper kalshi4-obs | paste -sd' ' | sed 's/^/units: paper obs = /'
for n in paper obs; do [ -f .$n.deadline ] && python3 -c "import time;d=float(open('.$n.deadline').read());print('$n remaining: %.2fh'%max(0,(d-time.time())/3600))"; done
wc -l books.jsonl trades.jsonl decisions.jsonl fills.jsonl obs_metar.jsonl 2>/dev/null
du -sh . | sed 's/^/data size: /'
echo '--- paper.log tail'; tail -3 paper.log
echo '--- obs.log tail'; tail -2 obs.log
