# ADDENDUM SPEC A2 (2026-11-28) — Boundary-strike / +1°F-wedge overlay (TELEMETRY-ONLY)
# Status: SPEC — not yet applied to any hash-frozen artifact. Launch hashes in
# `studies/05-live-paper/preregLP.sha256` remain valid until this is deliberately applied + re-frozen.
#
# Purpose: convert the running LP1 study into a FREE pre-registered diagnostic of the
# CLOSER-lane (#41) / finding-8 settlement-wedge hypothesis on LIVE data, without changing
# any frozen numeric. Every change below is additive telemetry: it tags existing fills and
# adds dashboard/eval readouts. It changes NO gate, NO cap, NO fill model, NO P&L formula.

## Why (one line)
Finding 8: settled = obs-max +1°F is the MODAL outcome (52.5%); KXHIGH resolves strictly-greater.
Boundary (integer-adjacent) strikes are mispriced by a market that assumes a symmetric residual.
LP1 is currently on the PAYING side of that wedge (LAX-82/MIA-77/NY-57 blowups, run 42). We want to
SEE, on Dec 27, whether P1's edge is concentrated on boundary strikes against us — that is the
CLOSER-lane hypothesis tested for free on live data.

## What changes (all additive, all telemetry)

### 1. `papermaker.py` — tag each fill row with two extra fields (no numeric change):
   On the `fl_.write(...)` fill row (`:190-193`), add:
     - `strike`: the numeric strike parsed from `tk` (e.g. "KXHIGHNY-26NOV27-B57.5" -> 57.5).
     - `dist_to_int`: `abs(strike - round(strike))`  (0.0 for integer strikes, 0.5 for .5 strikes).
     - `is_boundary`: `dist_to_int < 0.26`  (i.e. the strike is within a quarter-degree of an
       integer — the strikes whose payoff flips on a single +1°F settlement move).
     - `wedge_side`: for an `isy` fill (maker SOLD YES = short YES = long NO) on a `B` (below)
       strike, the +1 ratchet HURTS us (we're long NO, settlement going up resolves NO... encode
       the sign of d(payoff)/d(settlement) at entry). For `T` (above) strikes the sign flips.
       This is a per-fill +1/−1/0 tag: +1 = position benefits if settlement ratchets +1 vs the
       obs-implied level, −1 = position pays for it, 0 = not boundary-adjacent.
   These fields are written to `fills.jsonl` additively; existing fields unchanged; restart-replay
   still works (old rows simply lack the new keys — readers must `.get()` with defaults).

### 2. `prereg_eval_lp.py` — add a NON-VERDICT readout block (does not alter P1–P6):
   After the existing scorecard, print a "BOUNDARY-WEDGE DIAGNOSTIC (telemetry, not a criterion)":
     - For each tier, split PROPT settle-basis fills into `is_boundary=True` vs `False`.
     - Report per-group: n, ct, net $, ¢/ct, W/L, and the day-cluster bootstrap CI (using the
       CORRECTED textbook cluster-bootstrap of the per-fill mean — see addendum A3/B1).
     - Report the `wedge_side` breakdown: net $ for wedge_side=+1 vs −1 vs 0.
   This is explicitly labeled "NOT a frozen criterion — diagnostic only" so it cannot be mistaken
   for a P1–P6 gate. It answers: "is our settle-basis P&L being driven by boundary-strike wedge
   exposure, and on which side?"

### 3. `tools/dashserv.py` + `dashboard/` — add a "Wedge Exposure" panel (telemetry):
   - Per open event: current obs-implied day-max (from `data/s4-maker-switch/obs_*.jsonl` family / live METAR) vs
     the strike ladder, highlighting strikes within 1°F of the running max (the ones about to flip).
   - Aggregate: open ct by `wedge_side` (+1 exposed / −1 exposed / neutral) per tier — so a
     LAX-82-style ratchet is VISIBLE as "we have X ct on the paying side of the +1 wedge on this
     event" BEFORE it hits realized P&L.
   - This is the settlement-tail overlay requested earlier, now scoped to the wedge specifically.

## What does NOT change (frozen, hash-protected)
- Gate numerics (chase/thin/TOL/two-sided/dedup/block).
- Caps (TIERS), share S=0.10, H=300, CONC_EV.
- Fill models SWEEP/PROPT formulas.
- P&L orientation formulas (isy/yp/win).
- P1–P6 decision rule and the `exp`-based P1 gate (until A3 explicitly re-freezes it).
- Eval window (Dec 1–26), regime tags, bootstrap SEED.

## Application + re-freeze procedure (when we decide to apply)
1. Apply changes 1–3.
2. Re-run `papermaker.py` resume from the existing `data/lp1/` tapes (restart-replay) to confirm the
   new fields populate and old rows read with `.get()` defaults; confirm fill COUNTS are byte-identical
   to pre-change (the tags must not alter `q`).
3. Re-hash the modified `papermaker.py` + `prereg_eval_lp.py` into a NEW `studies/05-live-paper/preregLP_A2.sha256`
   (do NOT overwrite the launch hash — keep both, dated).
4. Log this addendum as applied in `PREREGISTERED_live_paper.md` amendment log with the date.

## Decision needed from user (before applying)
- Apply A2 now (mid-study, ~Dec 27 is 29 days out — enough tape remains for the diagnostic to be
  meaningful) or hold it for the post-verdict CLOSER-lane study?
- Recommended: APPLY NOW. The boundary tag is cheap, the diagnostic needs ≥2 weeks of Dec tape to be
  non-trivial, and it is the only way to get the CLOSER-lane signal on live (not replayed) data.
