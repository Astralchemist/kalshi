# PRE-REGISTERED A4: Two-Window Edge Study (CROSS-FAST vs SETTLE) + Enforcement Enclosure
# STUDY ID: LP2 | supersedes LP1's verdict role; LP1 tape kept as reference artifact only.

**Frozen BEFORE either window opens. Fresh tapes in `data/lp2/`. Fresh hash freeze (`preregLP_A4.sha256`).
No verdict data inherited from LP1. Only the frozen gate rule and book hygiene carry forward.**

## Why this study exists (the honest premise)
LP1 tested a 300s-hold-to-settle book. Finding 1 (`docs/findings/01-markout.md`) shows the maker edge is a
**sub-2-minute half-tick capture** that is ~zero by 300s (−0.031¢/ct, CI spans zero). LP1 also never charged
the exit fee/spread a real fast-flatten book pays. So LP1 was safe on capital but measured the edge at its
dead horizon, gross of exit cost. LP2 fixes both, in two isolated windows, then wraps the survivor in guards.

## Two windows, SEQUENTIAL, FRESH
- **Window A — CROSS-FAST (the real edge; verdict basis).** Enter on the frozen gate; flatten each lot at a
  fixed short horizon by CROSSING the recorded book, charging the taker formula + crossed half-spread.
  Three pre-declared sub-arms `H_exit ∈ {30,60,120}s`. Primary arm = **30s**. 7 days.
- **Window B — SETTLE (slow book; reported comparison).** Identical entries; hold to settlement. 7 days.
- Windows run one after the other. A closes and is scored before B opens. No shared tape.

## Why sequential, not parallel
Parallel-across-accounts confounds horizon with capital. Sequential isolates the horizon variable: same gate,
same hygiene, only the exit differs.

## Tiers (Window A caps shrunk to fast turnover; same safety ratio so capital is the ONLY variable)
The CROSS edge turns over ~10× faster than the 300s book, so the same dollar supports far smaller resting
inventory. All three tiers pinned to the SAME ~2.9× safety at 30s-turnover capital:

| Account | Deposit | CAP_TOT | CONC_EV | Safety @fast-turnover |
|---|---|---|---|---|
| T100  | $100  | 4   | 1  | ~2.9× |
| T600  | $600  | 25  | 3  | ~2.9× |
| T1000 | $1000 | 120 | 12 | ~2.9× |
| T2500 | $2500 | 300 | 30 | ~2.9× |

Window B reuses LP1's proven SETTLE caps (80/400/1000) since it is the slow book they were sized for.

## Frozen gate & hygiene (unchanged from LP1)
s=0.10; quoting ON unless (chase: pre-book mid move > +0.5¢ over prior 60s toward taker) OR (thin: hit-side
depth share < 0.3); book age tol 30s; two-sided only (0<bb<ba<1); dedup by trade id; block prints excluded.

## CROSS exit model (Window A)
On each admitted lot at entry price `ep`, schedule exit at `t + H_exit`. At exit, cross to the then-current
book on the closing side (sell long to bb / cover short from ba), charge
`taker_fee = ceil(0.07·q·px·(1−px)·10000)/10000` (same formula as `paper_quote_sim.py:101`) plus the crossed
half-spread (already embedded by exiting at bb/ba vs entry at ep). Exit price missing (book gap > tol) =>
lot marked UNRESOLVED, excluded from P1 counts (B3 false-FAIL guard applies).

## P&L accounting
- **CROSS-net (Window A, verdict basis):** realized (exit_px − ep)·q·orientation − taker_fee, in ¢/ct.
- **SETTLE (Window B, reported):** payoff by settled expiration_value, maker entries $0 fee, no exit cost.
- MID-horizon markout recorded for both as a comparability anchor.

## THE FROZEN VERDICT (per tier, Window A only; single scoring execution at window close)
- **P1 Edge survives exit cost:** CROSS-net ¢/ct on the 30s arm, day-cluster bootstrap 95% CI lower > +0.35¢,
  total filled ct ≥ 8,000, ≥ 20 distinct events. (60/120s arms reported alongside, not gating.)
- **P3 Day robustness:** ≥ 80% of UTC days-with-flow positive on CROSS-net 30s.
- **P4 Drawdown sanity:** max cumulative DD of CROSS-net equity ≤ deposit.
- **P5 Ops integrity:** ≥ 97% healthy cycles; no unreconstructed >120s book gaps > 5 min/week; restarts ≤ 6 each
  recovered ≤ 10 min.
- **P6 Gate liveness:** OFF-rate ∈ [25%, 75%]; median decision spacing ≤ 1.5s.
- **P7 Max-open-lots hard stop (new):** a stalled exit loop must never silently accumulate — engine hard-stops
  admitting new lots on a (tier) when open lots exceed 3× CAP_TOT; P7 passes if never tripped OR tripped and
  recovered cleanly.

**VERDICT:** tier is CAPITAL-COMMIT-GRADE iff P1∧P3∧P4∧P5∧P6∧P7 on Window A. Window B is context only.
This mapping is the entire decision.

## Enforcement enclosure (applied ONLY to a passing config, after both windows close)
Virtual halt ladder (A1a proration), hard cap + per-event cap, P5/P6 ops gates, data-staleness kill-switch,
and the P7 max-open-lots hard stop. Enclosure is what gets frozen as the live-commit config; it is NOT run
during the study windows (windows measure the raw edge).

## What CANNOT be irrefutable (recorded now)
Real queue priority; sub-second OFF latency; LIP revenue (excluded).

## Amendments
Additive only, dated. `preregLP_A4.sha256` freezes this file + `papermaker_v2.py` + `prereg_eval_v2.py` before
first fill.

### Amendment A5 — 2026-12-05 ~21:00 UTC (eval-code conformance; dated, additive)
Window A opened 2026-12-05 20:33:32Z; at amendment time ~0.03 of the window had elapsed and every tier sat at
<3% of P1's 8,000-ct floor, so no criterion was near a decision boundary. **Scope: `prereg_eval_v2.py` only.
`papermaker_v2.py` (engine), every threshold, the exit-pricing rule, tiers and caps are UNCHANGED.**
The A4 eval code did not implement the criteria as written above. A5 makes the code match the text:
1. **Window bounds.** Run without bounds, the A4 eval crashed (`A_TO=1e18` → `fromtimestamp` OSError). Default
   bounds now come from the engine's own deadline file: `A_TO = END`, `A_FROM = END − 7d`.
2. **P1.** The A4 code passed P1 on the point estimate ≥ 0.35¢ plus a NaN check, bootstrapped $/fill (wrong unit),
   and counted tier×event×day clusters as "events". Now: ¢/ct ratio-estimator bootstrap over tier|event|window-day
   clusters (NB=3000, seed 20261205); **PASS iff CI lower > +0.35¢ ∧ ct ≥ 8,000 ∧ DISTINCT events ≥ 20**, as written.
   Injected-effect self-test: `analysis/bootstrap_selftest_v2.py` → `docs/raw-outputs/bootstrap_selftest_v2_20261205.txt`.
3. **P5.** The A4 code needed >200 state rows (≈11h) and treated the cumulative `err` counter as per-row, so one error
   tainted every later row. Now: healthy share = 1 − Σerr/Σcycles, segmented at restarts (cyc reset) ≥ 97%;
   >120s book-feed gaps ≤ 300s per week (300s minimum budget for windows shorter than a week);
   restarts ≤ 6, each recovered (book-feed gap spanning the restart) ≤ 600s.
4. **P6.** The A4 code never checked median spacing. The engine fetches trades every 8 cycles by design, so
   decision timestamps arrive in batches and their spacing measures nothing. The criterion says what it confirms:
   "~1s poll discipline". Operationalised as the **median per-ticker book-poll spacing ≤ 1.5s**, with gaps >120s
   left to P5. OFF-rate band [25%, 75%] unchanged.
5. **P7.** The A4 check was `or True` (it could never fail). Now: PASS iff never tripped, OR after the last trip a
   later state row shows tier open < 3×CAP_TOT AND that tier's fill count increased (admissions resumed).
6. **Not-yet-due exits.** The A4 code priced a lot whose exit book did not exist yet off the latest EARLIER book.
   Now an exit with no recorded book ≥ exit time within 30s is UNRESOLVED (the A4 B3 guard keeps it out of P1 counts).
Freeze: new authoritative manifest `preregLP_A5.sha256` (this file + `papermaker_v2.py` + `prereg_eval_v2.py`).
`preregLP_A4.sha256` is kept: it still verifies the engine and is SUPERSEDED for this file and the eval.
