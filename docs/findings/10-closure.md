# Finding 10 — Kalshi program closure: the edge is real but smaller than its own friction

**Date:** 2026-12-06 · **Status:** CLOSED (no capital-commit-grade path found) · **Evidence:** `docs/raw-outputs/closure_evidence_final_*.txt`, `docs/raw-outputs/shadow_filter_lab_*.txt`

## Verdict up front

The Kalshi weather-market maker edge is **real but ~1.5¢/ct gross, and the taker fee alone is ~1.2¢/ct.** The
edge barely exceeds the fee before any spread loss is counted. Once you add the exit spread a real fast-flatten
book pays, the net is **+0.3¢/ct at perfect fills and negative at any realistic slippage.** The best sub-cohort
found (far-touch entries, mid exit) nets +1.8¢/ct at perfect fills but **collapses to +0.8¢/ct at 1¢ slippage and
−0.2¢/ct at 2¢**, and is **too thin (5,800ct/wk vs the 8,000ct floor) to even power the P1 gate.** There is no
configuration on the tape that clears the +0.35¢ P1 bar at realistic friction. **Program closed.**

## The arithmetic that decides it

| Regime | net ¢/ct |
|---|---|
| Unfiltered gate, perfect fills (cross exit) | +0.31 |
| Unfiltered, +1¢ exit slippage | −0.69 |
| Unfiltered, +2¢ exit slippage | −1.69 |
| Best cohort, perfect fills (mid exit) | +1.80 |
| Best cohort, +1¢ slippage | +0.80 |
| Best cohort, +2¢ slippage | −0.19 |

Gross edge (unfiltered) is **+1.56¢/ct**; fee is **1.25¢/ct**. The margin over the fee is ~0.3¢ — thinner than the
noise on any single day (see per-day below). This is the whole story: a half-tick capture strategy whose exit
friction is a full tick plus a fee.

## What was tried and why each failed

1. **LP1 (hold-to-settle, 300s).** Measured the edge at its dead horizon, gross of exit cost. −$290 warmup batch,
   dominated by settlement-tail variance. Failed.
2. **LP2 Window A (CROSS-FAST, unfiltered gate).** Charges the exit correctly but the gate admits every fill —
   including 1¢ books and 1.00 fills that cannot pay a round trip. Every tier P1-FAIL with the CI entirely below
   the +0.35¢ gate. Currently −$8.9 to −$84 by tier.
3. **Filtered cohort (maker-at-touch, spread≥2¢, not-1.00).** Helps at perfect fills (+1.56¢/ct) but dies by 2¢
   slip and cuts volume to 22%.
4. **Far-touch cohort (buy the ask / sell the bid), mid exit.** The best cohort found. +1.8¢/ct perfect, +0.8¢ at
   1¢ slip — but 5,800ct/wk, under the 8,000ct floor. Underpowered.

## Supporting detail (all from `closure_evidence_final_*.txt`)

- **Per-day sign flip (unfiltered, 0 slip):** 12-05 **+$85**, 12-06 **−$41**. Two days, opposite signs. The
  "positive" is not stable.
- **Concentration:** HAUS and LAX carry everything; CHI/NY/ATL are flat-to-negative even gross.
- **Price:** the edge concentrates at the wings (<.15, .65-.85) and is ~zero in the liquid mid (.35-.65, n=4,271,
  −0.05¢/ct) — i.e. exactly where most volume is, the edge is absent.
- **Fee is the killer, not the spread alone:** gross +1.56 vs fee 1.25. Remove the fee and the strategy is
  marginal; keep it and it's negative under friction.

## Why the earlier "it's a filter problem" hope did not hold

The filter story looked strong on the first day of tape (+$43 gross on the good cohort). But re-running the same
cohort on the fuller tape with honest exit assumptions showed the +43 was (a) perfect-fill, (b) one day, (c)
concentrated in two tickers. Under 1¢ slippage the good cohort is +0.56¢/ct — real but below the gate — and under
2¢ it's negative. The filter improves the *ranking* of fills; it does not create margin the market isn't paying.

## What would have to change for this to be worth capital

Recorded for the future, not pursued now:
- A **fee regime** materially below 0.07·p(1−p) (e.g. maker rebate / LIP actually paid on KXHIGH — unverified).
- A **faster, real queue** that captures the far-touch fills the replay assumes we get.
- A **wider-spread market** than KXHIGH (the edge is a spread-capture and KXHIGH spreads are 1-2¢).

## Artifacts

- `docs/raw-outputs/closure_evidence_final_*.txt` — the decisive numbers above.
- `docs/raw-outputs/shadow_filter_lab_*.txt` — full cohort/city/price/slip decomposition.
- `analysis/shadow_filter_lab.py` — reproducible lab.
- `studies/05-live-paper/PREREGISTERED_window_C.md`, `studies/05-live-paper/prereg_eval_v3.py` — the Window-C design that was built but
  is now shelved (not run; the tape already shows it can't clear P1 at friction).
