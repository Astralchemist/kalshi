# PRE-REGISTERED LP4: Ladder-Sum Set Study (direction-agnostic, live-paper, zero money)
# STUDY ID: LP4 | implements the ladder-sum design (studies/08-lp4-ladder/DESIGN_ladder_sum.md). FROZEN before launch.

**This file, `papermaker_lp4.py`, `prereg_eval_lp4.py`, and the deploy units are hash-frozen in
`studies/08-lp4-ladder/preregLP4.sha256` BEFORE the service starts. No mid-study numeric edits; additive dated
amendments only. Default on any failed criterion: NO REAL CAPITAL.**

## Why this study exists
LP1/LP2 lost trading the liquid mid: the maker edge there is ~0 and round-trip friction (fee ~1.2¢ +
exit spread ~1¢) exceeds it. The ladder-sum design attacks a different part of the structure. A KXHIGH
event is a **partition** — every integer covered exactly once, no gaps/overlaps (verified live), so a
complete set of strikes pays exactly $1 whichever strike hits. If you **rest a maker bid on every leg so
the sum of entry prices is < $1**, you own a guaranteed $1 for less than $1. Direction-agnostic by
construction; fee-proof because maker fee is 0 (the fee is outside the sum).

Measured on the data/lp1 tape (two-sided fresh full ladders): 86% of sets qualify at median 4¢ under; legging
completion 77% at front-of-queue + 6 h window. This study confirms or kills it on fresh data.

## The trade
- **Set:** a complete event ladder (≥4 strikes, contiguous). Rest a maker bid on **every** leg at
  `best_bid + 1¢` (front of queue) — only when `Σ(rest prices) < 1 − MARGIN`.
- **MARGIN = 0.0:** the set must be strictly under $1 to qualify. Measured trade-off on the tape: the
  +1¢ improve is what buys front-of-queue completion (77% vs 33% at the touch) but it also eats the
  edge, so a further margin on top leaves almost nothing (4 sets at 0.03). At margin 0, 128 sets qualify
  at ~1¢ median profit — thin but completable. The edge here is completion, not per-set size.
- **Size:** per leg `q = min(0.10 × that leg's bid depth, print size)`, and the whole set is capped to the
  **thinnest leg's depth** so no leg is oversized past what can complete.
- **Exit:** none for completed sets — hold to settlement, payoff by result (a complete set pays $1).
  Leftover unfilled legs after **TIMEOUT = 6 h** are held to settle (a small directional position).
- **Direction:** long YES on every leg. The set is neutral; the leftover is not.

## Costs (fees / slippage / comms)
- **Fees:** maker entries free on KXHIGH (asserted from the series object at startup). Eval charges a
  configurable maker fee `MAKER_FEE_A·p(1−p)` (default 0) so a fee change cannot flatter the result. No
  exit fee (hold to settle).
- **Slippage:** we rest (never cross) → no spread paid; settlement is binary → no exit slippage. Entry is
  at `bb+1¢`; the extra tick is already in the sum.
- **Comms:** `bk_age_s`/`metar_age_s` recorded; gate closes when book > 30 s or METAR > 300 s stale. P1
  counts comms-clean fills only.

## Tiers (capital for a thin set book)
| Account | Deposit | CAP_TOT | CONC_EV |
|---|---|---|---|
| T600  | $600  | 60  | 60  |
| T1000 | $1000 | 100 | 100 |
| T2500 | $2500 | 250 | 250 |

## Window
Fresh capture, 14 UTC days, `data/lp4/`. Single scoring execution at window close after the morning evALL
fetch.

## THE FROZEN VERDICT (per tier)
- **P1 Set edge survives settlement:** SETTLE-basis net ¢/ct over all fills, day-cluster bootstrap 95% CI
  lower > +0.35¢ AND ct ≥ 2,000 AND ≥ 15 distinct events.
- **P2 Completion:** ≥ 60% of started sets reach a complete ladder (all legs filled) before TIMEOUT. This
  is the make-or-break: an incomplete set is a directional bet, not the edge.
- **P3 Day robustness:** ≥ 70% of UTC days-with-flow positive.
- **P4 Drawdown sanity:** max cumulative peak-to-trough drawdown ≤ deposit.
- **P5 Ops integrity:** ≥ 97% healthy cycles; no unreconstructed >120s book gaps > 5 min/week; restarts ≤ 6.
- **P6 Gate liveness:** ≥ 5 qualifying sets/day median.

**VERDICT:** CAPITAL-COMMIT-GRADE iff P1∧P2∧P3∧P4∧P5∧P6.

## What CANNOT be irrefutable even if all pass
Real queue priority on each leg; whether the market keeps leaving sets under $1 once we rest them; the
leftover-leg directional risk in a ratchet regime.

## Hashes & amendments
Frozen-at-launch hashes: `studies/08-lp4-ladder/preregLP4.sha256`. Amendment log (dated, additive only) below.
