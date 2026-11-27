# Kalshi research: daily-high temperature markets

Three studies, all in this repo. **Start with `RUNS.md`**: it lists every capture, analysis and scoring run with
its status. Data checks are in `DATA_VALIDATION.md` (re-run with `python3 -I tools/validate_data.py`).

| Study | Where | Status (2026-11-08) |
|---|---|---|
| 1. Orderflow / market making (Sept run + Nov 24h rerun) | `00-premise` `01-recorders` `02-analysis` `03-findings` `04-raw-outputs` `05-reference`, data in `data/` | done |
| 2. YES-taker-only maker rule, pre-registered | `06-prereg`, 7-day capture into `data2/` | capture running until 11-13 06:09 UTC, holdout sealed |
| 3. Forecast vs market, pre-registered | `forecast/` | candle download running, then a single `compare.py` run |

Not in git (too big, or still being written): `data/`, `data2/`, `forecast/{candles,fcst,cli,events.jsonl}`, logs.
Their sizes, row counts and hashes are recorded in `DATA_MANIFEST.tsv`. Systemd units are in `deploy/`
(installed copies live in `~/.config/systemd/user/`). Health: `deploy/status2.sh`.

---

## Exploratory: confluence scan and visualisation (2026-11-18, not evidence)

> **Not evidence.** The scan ran on `data2` *after* the Study 2 holdout had been scored (run 16), so the holdout
> is spent. Anything below that looks promising is a candidate for a **new** pre-registration and a fresh capture,
> and nothing more.

### What the experiment was

Study 2's pre-registered YES-taker-only maker rule was **REJECTED** on the sealed holdout (run 16,
`04-raw-outputs/yes_side_holdout_20261118_1829.txt`). Afterwards, `02-analysis/confluence_explore.py` asked a broader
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

Outputs: `04-raw-outputs/confluence_explore_pre_20261118.txt` (`PRE=1`, the one visualised) and
`04-raw-outputs/confluence_explore_20261118.txt` (post-trade books).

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
EXPORT=viz/data PRE=1 python3 02-analysis/confluence_explore.py      # writes viz/data/{trades,cells}.csv
cd viz && python3 -m http.server 8765 --bind 127.0.0.1               # serve locally
# from your own machine:  ssh -L 8765:127.0.0.1:8765 <user>@<server>   then open:
#   http://localhost:8765/charts.html   the replication charts above (plain SVG, no dependencies)
#   http://localhost:8765/index.html    the FINOS Perspective table/pivot explorer over cells and all 88k trades
```

`viz/vendor/` holds a local copy of FINOS Perspective 3.1.3 (from jsDelivr), so the pages work without internet
access. The screenshots in `viz/screenshots/` were taken from these pages in headless Chrome.

---

## Legitimacy & economics audit (2026-11-20, exploratory — runs 22–24)

> **Not evidence** (post-hoc on spent data2 + public-documentation research), but it answers the
> "is this legitimate, grey or black?" question with citations: read
> `03-findings/07-legitimacy-and-feasibility-study.md`. Short version: everything this repo does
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
> nonexistent (0.16%). Details: `03-findings/08-gapstudy-discovery.md`, raw tables in
> `04-raw-outputs/gapstudy_20261120.txt`.
>
> **Study 4 SCORED 2026-11-27 (run 27): CONFIRMED, P1–P4 all PASS.** The maker quoting switch
> ("off when the taker chases or hits the thin side") earned **+0.995¢/contract** on ON-trades
> (cluster95 [+0.788,+1.181], n=28,336, 57 events) vs +0.379¢ OFF — the switch itself adds
> **+0.616¢ [+0.122,+1.134]** — with 7/7 daily blocks positive, 1c-spread subset +0.604¢
> (n=12,576), and contract-weighted mean **+1.111¢** (no small-trade inversion). Per the frozen
> prereg this justifies a **small live test / paper-quote simulation, not capital**; latency of the
> quote-pull remains unmeasured. Verbatim output:
> `04-raw-outputs/maker_switch_scored_20261127.txt`. With Study 4 scored, data3 joins open for
> Study-5 discovery work (obs ↔ trades/prices), which needs its own pre-registration before any
> further claim.
>
> **Currently running: LP1 live-paper three-tier study** (`08-prereg/`, launched 2026-11-27
> 13:51 UTC, zero money, **Dec 27 verdict** per frozen P1–P6 criteria; three notional accounts
> T600/T1000/T2500 = 80/400/1000ct caps, dual SWEEP/PROPT independent fill bands, NO HALTS by
> design — Christmas week observed raw, halt ladder runs as virtual telemetry. Bonus tape to
> Jan 4 regardless of verdict date). Monitoring: `systemctl --user status kalshiP-paper` ·
> `tail -f datap/paper.log` · RUNS #32–33.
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
> (`08-prereg/prereg_eval_lp.py`, Dec 27 ≥14:00 UTC) — the desk is telemetry, never evidence.

---

## Study 1 (original README, September 2026)


Feasibility study: can inventory-skewed market making on Kalshi's daily-temperature
complex clear its own adverse selection?

- **Run date:** 2026-09-21, 14:51 → 19:07 UTC
- **Status:** incomplete — 3.2h of a planned 24h capture (13%)
- **Outcome:** thin positive edge conditional on fast flatten; original hypothesis refuted
- **Raw capture data:** LOST (see `05-reference/postmortem.md`)

## Contents

- **00-premise/** — the original question and the cost structure that framed it
  - `question.md` — what we set out to test, and how the question mutated
  - `cost-structure.md` — fees, breakeven edge, why the obvious plays don't clear
- **01-recorders/** — data collection (recovered from transcript)
  - `rec3.py` — threaded orderbook + trade recorder
  - `xsec.py` — cross-section snapshot sampler
- **02-analysis/** — analysis passes (recovered from transcript)
  - `leaks2.py` — markout, segmentation, depth-withdrawal, quote coupling
  - `anchors.py` — implied temperature distributions, trend, cooldown windows
  - `fills.py` — leg co-arrival, complete-set and dual-hedge viability
- **03-findings/** — what the data said
  - `01-markout.md` — the core result, by horizon
  - `02-segmentation.md` — where the edge actually lives
  - `03-negative-results.md` — the hypothesis that died
  - `04-structured-routes.md` — complete sets, dual hedge, delta-neutral, the loop
  - `05-economics.md` — translating edge into dollars
- **04-raw-outputs/** — verbatim tool output, timestamped
- **05-reference/**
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
