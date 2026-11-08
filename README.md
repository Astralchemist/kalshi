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
