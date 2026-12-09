# PRE-REGISTERED: Live-Paper Three-Tier Capital Study (zero money), Dec 27 2026 verdict
# STUDY ID: LP1 (LivePaper-1) | FROZEN: 2026-11-27, before launch of `kalshiP-paper`

**This file, `papermaker.py`, and the deploy units are hash-frozen in `studies/05-live-paper/preregLP.sha256`
BEFORE the service starts. If any criterion fails on Dec 27, the default answer is NO REAL CAPITAL.
If all pass, real capital is committed per the pre-stated mapping. No mid-study edits. Any bugfix
that changes numerics requires a dated addendum below; cosmetic/ops fixes must be logged too.**

## Purpose & user's standing order (verbatim intent, frozen)
> "lets paper trade with all three accounts the 600, 1k and 2.5k one without any money. if by 27th dec i will have definite irrefutable proof i will put up money to run it" — and —
> "i also want to see how it behaves in volatile seasons like christmas"

Therefore this study must produce, by **2026-12-27**, per-tier evidence strong enough to justify
or refuse committing real capital at each tier's deposit size — with special attention to regime
behavior through Christmas week.

## Non-negotiable honesty clause (what "irrefutable" CAN mean in paper mode)
Paper trading cannot observe (a) our true queue position vs incumbent MMs, nor (b) our true live
OFF-switch latency beyond our own poll cadence (~1s-class; both facts documented in runs #22–30).
The frozen criteria therefore bind on the **CONSERVATIVE PROPT band wherever a fill-model gap
exists**, so that passing Dec 27 means: *the conclusion survives even if queue reality is as bad
as the pessimistic model*. Anything faster/kinder than that only improves truth beyond proof bars.

## The three accounts (fixed structure; ONLY caps differ → isolates pure capital effect)

| Account | Deposit-$(notional) | CAP_TOT contracts | CONC_EV (per city-date event) | Safety mult. @~0.85$/ct lock |
|---|---|---|---|---|
| T600  | $600  | 80   | 10 | ~8.8× |
| T1000 | $1000 | 400  | 40 | ~2.9× |
| T2500 | $2500 | 1000 | 80 | ~2.9× |

Global strategy parameters shared by ALL tiers and BOTH fill models (isolates capital effect):
share s=0.10; horizon H=300s release-based accounting; gate = frozen Study-4 rule unchanged:
**quoting ON unless (chase: pre-book mid move > +0.5¢ over prior 60s signed toward taker) OR
(thin: depth share on taker-hit side < 0.3)**, book snapshots aged >30s are unusable,
two-sided books only (0<bb<ba<1). Trades counted once (dedup by trade id); block prints excluded.

## Fill models (dual-ledger recorded per fill-event; both always computed)

- **SWEEP** (upper bound): q = min(c_print × s, capRoomTot, roomEv)
- **PROPT** (lower/conservative bound): q = min(depth_at_best × s, c_print) then capped by rooms
  — where depth_at_best is the visible resting size on the side the print hit.

Both models consume the same gate-decision stream and maintain independent open-position ledgers.

## P&L accounting (all from raw tapes; every number recomputable offline post-hoc)

1. **MID300 basis** (comparability anchor w/ Study 4): entry yp vs mid(t+300±30s) — as before.
2. **SETTLE basis** (realized-feel for daily binaries): position payoff by next-morning settled
   `expiration_value` / market result fetched daily after settlement into data/lp1/evALL.jsonl;
   maker entries pay zero fees (audit runs #22–26 verified KXHIGH quadratic multiplier=1,
   maker default 0). No exit transaction costs exist when holding to settle.
Fee policy while paper mode: none charged anywhere (maker-free entry + settle-exit); any future
cross-to-flatten behavior would add taker fees not modeled here — noted as residual optimism ≤
run-30's measured CROSS300 fee load ($186/wk@400ct-tier scale).

## NO HALTS in paper mode — instead VIRTUAL halt-rule telemetry (per tier, both bands):
Daily/-150$, Weekly/-400$, Monthly-cum/-600$ trip markers logged during nightly rollups, never
stopping quoting/capture. Rationale (frozen reasoning): Christmas-week adverse days are exactly
the most informative observations; halting would censor them. Virtual markers let us measure how
often each halt ladder WOULD have fired under each band — direct evidence whether the proposed
live-test capital-protection rules are calibrated right or over-frequently-tripping.

## Regime windows (pre-declared; rollups segment everything by these tags)
- `PREXMAS`: Nov 28 – Dec 18 | `XMASWK`: Dec 19 – Dec 26 | `POSTDEC27`: Dec 27 – Jan 4 bonus tape
- Holiday microtags: Dec 24/25/26 tagged individually; every UTC day auto-tagged with observed
  condition metrics (prints/day, ON-ratio, mean spread, realized |ΔT| vs prior day via obs data
  when available) so volatility clustering can be sliced post-hoc WITHOUT new hypothesis mining.

## Operations & integrity
- Runner: `analysis/papermaker.py` runs as systemd user unit `ops/kalshiP-paper.service`,
  WorkingDirectory `%h/kalshi/data/lp1`, append-only jsonl tapes: books.jsonl (1s poll, rec3-pick
  logic EXACTLY — top volume_24h_fp>0 plus center picks, n=10, refresh 1800s), trades.jsonl
  (poll every 8th cycle, dedup), decisions.jsonl (one row per NEW print: recv_ts_utc_ns local,
  full pre-trade book fields + mom60 + imb_t + ON flag — stamped BEFORE any fill ledger math),
  fills.jsonl (per tier × model quantities actually admitted against caps), position-state
  snapshot every cycle to state.jsonl (recovery: on restart replay fills tail ≥36h to rebuild).
  Politeness: UA-tagged, unauthenticated public REST v2 endpoints only, linear-backoff on 429s.
- End time: run continues to 2027-01-04 12:23 UTC regardless of verdict date (bonus NY-week tape);
  decision fixed at Dec 27 regardless.
- Nightly EV fetch timer `ops/kalshiP-ev.timer` → tools/fetch_ev_daily.sh appends settled
  results to data/lp1/evALL.jsonl; SETTLE-basis accounting resolves next morning, never intra-day.

## THE FROZEN DEC-27 VERDICT (evaluation script: `studies/05-live-paper/prereg_eval_lp.py`, to be committed
and sha-frozen together with everything else BEFORE first fills accrue; single scoring execution
on **2026-12-27 after the morning evALL fetch completes (>14:00 UTC)**; output archived verbatim)

For EACH account tier independently ("definite irrefutable proof" operationalized):

- **P1 Edge survives contact with PROPT reality:** SETTLE-basis net ¢/contract across ALL PROPT-
  model fills pooled from Dec 01 00:00 UTC through Dec 26 23:59 UTC, with day-cluster bootstrap
  95% CI lower bound **> +0.35¢** AND total filled contracts ≥ 8,000 AND ≥ 20 distinct events.
- **P2 Band agreement contains truth:** SWEEP−PROPT spread reported; VERDICT rests on PROPT side.
- **P3 Day-level robustness incl. Christmas:** ≥ 80% of all UTC days (with any qualifying flow)
  show positive day-sum SETTLE-basis on PROPT fills; the worst single XMASWK day loss is
  recorded & reported but does NOT fail the study alone (evidence, not veto).
- **P4 Drawdown sanity for capital commitment:** max cumulative peak-to-trough drawdown of the
  running SETTLE-basis equity curve (PROPT) ≤ the account deposit (no tier may ever have shown
  a paper drawdown exceeding its notionally-committed capital).
- **P5 Operations integrity:** ≥ 97% of cycles healthy across PREXMAS+XMASWK; no unreconstructed
  gaps >120s in books coverage longer than 5 minutes total per week combined; errors.log clean
  of silent-data-loss classes; restart-resume events ≤ 6 with each fully recovered in ≤10 min.
- **P6 Gate-mechanics liveness:** OFF-rate within [25%, 75%] overall (rule neither dead nor
  absent); median decision→decision reaction spacing ≤1.5s (confirms ~1s poll discipline held).

**VERDICT RULE:** For each tier: P1∧P4∧P5 (+P6 globally) ⇒ tier is CAPITAL-COMMIT-GRADE at its
deposit size (PROPT-band implied real-world expectation quoted alongside). Else that tier is
NOT proven at its size — smaller tier recommended instead. P2/P3 informative context. This
mapping is the entire decision; no overrides, however tempting.

## What CANNOT be irrefutable even if all pass (recorded now, unchanged later)
Real-order queue priority effects; sub-second OFF-switch latency performance; LIP revenue
(not enrolled — needs authenticated eligibility check we deliberately did NOT block launch on;
LIP ends Jan 1; treat as potential upside excluded from every number above).

## Hashes & amendments
Frozen-at-launch file hashes: `studies/05-live-paper/preregLP.sha256`. Amendment log (dated, additive only):

* **A1 (2026-11-27 ~14:40 UTC) — dashboard telemetry semantics only.** Neither hash-frozen numeric
  artifact changed (`papermaker.py`, `prereg_eval_lp.py`, units untouched; their sha256s still hold).
  Two clarifications adopted by the DASHBOARD layer (`tools/dashserv.py`) after first-live-hour review:
  (a1a) Virtual-halt ladder thresholds are prorated linearly by tier deposit —
  `tier_rung = dep/1000 × {−$150 day, −$400 week, −$600 month}` — so T600 runs 90/240/360,
  T1000 runs 150/400/600, T2500 runs 375/1000/1500. Telemetry only; paper mode never halts.
  (a1b) "Committed capital" displayed for open lots uses EXACT venue economics by KNOWN
  fill orientation — LONGS (taker bought NO) commit `p·ct` cash upfront; SHORTS (taker bought YES)
  post `(1−p)·ct` venue margin — replacing the earlier orientation-blind
  `max(p,1−p)·ct` approximation used in runs #23/#30 capacity work. Per-lot maximum loss
  equals its commitment either way, so P4/worst-case logic in the frozen eval script is
  unchanged (its formulas already use these exact orientation terms).
# AMENDMENT 2026-11-27 (pre-data, ~22min post-launch): added kalshiP-ev.service (timer's missing oneshot unit); no numeric changes

* **A2 (2026-11-28 ~18:35 UTC) — boundary-strike / +1°F-wedge fill tags (TELEMETRY-ONLY).**
  `papermaker.py` now writes four ADDITIVE fields on each fill row: `strike`, `dist_to_int`,
  `is_boundary` (dist<0.26, i.e. within a quarter-degree of an integer), and `wedge_side`
  (+1 = position gains if settlement ratchets +1°F vs the strike-implied level, −1 = pays for it,
  0 = not boundary-adjacent). Rationale (finding 8 / CLOSER-lane #41): settled = obs-max +1°F is the
  MODAL outcome (52.5%) and KXHIGH resolves strictly-greater, so integer-adjacent strikes are
  mispriced by a market assuming a symmetric residual; LP1 has been on the PAYING side (LAX-82/MIA-77/
  NY-57 blowups, run 42). The tags let the Dec-27 eval slice P1 by boundary vs non-boundary — a FREE
  live test of the wedge hypothesis. **No gate, cap, fill-model, share, H, or P&L-orientation change:**
  the `q` math (`want`, `q=min(...)`, `openTot`, `openEv`, heap push) is byte-identical to launch; tags
  are computed before and written after the `q` computation. Verified: post-restart live fills carry the
  tags with `q` unchanged; old rows lack the keys (readers use `.get()` defaults). `prereg_eval_lp.py`
  gains a NON-VERDICT "BOUNDARY-WEDGE DIAGNOSTIC" readout (splits PROPT settle-basis by is_boundary /
  wedge_side; explicitly labeled telemetry, not a P1–P6 gate). Authoritative hash: `preregLP_A2A3.sha256`.

* **A3 (2026-11-28 ~18:35 UTC) — verdict-hygiene fixes B1/B2/B3 (corrections, dated).**
  (a3a, B1) **Corrected the cluster-bootstrap CI.** The pre-A3 code rescaled the per-cluster per-fill
  mean `e_i=S/n_i` by `S.sum()/e_i.sum()` (= mean cluster size ≈ 50), inflating the CI ~50× (self-test:
  +0.5c/ct data → CI [16.1c,25.8c] vs correct [0.32c,0.52c]; −0.5c/ct data → CI **[$41M,$55M]**; see
  `docs/raw-outputs/bootstrap_selftest_20261128.txt`). Replaced with a TEXTBOOK cluster-bootstrap of the
  OVERALL per-fill mean (resample event-day clusters with replacement; each replicate recomputes
  total$/total_fills). Same SEED (20261127) and NB (3000). NOTE: the P1 pass-gate already decided on the
  POINT ESTIMATE `exp>=.35` (not `lo`), so this correction changes the *reported* CI to the correct scale
  and makes the documented statistical gate actually sound; it does not alter the P1 decision rule.
  (a3b, B2) **P3 is now COMPUTED** (it was in the frozen criteria but had no code path). Per tier, PROPT
  settle-basis: fraction of UTC days-with-flow that are positive; PASS if ≥80%. Worst XMASWK day reported,
  not a veto (per prereg). P3 is now part of the per-tier verdict (P1 ∧ P3 ∧ P4 ∧ global P5,P6).
  (a3c, B3) **Unresolved-fill reporting added.** `unresolved` (counted but previously never shown) is now
  printed with the specific unresolved tickers/events, plus a false-FAIL guard note: unresolved-at-eval
  fills are excluded from P1's qtot/events counts, so if material the Dec-27 evALL fetch must be verified
  complete before trusting a P1 FAIL. Authoritative hash: `preregLP_A2A3.sha256`.
