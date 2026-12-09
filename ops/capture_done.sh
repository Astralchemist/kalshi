#!/bin/sh
# One-shot 2026-11-13: flag that the 7-day capture is finished and the holdout is ready to score. Counts only, no markout.
cd ~/kalshi/data/s2-yes-side || exit 1
R=$(systemctl --user is-active kalshi2-rec3 kalshi2-xsec | paste -sd' ')
{
echo "# Kalshi holdout READY TO SCORE ($(date -u '+%F %H:%M UTC'))"
echo
echo "Recorders (rec3 xsec): $R  (want: inactive inactive)"
echo "Rows: $(wc -l < books.jsonl) books, $(wc -l < trades.jsonl) trades"
echo
echo "To do, in order:"
echo "1. Write studies/02-yes-side/ADDENDUM_holdout_window.md: score PREREGISTERED_yes_side.md on the holdout only (ts >= T0+4d), P2 blocks from T0+4d, thresholds unchanged."
echo "2. Make prereg_eval_holdout.py (window changes only), sha256 the prereg, addendum and script into studies/02-yes-side/prereg.sha256."
echo "3. Run it ONCE; save to docs/raw-outputs/. Failing rule = dropped, not tuned."
} > ~/kalshi/READY_TO_SCORE.md
sed -i '0,/^## Running workflows/s//**ACTION: Kalshi holdout ready to score, see ~\/kalshi\/READY_TO_SCORE.md**\n\n## Running workflows/' ~/WORK-INDEX.md
