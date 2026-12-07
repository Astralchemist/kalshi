#!/bin/sh
# One-shot health summary for the LP4 capture.
cd ~/kalshi/data/lp4 || exit 1
systemctl --user is-active kalshi5-paper | sed 's/^/unit paper = /'
[ -f .papermaker_lp4.deadline ] && python3 -c "import time;d=float(open('.papermaker_lp4.deadline').read());print('remaining: %.2fh'%max(0,(d-time.time())/3600))"
wc -l books.jsonl trades.jsonl decisions.jsonl fills.jsonl 2>/dev/null
du -sh . | sed 's/^/data size: /'
echo '--- paper.log tail'; tail -3 paper.log
