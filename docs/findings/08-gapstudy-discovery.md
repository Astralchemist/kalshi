# Finding 8 — Study 5 discovery lane: the preliminary-vs-final gap, measured
## What a public-observation trader could have known, and when — before any new preregistration

**Date:** 2026-11-20 · **Run:** #25 (`analysis/gapstudy_discovery.py` → `docs/raw-outputs/gapstudy_20261120.txt`,
per-day-per-checkpoint rows in `forecast/gapstudy/dayrows.jsonl`, regenerable) · **Status: DISCOVERY ONLY.**

What this is and is not:

- **It is** the measurement of the exact quantity Studies 4/5 care about: at each local-hour checkpoint h,
  how far the *settled* expiration value (E) can still sit from the best publicly-observable running
  impression of the day's high RM(h), i.e. `G_h = E − RM(h)` — and where the whole-degree surprises live.
- **It is NOT evidence for any trading rule.** Per `CAPTURE_DATA3.md`, this lane is legal pre-scoring
  work *precisely because* it compares observations with settled values only; it never touches prices
  or trades (data/s4-maker-switch market/trade files were not read). Any rule born here needs its own pre-registration
  on fresh data before anyone believes it.
- Data provenance: settled values come from the already-collected, hash-frozen-in-git Study-3 candle
  archive (`forecast/candles/*.json`, run 12: each event's markets carry a single consistent numeric
  `expiration_value` — 2,647/2,986 events clean, 339 old December-2025 files skipped as EV-empty).
  Observations are public IEM ASOS/METAR station history (same public feed family `obs.py` records
  live from aviationweather.gov/NWS). Station map per series verified via each market's
  `rules_primary` codes → METAR stations (NY→KNYC Central Park, MIA→KMIA, LAX→KLAX, CHI→KMDW Midway,
  TATL→KATL, TDAL→KDFW, TBOS→KBOS, AUS→KAUS).

## Method notes (what "checkpoint" means here)

- Day windows are cut on **fixed standard time** (EST/CST/PST anchors), not civil DST time. This choice
  was validated against the venue's own behavior: the Oct-28 NY candle carries `close_time`
  2026-10-29T05:00Z = midnight EST **even though Oct 28 was during EDT** — the venue anchors to
  standard time year-round, so we must too.
- At local-hour h, RM(h) freezes = max of all public METAR temps observed up to ~h:00. Subsequent
  afternoon rises are exactly the "surprise" an obs-watcher takes risk on after h.
- Semantics reminder for ladder relevance: KXHIGH strikes resolve strictly-greater ("greater than N"),
  so days whose E lands exactly ON an integer boundary behave specially versus sub-degree drift.

## Worked examples that show what this study measures (and one caution)

`KXHIGHNY-26OCT28` (settled E = 61.00): public KNYC METAR reached 61°F at **13:51 EST** and stayed
there through the evening trace — anyone reading free public station feeds knew the day high, to
observation precision, ~10 hours before the 11:59pm close. This is the *converged* case: it is
real but it was the LUCKY ~31-43% class of days; treat it as the ceiling of observation-informativeness,
not the average.

`KXHIGHNY-26SEP03` is closer to a MODAL TWC-era day: METAR trace peaked at **83** at 19:51Z
(14:51 EST) then eased back to 80 by end-of-day... yet settled E = **84** — one full degree above
*every* public reading all day. The question this discovery run quantifies: how often does each
case happen, hour by hour — and headline result #2 below shows the Sep3 pattern is not just
common, it is the SINGLE MOST PROBABLE outcome across the whole archive.

(Run forensics note: these two dates are also the regression anchors that exposed and verified
the fix for an initial window-sign bug in this very script — see execution honesty note below.)

## Headline results (full tables in `docs/raw-outputs/gapstudy_20261120.txt`; fixed-window rerun)

**Execution honesty note:** the first pipeline execution had a sign error in the UTC↔local-standard
day-window cut (windows ran 19:00Z→19:00Z instead of 05:00Z→05:00Z). It was caught the same hour by
re-deriving two known days by hand (`KXHIGHNY-26SEP03`, settled 84 vs METAR trace peaking 83@19:51Z;
`KXHIGHNY-26OCT28`, settled 61 = trace plateau 61 from 13:51 EST), fixed, regression-tested against
both, and fully re-run. Only the corrected output exists in the repo.

### 1. The gap condenses; it does not close

At each local(-std)-hour checkpoint h, split G_h = settled − running-public-max by class,
TWC-era days (n≈85–86 per city; pre-TWC era behaves qualitatively the same):

| ckpt | NY E==RM / E≥RM+1 | MIA | LAX | CHI | AUS |
|---|---|---|---|---|---|
| h=11 | 8% / 92% | 16% / 84% | 12% / 88% | 13% / 86% | 4% / 97% |
| h=13 | 24% / 76% | 30% / 69% | 23% / 77% | 38% / 61% | 5% / 95% |
| h=15→frozen | 31% / 67% | 38% / 61% | 32% / 68% | 52% / 47% | 17% / 84%→*see table* |
| h=22 | 31% / 67% | 40% / 59% | 33% / 67% | 55% / 44% | 34% / 66% |

(meanG at h=22: NY +0.72°, MIA +0.77°, LAX +0.90°, CHI +0.46°, AUS +0.81°; sd 0.56–0.82.)

Morning-to-mid-afternoon shows ordinary diurnal uncertainty burning off; **from ~h=15 local
standard onward nothing changes anymore**: the day's sampled running-max freezes and the residual
is a stable, near-static lottery over {+0, +1, +2}, essentially decided by weather-front dynamics
already in progress, NOT by new information arriving after 3pm.

### 2. The systematic +1 wedge — the dataset's most important structural fact

Pooling all regimes (h==22 rows, n=2,648 city-days), settled_E vs **FULL-DAY-OBS-MAX**:

| diff (settled − obs-day-max) | days | share |
|---|---|---|
| −3 … −1 (settled BELOW something public showed all day) | 4 | **0.16%** |
| 0 | 977 | 36.90% |
| **+1** | **1,391** | **52.53%** |
| +2 | 246 | 9.29% |
| ≥ +3 | 8 | 0.35% |

The single most probable outcome is **final exceeds EVERY public METAR reading of the whole day by
exactly 1°F (52.5%)**, and settlements equal-or-above the public max happen on 99.84% of days.
This is not primarily an Aug-14/TWC-switch effect: the pre-TWC (NWS-settled) era shows the same
shape (NY h=22 pre-TWC: meanG +0.66°, E==RM 43%). Plausible contributors (unresolved here):
sub-hourly true peaks between hourly samples; The Weather Company's continuous-instrument value
chain vs airport-style METAR rounding/instrumentation; convention differences. The 4 negative-
side days are worth an individual look before ever risking capital against this pattern.

### 3. What this means for tradability (careful — still zero evidence about prices)

A naive observation-trader believing "the afternoon METAR max IS the day's high" would be wrong
~63% of the time, biased exactly −1°F. The actual conditional object to estimate/practice is a
near-two-point distribution `{RM+k, k∈{0,1,2}}` with city-dependent weights that STABILIZE hours
before close — with an extraordinarily skewed left tail (negative outcomes ≈ never): risk-asymmetry
structure, not point prediction, is what live trading must harvest. Whether market prices already
price this two-point structure efficiently is exactly what data/s4-maker-switch-join work may test — but ONLY
after run 21 ends and Study 4 scores once (11-27), per `CAPTURE_DATA3.md`.

Per-city h=22 differences worth respecting in future designs: Chicago/KMDW converges hardest
(E==RM 55%), NY/East-coast cities sit near the pool average, warm-climate inland sites (AUS, TDAL,
ATL) retain longer right tails (afternoon-warmup fronts).

## Interpretation guardrails

1. **Sampling-bias floor, not zero:** the "+1 mode" IS the sampling-vs-official-value wedge — until
   its per-city causes are understood (obs.py's 60s cadence + NWS-feed cross-checks exist precisely
   for this), do not treat ±1° structure as pure tradable signal; treat it as the CALIBRATION OBJECT
   any Study-5 rule must first reproduce out-of-sample before deployment talk.
2. **State-at-h semantics:** checkpoints froze on the first observation AT/after local-std hour h;
   KNYC-class stations report near :51 past each hour, so "h" effectively includes ~50 min more
   information than a strict top-of-hour cut. Any prereg'd rule using live obs must define its own
   information cutoff timestamps explicitly.
3. **The gap alone proves nothing about profit.** Turning this structure into money requires showing
   *market prices* under-react to these SAME public observations (join forbidden on data/s4-maker-switch until
   Study 4 scores; then data/s4-maker-switch becomes Study-5 DISCOVERY; then fresh prereg + fresh capture for any
   claim). Nothing here reopens runs 15/16; do not tune them against these results.
4. 338 candle files were skipped as EV-empty (old December-2025 vintage); sample sizes above use
   the 2,648-event clean subset only.

## Design consequences harvested for the future Study-5 pre-registration

1. **Model settle-given-RM(h) explicitly as a discrete distribution over {RM, RM+1, RM+2,...}** with
   city × hour × weather-condition (e.g., obs rate-of-change) conditioning — NOT as "predict E".
   Predefine target calibration metrics (e.g., log-loss vs the two-point null with per-city base rates
   measured here) BEFORE scoring any price-reaction question.
2. **The left tail asymmetry is the candidate edge territory**: if option-like strike payoffs react
   symmetrically to a fundamentally asymmetric residual-distribution, that's where mispricing would
   hide — but verify via preregistered rules on fresh data, sized to detect effects of scale visible
   in run-17/run-23 economics (cents-per-contract level), NOT big imagined wins.
3. Pick hour cutoffs where information has frozen but retail flow hasn't (data/s4-maker-switch will show that join);
   candidate band from today's tables: h_local ≈ 14–17 (late enough for stabilization, early enough
   that ~6-8h of quote-time remains before 23:59 close; NY/MIA/LAX best frozen-by-h≈15-16 profile).
4. Use obs.py's dual public feeds (METAR 60s + NWS 300s) to measure sub-hourly wedge contributions:
   does a 60-second observer see peaks the hourly IEM history misses? This directly decomposes
   discovery-fact #2 into (a) sampling-interval component vs (b) TWC-instrument-convention component.
5. Consider starting with the highest-convergence series only (CHI/KMDW-type regime, fewest degree-
   buckets) as the cleanest laboratory for a first price-efficiency test.

## Reproduction

```bash
python3 -I analysis/gapstudy_discovery.py            # cached METAR under forecast/gapstudy/
# add --refetch to re-pull IEM station history; outputs appended nothing; rerun is idempotent
```

Runtime ~1 min cold. Sources: forecast/candles/*.json (in-repo, frozen); IEM ASOS service
(mesonet.agron.iastate.edu, public NOAA-funded).
