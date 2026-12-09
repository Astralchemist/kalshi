# Kalshi research: daily-high temperature markets

A public record of trying to find a real, cost-clearing edge in Kalshi's daily-high temperature markets — and
mostly failing. Every hypothesis was pre-registered and frozen before the data that tested it was seen; every
result, including the negative ones, is kept. The point of publishing is the method, not a secret: with no edge to
protect, the code and the record are the artifact.

**Status: no configuration found here clears its own friction.** Read `docs/findings/` and `RUNS.md` before
trusting any number. The current live studies (LP3, LP4) are running; their verdicts are not in.

## See it for yourself

The interactive charts are in `viz/` — plain HTML + SVG, no build step, no internet required. To run them locally:

```bash
cd viz && python3 -m http.server 8765 --bind 127.0.0.1
```

Then open:
- **http://localhost:8765/charts.html** — the replication charts (DISC vs HOLD scatter, single-factor bars, forest plot of top repeating cells)
- **http://localhost:8765/index.html** — the FINOS Perspective table/pivot explorer over 1,382 cells and 88,007 trades

From a remote machine, tunnel first: `ssh -L 8765:127.0.0.1:8765 <user>@<server>`.

The replication charts read only `viz/data/cells.csv`, which is committed, so they work offline; they are also published at
**https://astralchemist.github.io/kalshi/**. The table explorer also needs `viz/data/trades.csv`, which is **not**
committed: it is per-trade Kalshi data, and Kalshi's data terms do not allow redistributing it. Regenerate it locally
before opening the explorer: `EXPORT=viz/data PRE=1 python3 -I analysis/confluence_explore.py` (needs the
`data/s2-yes-side` capture). The vendor dependencies (FINOS Perspective 3.1.3) are local in `viz/vendor/`.

Screenshots of what you'll see are in `viz/screenshots/` — the summary tiles, the DISC vs HOLD scatter, the single-factor bars, the forest plot, and the table explorer.

## How this repo grew (read in this order)

The directory names are chronological, and the history is the interesting part:

1. **Premise** (`docs/premise/`) — the original question and the cost structure that framed it.
2. **Study 1, orderflow** (`recorders/`, `analysis/`, `docs/findings/01–05`, data in `data/s1-orderflow/`) — a
   markout/segmentation pass on a 24h capture. The "orderflow leak" hypothesis did not replicate.
3. **Study 2, YES-taker-only** (`studies/02-yes-side/`, data in `data/s2-yes-side/`) — pre-registered, 7-day
   holdout. **Rejected.**
4. **Study 3, forecast vs market** (`forecast/`) — pre-registered.
5. **Study 4, maker switch** (`studies/04-maker-switch/`, data in `data/s4-maker-switch/`) — pre-registered.
   **Confirmed** on mark-to-mid, then shown too small to clear realistic fills.
6. **LP1 / LP2 live paper** (`studies/05-live-paper/`, data in `data/lp1`, `data/lp2`) — two live-paper engines.
   Both closed with no edge.
7. **LP3 / LP4** (`studies/07-lp3-wedge/`, `studies/08-lp4-ladder/`, data in `data/lp3`, `data/lp4`) — the current
   live studies (boundary-strike wedge hold-to-settle; ladder-set).

`RUNS.md` is the run-by-run ledger. `docs/findings/` is the written record. `docs/reference/` holds the legal
notes, the postmortem and the open questions. `CONTRIBUTING.md` states the pre-registration house rules.

## Layout

```
docs/         premise · findings · reference · raw-outputs · RUNS/DATA_* (the record)
recorders/    capture code          analysis/   analysis code
forecast/     Study 3 code + data   studies/    one dir per pre-registered study (prereg, evaluator, hashes)
ops/          systemd units, status scripts       tools/   dashboards, data fetch/validate
data/         all tapes: s1-…-s4-… (studies), lp1…lp4 (live paper); old names kept as symlinks
dashboard/ viz/   the live desk and the exploratory charts
```

Raw tapes are not committed (too large); `DATA_MANIFEST.tsv` records their sizes, counts and hashes, checked by
`tools/validate_data.py`. License: MIT (`LICENSE`).

## Re-examination 2026-12-07 (read this first)

Everything here was read-only against the engines and tapes. New code and outputs live in `~/lp1-view-build`.

### 1. The closure lab priced exits backwards
`analysis/closure/shadow_filter_lab.py` `exit_px` returns the **ask for a LONG** and the **bid for a SHORT**. The
frozen evaluator (`studies/05-live-paper/prereg_eval_v2.py:86`) and the desk (`tools/dashserv_v2.py:77`) do the opposite, which is
right: the fills prove it (SHORT fills sit at the ask 3,126 times vs 379 at the bid; LONG at the bid 1,744 vs 246 at the
ask), and getting out means paying the other side. The bug gave every fill the spread back for free.

| On the closure's 9,331 CROSS30 fills | closure doc (bug) | correct |
|---|---|---|
| gross ¢/ct | +1.56 | **−0.42** |
| fee ¢/ct | 1.25 | 1.24 |
| net, perfect fills | +0.31 | **−1.66** |
| net, 1¢ exit slippage | −0.69 | **−2.66** |

The frozen LP2 evaluator on the same window agrees: −1.62 to −1.69¢/ct in every tier, 95% CIs entirely below zero.
The "+1.8¢/ct best cohort (far-touch, mid exit)" cannot be reproduced: its code was never saved, and the stated
definition gives −3.4¢/ct on the same 565 fills. A "wide-spread" lead found on 12-07 (+2.5¢/ct) was this same bug;
it was caught by a pre-registration dry run before anything was frozen. `10-closure.md` and RUNS row 47 still
carry the old numbers.

### 2. LP2 (cross exit): no edge, three independent ways
Frozen evaluator (above); corrected lab; and a maker-exit simulation on real prints (rest the exit on the far touch,
cross only on timeout): negative at 30 s and 60 s under either queue assumption; the only positive cell is a 300 s exit
with first-in-queue, +0.36¢/ct [−0.35, +0.76], not significant.

### 3. Two bugs in LP1's frozen Dec 27 evaluator (`studies/05-live-paper/prereg_eval_lp.py`, not fixed)
- **Line 81, operator precedence.** `A if isy else (B if win is not None else None)`: every **unsettled short is
  booked as a win**. On 2026-12-07 the interim readout showed +15–18¢/ct and "capital-commit-grade YES" for all
  tiers; the settled-only figure was ≈+2¢/ct.
- **Line 205.** P1 gates on the point estimate `exp >= .35`, not on the CI lower bound the prereg text requires
  (flagged as B1 in run 43; A3 fixed the bootstrap scale but not the gate).
Any Dec 27 scoring needs a dated amendment first, or should be superseded by section 5.

### 4. Realistic fills (`fillsim.py`, `fillsim2.py`)
Both engines' paper rule is `q = min(0.10 × displayed depth at the touch, print size)`: on any real depth that is the
**whole print**. Kalshi matches price-time priority, so the simulator rests an order at the touch **behind all displayed
size** and fills it only after the queue ahead trades, or when a print goes through its price. Same tape, gate, tiers
(LP1 caps), and fees for both engines; only the exit differs. Cancels ahead of us are unknown and bracketed
(cons: never advance us; mod: pro rata). Gate rebuilt from books with `papermaker.py`'s rule matches LP1's logged
decisions on **99.47% of 110,548 prints**. The engine saw prints a median **6.6 s** late; older tapes use `ct + 6.58 s`
so all tapes are timed the way the engine saw them.

### 5. LP1 over 24 settlement days (Nov 5–13, Nov 20–26, Nov 27–Dec 5)
Settlements: `forecast/events.jsonl`, `forecast/gapstudy/ev3.jsonl`, `data/lp1/evALL.jsonl`, plus 294 markets fetched
read-only on 12-07 (`~/lp1-view-build/settle_data2.jsonl`). The rebuild reproduces LP1's own paper numbers on its tape
(+2.81/+2.11/+1.98 vs the engine's +2.72/+2.07/+1.95¢/ct).

| T2500, ¢/ct, hold to settle | Nov 5–13 | Nov 20–26 | Nov 27–Dec 5 | all 24 days (95% CI by day) |
|---|---|---|---|---|
| LP1 paper rule | −0.98 | +0.92 | +1.98 | **+0.47** [−1.33, +2.47], 13/24 days won |
| real queue, back of line, capital locked to settlement | −3.83 | −12.62 | +1.34 | **−5.25** |
| real queue, 1¢ better than the touch (front of line) | −0.64 | −8.08 | +0.79 | **−2.60** |
| front of line + 2 s latency | −2.52 | −9.23 | −2.03 | **−4.58** |

T600 and T1000 tell the same story (paper +0.34 / +0.33¢/ct, CIs ≈ [−2, +2.7]). The gate was designed (Study 4
discovery) and confirmed (run 27) on the older weeks, so failing there is strong evidence. Waiting in the queue cuts
volume to ~2–3% of paper when capital is locked until settlement, and the fills it does get are worse (adverse
selection): with capacity freed at 300 s (diagnostic only) the per-contract edge drops from ~+2.0 to ~+1.4¢ on LP1's
own tape and to ≈0 over 24 days.

### 6. Entering just before close
At 10 s before close (also 60 s, 5 min, 1 h), taking the favourite at the touch: only **4 of 524** markets had a
two-sided book; 186 were already pinned (no ask below 100¢ / no bid above 0¢), 65 locked or odd, and 269 had no recent
snapshot (recorders stopped polling before close). The handful of trades made ~+1¢/ct: nothing to scale. Close time =
event date 00:00 UTC + 30 h (NY, MIA, ATL, BOS), 31 h (CHI, AUS, DAL), 33 h (LAX) in Nov–Dec 2026; matches all 324 known.

### 7. What this means
No configuration tested here (cross exit, hold to settle, front of queue, near close) has a positive edge with
realistic fills and all costs. The one remaining idea in the notes, the +1°F settlement wedge on boundary strikes
(finding 8), is a forecasting edge, not a market-making one, and LP1 lost on boundary strikes (−2.5¢/ct). With no edge
to protect, open-sourcing the code and method (no raw Kalshi data) is not a give-away.

### Tools and artifacts (`~/lp1-view-build`)
`fillsim.py` (FIFO sim, LP1 tape), `fillsim2.py` (three tapes, rebuilt gate, paper/join/improve/latency),
`paper_ref.py`, `pool.py` → `pooled.json`, `maker_exit_sim.py`, `nearclose.py` → `nearclose.json`, `build_compare.py`.
Dashboard additions: LP1 desk rebuilt from `dashboard/lp1-archive` and served at `/lp1/` (daemon: user unit
`kalshiP-dash1`, `tools/dashserv.py` on `data/lp1`), the **Compare** view at `/compare/`, and a desk toggle injected into
the built pages. `npm run build` in `dashboard/` wipes `dist/lp1`, `dist/compare` and the toggle; rebuild LP1 with
`~/lp1-view-build` (`npx vite build`) and Compare with `python3 build_compare.py`.

Three studies, all in this repo. **Start with `RUNS.md`**: it lists every capture, analysis and scoring run with
its status. Data checks are in `DATA_VALIDATION.md` (re-run with `python3 -I tools/validate_data.py`).

| Study | Where | Status (2026-11-08) |
|---|---|---|
| 1. Orderflow / market making (Sept run + Nov 24h rerun) | `docs/premise` `recorders` `analysis` `docs/findings` `docs/raw-outputs` `docs/reference`, data in `data/s1-orderflow/` | done |
| 2. YES-taker-only maker rule, pre-registered | `studies/02-yes-side`, 7-day capture into `data/s2-yes-side/` | capture running until 11-13 06:09 UTC, holdout sealed |
| 3. Forecast vs market, pre-registered | `forecast/` | candle download running, then a single `compare.py` run |

Not in git (too big, or still being written): `data/`, `data/s2-yes-side/`, `forecast/{candles,fcst,cli,events.jsonl}`, logs.
Their sizes, row counts and hashes are recorded in `DATA_MANIFEST.tsv`. Systemd units are in `ops/`
(installed copies live in `~/.config/systemd/user/`). Health: `ops/status2.sh`.

---

## Exploratory: confluence scan and visualisation (2026-11-18, not evidence)

> **Not evidence.** The scan ran on `data/s2-yes-side` *after* the Study 2 holdout had been scored (run 16), so the holdout
> is spent. Anything below that looks promising is a candidate for a **new** pre-registration and a fresh capture,
> and nothing more.

### What the experiment was

Study 2's pre-registered YES-taker-only maker rule was **REJECTED** on the sealed holdout (run 16,
`docs/raw-outputs/yes_side_holdout_20261118_1829.txt`). Afterwards, `analysis/confluence_explore.py` asked a broader
question of the same 7-day capture: is there any *confluence*, a combination of trade conditions, under which the
resting maker reliably earns money?

- **Metric.** Maker P&L 300s after each trade, in ¢/contract, gross of fees. It is what the resting side earned against
  the mid 300s later; + means the maker wins. Only two-sided books (0 < bid < ask < 1) are used.
- **Factors.** The scan cuts trades by 10 factors: taker side, mid-price band, spread, hour band, city, lead
  (same-day vs before-day), trade size, book imbalance, momentum, and recent-trade burst. It scores every single
  factor, every pair, and every triple that includes side. That gives **1,382 cells** over **88,007 trades** and
  **64 events**.
- **Split.** Each cell is scored separately in **DISC** (the first 4 days) and **HOLD** (the last 3 days). It also
  gets an event-cluster bootstrap 95% CI on the pooled 7 days.
- **"Repeats" rule.** A cell repeats when both halves have ≥ 200 trades, both have the same sign, and the pooled CI
  excludes 0. The CIs are per cell and not corrected for multiple testing.
- **No look-ahead.** `PRE=1` builds features from the last book strictly *before* each trade. Without it the script
  uses the book at or after the trade, which leaks post-trade information. The charts below use the `PRE=1` run.

Outputs: `docs/raw-outputs/confluence_explore_pre_20261118.txt` (`PRE=1`, the one visualised) and
`docs/raw-outputs/confluence_explore_20261118.txt` (post-trade books).

### What it aimed to accomplish

The scan is a hypothesis generator, not a test. After a single-rule pre-registration failed, the aim was to find out
whether a maker edge survives anywhere in a narrower slice of the market, and which slices deserve a new
pre-registration. Splitting each cell into DISC and HOLD was a cheap internal consistency check: a real edge should
show the same sign in both halves. Because the holdout was already used by run 16, a passing cell here is still not
confirmation.

### What the data shows

![Summary numbers](viz/screenshots/01-summary-tiles.png)

- **There is no overall edge.** Across all trades, maker P&L is +0.15¢ with CI [−0.09, +0.34].
- **528 of 1,382 cells "repeat"** (475 maker+, 53 maker−), against about 69 expected by luck at 5%. That count is
  misleading: the cells are nested (most are subsets of others), so one real or spurious effect shows up in dozens
  of cells.

![DISC vs HOLD scatter](viz/screenshots/02-disc-vs-hold-scatter.png)

- **Replication is weak.** A cell's DISC result barely predicts its HOLD result (r = 0.25). If the edges were real,
  the dots would follow the dashed y = x line; instead they form a mostly round cloud around 0.

![Single factors, DISC vs HOLD](viz/screenshots/03-single-factors.png)

- **Single factors.** `side = no` repeats at about +0.30¢, but its CI only just clears 0. `side = yes` flips sign
  (DISC +0.27, HOLD −0.16), which is consistent with run 16's rejection. Mid-price in the wings (< .10 and > .90),
  2–3c spreads, takers hitting the thick side of the book, fading or flat momentum, CHI and LAX, and the 06–14 and
  21–23 UTC hour bands also repeat. Others flip sign between halves: MIA, NY and BOS, the 0.35–0.65 centre, ≥ 4c
  spreads, and 15–17 UTC.

![Strongest repeating cells](viz/screenshots/04-forest-top-repeating.png)

- **The top cells.** The strongest repeating cells are the same few ingredients recombined: NO side, mid above .90,
  a 3c spread, fading momentum, and takers hitting the thick side. Many rest on only 15–17 events. These are the
  candidates for a new pre-registration, to be tested on fresh data with the rule fixed in advance.

![Table explorer](viz/screenshots/05-table-explorer.png)

### How to reproduce and view it

```bash
EXPORT=viz/data PRE=1 python3 analysis/confluence_explore.py      # writes viz/data/{trades,cells}.csv
cd viz && python3 -m http.server 8765 --bind 127.0.0.1               # serve locally
# from your own machine:  ssh -L 8765:127.0.0.1:8765 <user>@<server>   then open:
#   http://localhost:8765/charts.html   the replication charts above (plain SVG, no dependencies)
#   http://localhost:8765/index.html    the FINOS Perspective table/pivot explorer over cells and all 88k trades
```

`viz/vendor/` holds a local copy of FINOS Perspective 3.1.3 (from jsDelivr), so the pages work without internet
access. The screenshots in `viz/screenshots/` were taken from these pages in headless Chrome.

---

## Legitimacy & economics audit (2026-11-20, exploratory — runs 22–24)

> **Not evidence** (post-hoc on spent data/s2-yes-side + public-documentation research), but it answers the
> "is this legitimate, grey or black?" question with citations: read
> `docs/findings/07-legitimacy-and-feasibility-study.md`. Short version: everything this repo does
> as-implemented is **legitimate (✅ HIGH confidence)** — automated API trading is affirmatively
> permitted (Rulebook v1.32 Rule 5.4), makers trade free on KXHIGH series, and Kalshi *pays*
> liquidity programs ($1–$1,000/day LIPs, snapshot-scored, ending Jan 1 2027) for exactly the
> resting-maker behavior Studies 2–5 test. Grey items are hygiene-listed (third-party profile
> scraping, future raw-data publication needs consent under Rule 11.1(b), paid weather-feed ToS
> checks). Black areas are named by rule text with real enforcement precedents on Kalshi markets
> (Rule 5.17 spoof/wash/self-match; Rule 5.19(f) multi-account aggregation closed; MNPI bans at
> series level; CFTC/Kalshi penalties $35k–$71k–$172k in 2026) — all documented as avoid-by-design,
> none engaged. Economics replay (`exp_economics_20261120.py`) found contract-weighting flips
> run-17's top NO-wing cells negative while YES-side holds positive post-hoc — the strongest new
> design lesson for whatever Study 5 pre-registers next.
>
> **Run #25 (Study 5 discovery lane, same day):** comparing public METAR observations with settled
> values only (no prices/trades touched — legal pre-scoring per `CAPTURE_DATA3.md`) found that
> the preliminary-vs-final gap **condenses into a stable {+0,+1,+2} lottery after ~3pm local**,
> that settled = observed-day-max **+1°F is the single most common outcome (52.5% of 2,648
> city-days; E==obs-max only 36.9%)**, and settlements below some public reading are nearly
> nonexistent (0.16%). Details: `docs/findings/08-gapstudy-discovery.md`, raw tables in
> `docs/raw-outputs/gapstudy_20261120.txt`.
>
> **Study 4 SCORED 2026-11-27 (run 27): CONFIRMED, P1–P4 all PASS.** The maker quoting switch
> ("off when the taker chases or hits the thin side") earned **+0.995¢/contract** on ON-trades
> (cluster95 [+0.788,+1.181], n=28,336, 57 events) vs +0.379¢ OFF — the switch itself adds
> **+0.616¢ [+0.122,+1.134]** — with 7/7 daily blocks positive, 1c-spread subset +0.604¢
> (n=12,576), and contract-weighted mean **+1.111¢** (no small-trade inversion). Per the frozen
> prereg this justifies a **small live test / paper-quote simulation, not capital**; latency of the
> quote-pull remains unmeasured. Verbatim output:
> `docs/raw-outputs/maker_switch_scored_20261127.txt`. With Study 4 scored, data/s4-maker-switch joins open for
> Study-5 discovery work (obs ↔ trades/prices), which needs its own pre-registration before any
> further claim.
>
> **Currently running: LP1 live-paper three-tier study** (`studies/05-live-paper/`, launched 2026-11-27
> 13:51 UTC, zero money, **Dec 27 verdict** per frozen P1–P6 criteria; three notional accounts
> T600/T1000/T2500 = 80/400/1000ct caps, dual SWEEP/PROPT independent fill bands, NO HALTS by
> design — Christmas week observed raw, halt ladder runs as virtual telemetry. Bonus tape to
> Jan 4 regardless of verdict date). Monitoring: `systemctl --user status kalshiP-paper` ·
> `tail -f data/lp1/paper.log` · RUNS #32–33.
>
> **LP1 Dashboard (run 34, same day):** live trading-desk UI at `http://127.0.0.1:8788`
> (from your machine: `ssh -L 8788:127.0.0.1:8788 <user>@server`). Vite+React+TS under
> `dashboard/` with shadcn-primitive components (cva + Radix), KokonutUI motion pieces and
> ReUI four-band dashboard patterns on an OpenSea-style neutral dark token ramp; snapshot
> generator daemon `tools/dashserv.py` tails the engine tapes every 5s into an atomic
> `snapshot.json`. Units: `kalshiP-dash` (generator) · `kalshiP-dashsrv` (web). Shows capital
> base per tier (lock $ vs notional deposits, worst-case posting, capacity meters),
> contracts accumulated, realized-settle P&L (accrues after each morning's EV fetch) plus
> MID-now telemetry, gate health, event exposure & market mids tables, engine pulse rings,
> regime chip, verdict countdown. Realized numbers remain frozen-criteria territory
> (`studies/05-live-paper/prereg_eval_lp.py`, Dec 27 ≥14:00 UTC) — the desk is telemetry, never evidence.

---

## Study 1 (original README, September 2026)


Feasibility study: can inventory-skewed market making on Kalshi's daily-temperature
complex clear its own adverse selection?

- **Run date:** 2026-09-21, 14:51 → 19:07 UTC
- **Status:** incomplete — 3.2h of a planned 24h capture (13%)
- **Outcome:** thin positive edge conditional on fast flatten; original hypothesis refuted
- **Raw capture data:** LOST (see `docs/reference/postmortem.md`)

## Contents

- **docs/premise/** — the original question and the cost structure that framed it
  - `question.md` — what we set out to test, and how the question mutated
  - `cost-structure.md` — fees, breakeven edge, why the obvious plays don't clear
- **recorders/** — data collection (recovered from transcript)
  - `rec3.py` — threaded orderbook + trade recorder
  - `xsec.py` — cross-section snapshot sampler
- **analysis/** — analysis passes (recovered from transcript)
  - `leaks2.py` — markout, segmentation, depth-withdrawal, quote coupling
  - `anchors.py` — implied temperature distributions, trend, cooldown windows
  - `fills.py` — leg co-arrival, complete-set and dual-hedge viability
- **docs/findings/** — what the data said
  - `01-markout.md` — the core result, by horizon
  - `02-segmentation.md` — where the edge actually lives
  - `03-negative-results.md` — the hypothesis that died
  - `04-structured-routes.md` — complete sets, dual hedge, delta-neutral, the loop
  - `05-economics.md` — translating edge into dollars
  - `11-data-presentation-inconsistencies.md` — live-API semantics our code got wrong (taker-side orientation, T-strike tails, book ordering); re-score tool included
  - `12-divergence-map.md` — the system of venue-vs-naive-model divergences, which side of each pays, and why LP1/LP2 sat on the losing side
- **docs/raw-outputs/** — verbatim tool output, timestamped
- **docs/reference/**
  - `postmortem.md` — how the data was lost, what to change
  - `open-questions.md` — what a rerun would need to settle

## The one-paragraph version

Maker breakeven is 0.50¢ (the half-tick earned). Measured adverse selection came in
at 0.220¢ at a 30s horizon and 0.531¢ at 300s — so a maker who flattens inside two
minutes keeps roughly half the tick, and one who takes five minutes is underwater.
The edge concentrates hard: making against YES-takers is free (−0.041¢) while NO-takers
cost 0.735¢, and the wings are safe while the 0.35–0.65 centre is toxic at 0.871¢.
The original premise — a detectable orderflow leak — did not replicate. At 13% of
intended sample none of the four horizons met the stability target, so the direction
is consistent but the magnitude is not settled.
