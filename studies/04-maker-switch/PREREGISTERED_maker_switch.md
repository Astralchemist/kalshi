# PRE-REGISTERED: Study 4, maker quoting switch

Status: **FROZEN 2026-11-20 12:26 UTC**, before `data/s4-maker-switch/books.jsonl` existed. This file, `prereg_eval_s4.py` and `CAPTURE_DATA3.md` are hashed in
`studies/04-maker-switch/prereg.sha256`. Do not edit any of them. If a criterion fails, the rule is rejected. Do not tune it and do not
re-run it with changed thresholds.

## Where the hypothesis came from (already-seen data, NOT evidence)
- `analysis/confluence_explore.py` with `PRE=1` on data/s2-yes-side (run 17, exploratory, after the Study 2 holdout was spent).
  Of 1,382 cells, the clearest single-factor signals were taker momentum and book imbalance:
  - fading +0.73¢ [0.48, 1.01] and chasing −0.55¢ [−1.21, 0.08]
  - taker hits thick side +0.69¢ [0.51, 0.85] and hits thin side −0.29¢ [−0.68, 0.05]
- Switching quotes off when the taker chases or hits the thin side gave DISC +0.67¢, HOLD +0.72¢, keeping 44% of
  trades. The rule was picked after looking at both halves, so that HOLD figure is **not** independent.
- Likely mechanism (untested): chasing takers react to live station observations, which no earlier study recorded.

## Rule under test
A maker who rests quotes **only when the incoming taker is neither chasing nor hitting the thin side** earns a
positive 300s maker P&L. Concretely, a trade is **ON** (the maker would have been quoting) unless either:
- **chasing:** the pre-trade mid moved more than 0.5¢ in the taker's direction over the previous 60s (books strictly
  before the trade); or
- **thin:** less than 30% of top-of-book depth sits on the side the taker hits (pre-trade book).
Trades with no book 60s earlier count as not chasing.

## Data (fresh, unseen)
`~/kalshi/data/s4-maker-switch`, recorded by the hash-checked recorders with unchanged parameters, per `CAPTURE_DATA3.md`. All of
data/s4-maker-switch is test data. Nothing computes markout or maker P&L on data/s4-maker-switch until the capture ends and this file is scored.

## Measurement (identical to confluence_explore.py, PRE=1)
- Mid = (bb+ba)/2 from the nearest book within 30s; two-sided books only (0 < bb < ba < 1).
- Features use the last book strictly **before** the trade. The 300s mid uses the nearest book at or after t+300s.
- Maker P&L (cents/contract, + = maker wins): taker bought YES at yp gives (yp − mid300)×100; taker bought NO gives
  (mid300 − yp)×100. One observation per trade (unweighted), gross of fees (maker fee is 0 for these series, checked via
  the Kalshi API, fee_type=quadratic, 2026-11-20).
- Event = ticker without its last leg (city-date). 95% CIs are event-cluster bootstrap, 10,000 resamples, seed 20261120.

## Pass criteria (ALL must pass for CONFIRMED)
- **P1 Primary:** ON-trade mean maker P&L at 300s with n ≥ 5,000 trades, ≥ 30 events, and the cluster-bootstrap 95%
  lower bound > 0.
- **P2 The switch matters:** mean(ON) − mean(OFF) with a joint cluster-bootstrap 95% lower bound > 0.
- **P3 Repeatability:** split from T0 into seven 24h blocks; among blocks with ≥ 500 ON trades (at least 5 must
  qualify), at least 5 have ON mean > 0.
- **P4 Not just wide spreads:** ON trades in 1¢-spread books have mean > 0 with n ≥ 1,000.

CONFIRMED only if P1 to P4 all pass. Otherwise REJECTED.

## Reported but not judged
ON contract-weighted mean; OFF mean; ON by city, 3h UTC band, mid band and spread. None of these is a new hypothesis.

## Known limits, stated in advance
- Mark-to-mid at 300s is not realised P&L. It assumes we would have been the one filled at that price and could exit
  at mid. A CONFIRMED verdict justifies a small live test, not capital.
- The switch needs quotes pulled before the taker arrives. Latency is not measured here.

## Self-test (mechanics only)
`python3 studies/04-maker-switch/prereg_eval_s4.py ~/kalshi/data/s2-yes-side --selftest` ran on 2026-11-20 (seen data; the rule came from it,
so passing there means nothing). ON 44%, P1 +0.69¢ [0.59, 0.80], P2 +0.97¢, P3 7/7 blocks > 0, P4 +0.34¢.
