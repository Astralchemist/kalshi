# Kalshi holdout READY TO SCORE (2026-11-13 06:20 UTC)

Recorders (rec3 xsec): inactive inactive  (want: inactive inactive)
Rows: 5668587 books, 124692 trades

To do, in order:
1. Write studies/02-yes-side/ADDENDUM_holdout_window.md: score PREREGISTERED_yes_side.md on the holdout only (ts >= T0+4d), P2 blocks from T0+4d, thresholds unchanged.
2. Make prereg_eval_holdout.py (window changes only), sha256 the prereg, addendum and script into studies/02-yes-side/prereg.sha256.
3. Run it ONCE; save to docs/raw-outputs/. Failing rule = dropped, not tuned.
