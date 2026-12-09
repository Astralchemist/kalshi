# Finding 9 — Systems machinations: exploitable loopholes & contradictions in the LP1 stack
## A pre-Dec-27 audit of `papermaker.py` (engine) + `prereg_eval_lp.py` (frozen eval)
**Date:** 2026-11-28 · **Status:** audit + self-test. Read-only; no frozen hash touched.
Reproduction: `python3 -I analysis/bootstrap_selftest.py` (→ `docs/raw-outputs/bootstrap_selftest_20261128.txt`).

This answers "in the system's machinations, is there an exploitable loophole or contradiction we can
exploit to further the study?" Findings are split into (A) genuine *system* loopholes — properties of
the Kalshi market/settlement mechanics our design is leaving on the table, and (B) *our own* machinery
contradictions — bugs/gaps in the engine or eval that could corrupt or mis-state the Dec 27 verdict.

---

## A. Genuine system loopholes (the interesting ones — these FURTHER the study)

### A1. ⭐ The boundary-strike / +1°F-wedge mispricing is the real edge, and LP1 is *paying* it instead of *collecting* it.
Finding 8 (run 25) proved: settled = obs-day-max **+1°F is the modal outcome (52.5% of 2,648 city-days)**,
settled ≥ public-max on 99.84% of days, and the KXHIGH ladder resolves **strictly-greater-than N**.
Consequence: a `B81.5` strike on a day tracking 81 is **not** a 50/50 — the residual is a near-two-point
{0,+1} distribution with 52.5% mass on +1. The market prices these boundary strikes as if the residual
were symmetric. **The exploitable contradiction:** the market's symmetry assumption is falsified by
finding 8; the mispricing lives *exactly* on the integer-adjacent strikes.

Our engine (`papermaker.py`) quotes through these strikes with **no conditioning on distance-to-integer
or which side of the +1 wedge the position is on**. The LAX-82 / MIA-77 / NY-57 blowups in LP1 batch #38
and the HOLD0 validation (run 42) are this wedge being *absorbed as variance* — we are on the wrong side
of the ratchet on boundary strikes and paying for it.

**Exploit (telemetry-only, no freeze change):** tag every fill with `dist_to_int = |strike − round(strike)|`
and `wedge_side` (is the position the one that *benefits* from +1 or the one that *pays* it?). On Dec 27,
slice P1's settle-basis result by boundary vs non-boundary. If the edge is concentrated on boundary
strikes *against* us and the non-boundary flow is clean, that is a **free pre-registered test of the
CLOSER-lane (#41) hypothesis on live data** — and it tells us precisely where the next study should
quote. This is the single highest-value addition available before Dec 27. (Spec: §C / addendum A2.)

### A2. The momentum gate is blind to sub-55s chases — the "chase" it blocks is slower than the rule claims.
`papermaker.py:130` — `prevB` only refreshes when the snapshot is ≥55s stale; `:165` requires
`b0.ts − bp.ts >= 40`. So `mom60` is actually a **~55–65s momentum on stale mids**, not a 60s chase
detector. The frozen prereg says "chase: mom60 > +0.5c" — but the live engine cannot see a <55s chase.
**Effect:** the gate is *less* protective than the prereg text implies — it lets through some chasing flow
it believes it is blocking. This is a **conservative bias** (good for P1 honesty: we are not over-claiming
the OFF-switch), but it means the Study-4 OFF-switch we validated is **partially blind live**. Worth a
telemetry row (actual `b0.ts − bp.ts` gap per decision), not a fix (frozen).

### A3. The `thin` gate reads top-of-book only, not reachable depth.
`papermaker.py:63-64` — `bsz = sum(s for p,s in yes if p == bb)` (top level only). A resting 1 contract
at the touch with 5,000 behind it reads as "thin" (1/5001 share) and stands the gate down, even though a
real taker sweeps the 1 and hits the wall. **Effect:** we *over*-stand-down on top-of-book thinness.
Conservative, but it is a measurable gap between "depth share" (prereg) and "top-level share" (code).
Telemetry: record full-side depth (sum all levels) alongside top-level so the gap is quantifiable post-hoc.

---

## B. Our own machinery — contradictions that could corrupt or mis-state the Dec 27 verdict

### B1. ⚠️⚠️ The bootstrap CI is 50× too wide (and blows up to $millions on negative data) — CONFIRMED by self-test.
`prereg_eval_lp.py:118-121`. Line 121 rescales the per-cluster per-fill mean `e_i = S/n_i` (the
correct ¢/ct scale) by `S.sum()/e_i.sum()`, which equals **mean `n_i` ≈ 50** when cluster sizes are
equal. Self-test (`bootstrap_selftest.py`):
- Known +0.5c/ct data → EVAL CI = [16.1c, 25.8c] (50× too wide); TEXTBOOK cluster-bootstrap = [0.32c, 0.52c] (correct, covers truth).
- Known −0.5c/ct data → EVAL CI = **[$41M, $55M]**; TEXTBOOK = [−0.56c, −0.42c] (correct).

**BUT** — and this is the saving grace — the actual P1 pass condition on `:156` is
`ok = (exp >= .35 and qtot >= 8000 and <events>=20 and lo==lo)`. It uses the **point estimate `exp`**
and `lo==lo` (a NaN check only). **The bootstrap `lo` is NOT in the pass/fail gate.** So today the muddled
CI is *cosmetic for the verdict* — it is printed next to PASS/FAIL and is the *documented* statistical
gate, but the code decides on `exp`. **Risk:** (a) a human reading the Dec 27 output trusts the printed
CI, not the `exp`; (b) if anyone "fixes" P1 to use `lo` as the prereg text intends ("CI lower bound >
+0.35¢"), the 50×-wide CI makes P1 nearly impossible to pass (lo will be deeply negative). **Action:**
either (i) re-freeze a corrected bootstrap (cluster-bootstrap of the per-fill mean, textbook) with a dated
addendum BEFORE Dec 27, or (ii) add an addendum explicitly stating P1 is decided on the point estimate
`exp` with the CI reported-as-context. Decide now, not on Dec 27 morning.

### B2. ⚠️ P3 (">80% of UTC days positive") is in the frozen criteria but computed NOWHERE in the eval.
`day_sum` is populated (`:88`) but never read for the day-positivity test. On Dec 27, P3 will be assessed
**manually** from day-sums, not auto-scored. Process risk: a load-bearing criterion with no code path.
**Action:** add the P3 computation (count positive `day_sum` days / total days with flow, per tier, PROPT)
to the eval via addendum, or pre-commit to a manual P3 worksheet with the exact rule written down now.

### B3. ⚠️ `unresolved` fills are counted but never reported, and unresolved-at-eval-time can cause a FALSE P1 FAIL.
`:87` counts `unresolved` but it is never printed. P1's `qtot >= 8000` and `>=20 events` count **only
resolved** fills (`settle_c`/`cl` skip `win is None`). Settlements publish ~morning; if any Dec 26 event
is unresolved at the 14:00 UTC eval, its fills drop out of `qtot`/event-count and could push a would-pass
tier below 8000ct/20events on a **technicality**. **Action:** the Dec 27 `evALL` fetch must be verified
complete (all Dec 26 events resolved) *before* the eval runs; add an `unresolved` count + per-event
unresolved list to the eval output so a technical FAIL is diagnosable in the moment.

### B4. (minor) `day` key is days-since-Dec-1, not calendar date — fine for in-window equity, but P3 (if added per B2) must use it consistently and the equity-curve `dd` (P4) is computed on PROPT settle-basis only — confirm that matches the prereg's "running SETTLE-basis equity curve (PROPT)" (it does — `:127-138` filters `model != "PROPT": continue`). ✓ consistent.

---

## C. The meta-loophole — how to use all of this to FURTHER the study (without breaking the freeze)

The system's *actual* exploitable contradiction is **A1 + B1 together**:
- The market misprices boundary strikes (it doesn't internalize the +1°F ratchet; finding 8: 52.5% modal).
- Our current engine quotes through them and eats the variance (LAX/MIA/NY blowups).
- Our eval's CI is muddled (B1), so even if the edge shows up, the *documented* statistical gate wouldn't
  certify it cleanly — though the *code* decides on `exp` (B1 saving grace).

**The move that furthers the study while keeping every frozen hash intact:**
1. **Do not touch** `papermaker.py` or the numerics of `prereg_eval_lp.py` (hashes must hold for Dec 27).
2. **Add a read-only boundary-strike overlay** (A1) to the dashboard/telemetry: tag each fill with
   `dist_to_int` + `wedge_side`. On Dec 27, slice P1 by boundary vs non-boundary. This converts the LP1
   run into a **free, pre-registered diagnostic of the CLOSER-lane hypothesis on live data** and tells us
   exactly where the next study should quote. (Addendum A2, telemetry-only.)
3. **Resolve B1 + B2 + B3 now** via a single dated addendum (A3) that either re-freezes a corrected
   bootstrap + adds P3 + adds unresolved-reporting, or explicitly re-states the decision rule (P1 on
   `exp`, P3 manual-worksheet, evALL-completeness precondition). Either way it is *additive and dated*,
   preserving the launch hashes.

**Net:** the biggest exploitable loophole is not a bug in our code — it is that **the market itself is
mispricing the integer-adjacent strikes** (A1), and our current design is on the paying side of it. The
code bugs (B1–B3) are real but mostly *verdict-hygiene* risks, not edge-killers — and the one that looked
most dangerous (B1) is currently cosmetic because P1 decides on the point estimate. Fix the hygiene, add
the overlay, and the Dec 27 run becomes both the capital-commit verdict *and* the first live test of the
settlement-wedge edge.

---

## Reproduction
```bash
python3 -I analysis/bootstrap_selftest.py     # B1 self-test (known-mean CI calibration)
# A1 overlay + B2/B3 eval additions: see addendum A2/A3 spec (studies/05-live-paper/ADDENDUM_spec_20261128.md)
```
