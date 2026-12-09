# ADDENDUM: score PREREGISTERED_yes_side.md on the sealed holdout only

Written 2026-11-13, after the 7-day capture ended (recorders exited cleanly at 06:09:52 / 06:10:11 UTC) and **before**
any markout or outcome was computed on the holdout. Hashed with `PREREGISTERED_yes_side.md` and
`prereg_eval_holdout.py` in `studies/02-yes-side/prereg.sha256` before the run.

## Why an addendum
`PREREGISTERED_yes_side.md` was written for a fresh 72h capture scored whole. The capture actually ran 7 days, under
`CAPTURE_7D_SPLIT.md` (frozen and hashed 2026-11-06 before any data): the first 4 days are DISCOVERY and have been
explored (`docs/raw-outputs/discovery_markout_1108_1244.txt`, `bucket_sum_1108_1314.txt`), and the rest is the HOLDOUT,
sealed until now. Scoring all 7 days would score data that has already been seen. This addendum only applies the split.

## Changes (window only)
- T0 = first book timestamp in `data/s2-yes-side/books.jsonl` = 2026-11-06 06:09:53 UTC (unchanged definition).
- HOLD = T0 + 4 × 86400 = 2026-11-10 06:09:53 UTC.
- **Scored trades:** only trades with ts ≥ HOLD (was ts ≥ T0).
- **P2 blocks:** the three 24h blocks start at HOLD (block k = [HOLD + k·86400, HOLD + (k+1)·86400)). This is the
  same "three 24h blocks" as the original. The holdout is exactly 72h, so it covers the original design.
- Books are still read in full for the mid lookup (nearest snapshot within 30s), so the measurement is identical.

## Not changed
P1–P4 thresholds (n ≥ 2,000, CI upper < 0.50¢, ≥ 2 of 3 blocks < 0.50¢ with n ≥ 300, NO−YES lower bound > 0, mid
0.35–0.65 n ≥ 300 and mean < 0.50¢), the measurement, the 10,000-resample event-cluster bootstrap, seed 20261106, and the
verdict rule (all four must pass for CONFIRMED). Run once. A failing rule is dropped, not tuned.

## Provenance note (from DATA_VALIDATION.md V9)
The original prereg said it was hashed in `studies/02-yes-side/prereg.sha256`, but that file was never created. Instead,
`PREREGISTERED_yes_side.md` and `prereg_eval.py` were recorded in git commit `d4c37f3` on 2026-11-08, before the holdout
started (11-10 06:09). On 2026-11-13 both are byte-identical to that commit (`git diff d4c37f3 -- studies/02-yes-side/` is empty).
