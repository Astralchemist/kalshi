#!/bin/sh
# One-shot health summary for the Kalshi capture.
cd ~/kalshi/data/s2-yes-side || exit 1
systemctl --user is-active kalshi2-rec3 kalshi2-xsec | paste -sd' ' | sed 's/^/units: rec3 xsec = /'
for n in rec3 xsec; do [ -f .$n.deadline ] && python3 -c "import time;d=float(open('.$n.deadline').read());print('$n remaining: %.2fh'%max(0,(d-time.time())/3600))"; done
wc -l books.jsonl trades.jsonl xsec.jsonl 2>/dev/null
du -sh . | sed 's/^/data size: /'
echo '--- rec3.log tail'; tail -3 rec3.log
echo '--- xsec.log tail'; tail -2 xsec.log
