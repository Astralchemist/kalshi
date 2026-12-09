# PRE-REGISTERED: Boundary-Strike +1°F-Wedge Hold-to-Settle Study
# STUDY ID: WEDGE-1 | supersedes LP1/LP2 as the edge hypothesis under test.

**Frozen BEFORE the capture window opens. Fresh tapes in `datap3/` (new dir). Fresh hash freeze
(`preregW.sha256`). No verdict data inherited from LP1/LP2 — their tapes are the PRIOR, not the test.**

## Why this study exists (the honest premise, with the numbers that force it)

LP1 and LP2 both failed for the same reason: they trade the *liquid mid* of KXHIGH, where the maker
edge is ~0 and the taker fee (~1.2¢) plus the exit spread (~1¢) exceed it. That is a half-tick capture
strategy against a tick-plus-fee round trip. No gate or queue fix rescues a 0.3¢ gross margin.

Finding 8 (`docs/findings/08-gapstudy-discovery.md`) already measured the only edge big enough to clear
the fee: settlement lands at `observed_day_max + 1°F` **52.5% of the time**, and KXHIGH `T`-strikes
resolve *strictly less than* the strike. So the strike exactly one degree above the day's running max
resolves YES ~70% of the time, and the strike one degree below resolves NO ~77%. The market prices
these integer-adjacent strikes at ~50/50 (a coinflip), which is the mispricing.

Measured on the two existing tapes (PRIOR — this study confirms or kills it on fresh data):

| tape | side | n | win% | settle ¢/ct |
|---|---|---|---|---|
| LP1 (data/lp1) | +1 (long YES on strike above max) | 3,441 | 70.0% | **+12.6** |
| LP1 (data/lp1) | −1 (short YES on strike below max) | 5,623 | 23.0% | **−16.4** |
| LP2 (data/lp2) | +1 | 2,977 | 100% (1 ticker) | +41.5 |
| LP2 (data/lp2) | −1 | 4,015 | 0% (1 ticker) | −59.7 |

Both tapes agree: the `+1` side is the trade, the `−1` side is a loser, and the market prices both at
~0.5. The `−1` side loses because shorting YES at 0.5 on a 77%-NO strike should win — but the engine
sells it *into* the day's drift and the win rate collapses to 23%; the `+1` side is the clean half.

## The trade (what this study tests)

**Long YES, maker entry, hold to settlement, on the boundary strike exactly one degree ABOVE the
running observed day max, taken only late in the day when the max has frozen.** No exit, no spread
cost on the way out, maker entry = zero fee. The only cost is the entry price and the 23–30% of the
time the max ratchets past the strike.

- **Strike selection:** for the active event, the `T`-strike with `strike == ceil(running_max) + 1`
  (i.e. the next whole degree above the highest observed temperature so far today). `T`-strikes only;
  `B`/between strikes excluded.
- **Wedge condition:** `running_max − strike ∈ [−2.0, 0)` (max is within 2°F below the strike). The
  strike must be the nearest one above the max; a strike the max is already past is not eligible.
- **Time gate:** only quote after the day's running max has frozen — local hour ≥ 15:00 standard time
  (finding 8: the residual is static from ~h=15; before that the max is still climbing and the strike
  is not yet "the one above the max").
- **Entry:** resting maker bid on YES at the touch (never cross). If not filled, no position.
- **Exit:** none. Hold to settlement. Payoff by settled `expiration_value` / market result.
- **Size:** per-fill `q = min(0.10 × displayed depth at touch, print size)`, capped by tier rooms —
  identical fill model to LP1's PROPT band (the conservative one).

## What is deliberately NOT in scope (recorded now)

- The `−1` side (short YES below the max). It lost on both tapes; this study measures it as context
  but does not gate on it.
- Any intra-day exit. The wedge pays at settlement; a fast flatten re-introduces the spread cost that
  killed LP1/LP2.
- LIP revenue, queue priority, sub-second latency (same exclusions as LP1/LP2).

## Tiers (capital sized for a thin, high-variance book)

Volume is ~1–3k ct/week (a handful of boundary tickers/day), far below LP1's 100k. Tiers are sized
for the variance of a 23%-loss tail, not for throughput:

| Account | Deposit | CAP_TOT | CONC_EV |
|---|---|---|---|
| T600  | $600  | 60  | 6  |
| T1000 | $1000 | 100 | 10 |
| T2500 | $2500 | 250 | 25 |

## Window

Fresh capture, 14 UTC days, `datap3/`. Single scoring execution at window close after the morning
`evALL` fetch completes. No mid-window scoring.

## THE FROZEN VERDICT (per tier; single scoring execution at window close)

- **P1 Edge survives settlement:** SETTLE-basis net ¢/ct on `+1`-side fills pooled over the window,
  day-cluster bootstrap 95% CI lower bound **> +0.35¢** AND total filled ct ≥ 3,000 AND ≥ 15 distinct
  events. (The 8,000-ct floor of LP1 is unreachable at this volume; 3,000 is the honest floor.)
- **P2 Wedge beats the field:** `+1`-side net ¢/ct must exceed the non-boundary (mid) net ¢/ct on the
  same tape by ≥ +5¢/ct. This is the whole claim — if the wedge is no better than the mid, the study
  has found nothing.
- **P3 Day robustness:** ≥ 70% of UTC days-with-flow positive. (Lower than LP1's 80% because a single
  ratchet day is a full −50¢/ct hit; 70% is the honest bar for a 23%-tail strategy.)
- **P4 Drawdown sanity:** max cumulative peak-to-trough drawdown of the SETTLE-basis equity curve ≤
  the account deposit.
- **P5 Ops integrity:** ≥ 97% healthy cycles; no unreconstructed >120s book gaps > 5 min/week;
  restarts ≤ 6 each recovered ≤ 10 min.
- **P6 Gate liveness:** `+1`-side fills ≥ 20/day median; the wedge gate neither dead nor always-on.

**VERDICT:** tier is CAPITAL-COMMIT-GRADE iff P1∧P2∧P3∧P4∧P5∧P6. Else NOT proven at its size.

## What CANNOT be irrefutable even if all pass (recorded now)

Whether the market keeps mispricing the wedge once we are a visible resting bid on it; whether the
`+1`-side 70% holds in a ratchet-heavy regime (fronts, heat waves); real queue priority on a thin book.

## Hashes & amendments

Frozen-at-launch hashes of this file + `papermaker_w.py` + `prereg_eval_w.py`: `studies/06-wedge-1/preregW.sha256`.
Amendment log (dated, additive only) appended below.
