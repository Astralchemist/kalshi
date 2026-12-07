# PRE-REGISTERED LP3: Boundary-Strike +1°F-Wedge Hold-to-Settle Study (live-paper, zero money)
# STUDY ID: LP3 | supersedes WEDGE-1 (studies/06-wedge-1, dry) as the runnable study. FROZEN before launch.

**This file, `papermaker_lp3.py`, `prereg_eval_lp3.py`, and the deploy units are hash-frozen in
`studies/07-lp3-wedge/preregLP3.sha256` BEFORE the service starts. If any criterion fails at window close, the
default answer is NO REAL CAPITAL. No mid-study numeric edits; additive dated amendments only.**

## Why this study exists (the honest premise, with the numbers that force it)

LP1 and LP2 both failed for the same reason: they trade the *liquid mid* of KXHIGH, where the maker
edge is ~0 and the taker fee (~1.2¢) plus the exit spread (~1¢) exceed it. That is a half-tick capture
strategy against a tick-plus-fee round trip. No gate or queue fix rescues a 0.3¢ gross margin.

Finding 8 (`docs/findings/08-gapstudy-discovery.md`) already measured the only edge big enough to clear
the fee: settlement lands at `observed_day_max + 1°F` **52.5% of the time**, and KXHIGH `T`-strikes
resolve *strictly less than* the strike. So the strike exactly one degree above the day's running max
resolves YES ~70% of the time. The market prices these integer-adjacent strikes at ~50/50 — the
mispricing. Measured on the two existing tapes (PRIOR — this study confirms or kills it on fresh data):

| tape | side | n | win% | settle ¢/ct |
|---|---|---|---|---|
| LP1 (data/lp1) | +1 (long YES on strike above max) | 3,441 | 70.0% | **+12.6** |
| LP1 (data/lp1) | −1 (short YES on strike below max) | 5,623 | 23.0% | **−16.4** |
| LP2 (data/lp2) | +1 | 2,977 | 100% (1 ticker) | +41.5 |
| LP2 (data/lp2) | −1 | 4,015 | 0% (1 ticker) | −59.7 |

Replaying the frozen gate over the LP1 tape selects exactly the two big boundary winners and returns
**+32.5¢/ct** on 2,306 fills. Both tapes agree: the `+1` side is the trade, the `−1` side is a loser,
and the market prices both at ~0.5.

## The trade (what this study tests)

**Long YES, maker entry, hold to settlement, on the `T`-strike exactly one degree above the running
observed day max, taken only after the max has frozen.** No exit, no spread cost on the way out, maker
entry = zero fee. The only cost is the entry price and the ~30% of the time the max ratchets past the
strike.

- **Strike selection:** the `T`-strike with `strike_type=less` and `cap_strike == ceil(running_max) + 1`
  (the next whole degree above the highest observed temperature so far today). `less`-type only; the
  `greater`-type far high tail is excluded. (See amendment A1 / finding 11 I2.)
- **Wedge condition:** `cap_strike − running_max ∈ (0, 2.0]` (max within 2°F below the cap). A strike the
  max is already at or past is not eligible.
- **Time gate:** only after the day's running max has frozen — local hour ≥ 15:00 standard time.
- **Entry:** resting maker bid on YES at the touch (never cross). If not filled, no position.
- **Exit:** none. Hold to settlement. Payoff by settled `expiration_value` / market result.
- **Size:** per-fill `q = min(0.10 × displayed bid depth at touch, print size)`, capped by tier rooms.

## Cost model — fees, slippage, comms (all three catered for, none assumed away)

- **Fees.** Maker entries are free on KXHIGH (`fee_multiplier=1` is the *taker* coefficient; maker
  multiplier defaults 0). The engine asserts and logs each series' fee fields at startup. The eval
  nonetheless charges a configurable maker fee `MAKER_FEE_A·p(1−p)` (default 0.0) so a fee change
  cannot silently flatter the result; a worst-case run at the taker coefficient (0.0175) is reported
  alongside. Hold-to-settle has no exit fee.
- **Slippage.** Settlement is a binary payout, so there is no exit slippage. We rest (never cross), so
  we pay no spread. Entry quality is measured as fill price minus the touch we should have rested at,
  reported per tier; it is adverse if positive.
- **Comms.** Fill realism depends on poll latency (books 1 s, trades every 8 cycles, METAR 60 s). The
  engine records `bk_age_s` and `metar_age_s` on every decision and closes the gate when either is
  stale (book > 30 s, METAR > 300 s). P1 counts only comms-clean fills; P5 gates on feed health.

## What is deliberately NOT in scope (recorded now)

The `−1` side (context only); any intra-day exit; LIP revenue; queue priority; sub-second latency.

## Tiers (capital sized for a thin, high-variance book)

Volume is ~1–3k ct/week (a handful of boundary tickers/day), far below LP1's 100k. Tiers sized for the
variance of a 23%-loss tail, not throughput:

| Account | Deposit | CAP_TOT | CONC_EV |
|---|---|---|---|
| T600  | $600  | 60  | 6  |
| T1000 | $1000 | 100 | 10 |
| T2500 | $2500 | 250 | 25 |

## Window

Fresh capture, 14 UTC days, `data/lp3/` (new dir). Single scoring execution at window close after the
morning `evALL` fetch completes (>14:00 UTC). No mid-window scoring.

## THE FROZEN VERDICT (per tier; single scoring execution at window close)

- **P1 Edge survives settlement:** SETTLE-basis net ¢/ct on `+1`-side fills pooled over the window,
  day-cluster bootstrap 95% CI lower bound **> +0.35¢** AND total filled ct ≥ 3,000 AND ≥ 15 distinct
  events. (The 8,000-ct floor of LP1 is unreachable at this volume; 3,000 is the honest floor.)
- **P2 Wedge beats the field:** `+1`-side net ¢/ct must exceed the non-boundary (mid) net ¢/ct on the
  same tape by ≥ +5¢/ct. If the wedge is no better than the mid, the study has found nothing.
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

Frozen-at-launch hashes of this file + `papermaker_lp3.py` + `prereg_eval_lp3.py` + deploy units:
`studies/07-lp3-wedge/preregLP3.sha256`. Amendment log (dated, additive only) appended below.

### Amendment A1 — 2026-12-07 (pre-launch; finding 11 corrections; no threshold change)
Finding 11 (`docs/findings/11-data-presentation-inconsistencies.md`) found two live-API semantics our code
got wrong. Both are fixed before launch; the frozen thresholds, tiers, and P1–P6 text are unchanged.
1. **Orientation (I1).** `taker_side` is the *taker's* outcome; the maker is the opposite. The engine now
   derives the maker side from `taker_book_side` (`bid` = maker bought YES, `ask` = maker sold YES) and
   writes `maker_long_yes` on each fill; the eval pays off on `maker_long_yes`. The old `isy` (taker side)
   mis-signed every `taker_side=no` fill. On the LP1 tape this moves the boundary figure from +23.3 to
   −3.6¢/ct uncorrected, and the corrected gate (below) returns +35.7¢/ct on the two true wedge tickers.
2. **Strike type (I2).** The `T` prefix is BOTH tails: `strike_type=less` (cap_strike, resolves YES when
   ev < cap) is the "just above the max" strike; `strike_type=greater` (floor_strike) is the far high tail.
   The gate now selects `strike_type=less` with `cap_strike − running_max ∈ (0, 2.0]` and local hour ≥ 15.
   (The prior `running_max − strike ∈ [−2,0)` is the same condition written from the max's side.)
3. Orderbook fields are ascending (best = last); `fetch_book` already uses `max()`, kept.
Re-freeze: `preregLP3.sha256` regenerated after these edits.
