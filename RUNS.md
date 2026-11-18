# Run ledger: Kalshi daily-high temperature markets

Every capture, analysis pass and scoring run, oldest first. Numbers are only the ones written in the cited files. To
check the data, run `python3 -I tools/validate_data.py` (see `DATA_VALIDATION.md`).

Status legend: **done**, **running**, **sealed** (frozen, not scored yet), **lost**.

## Study 1: orderflow / market making (Sept 2026, original)

| # | When (UTC) | What | Code | Data | Output | Status / verdict |
|---|---|---|---|---|---|---|
| 1 | 2026-09-21 14:51–19:07 | First 24h capture, cut short at 3.2h (13%) | `01-recorders/rec3.py`, `xsec.py` | session scratchpad | `04-raw-outputs/*__20260921T*.txt` | **lost**: data swept with /tmp (`05-reference/postmortem.md`). Results kept only as text outputs |
| 2 | 2026-09-21 | Markout, segmentation, anchors, fills, delta-neutral, loop | `02-analysis/leaks2.py`, `anchors.py`, `fills.py` | run 1 | `03-findings/01–05`, `04-raw-outputs/` | done. The original "orderflow leak" hypothesis did not replicate (`03-findings/03-negative-results.md`) |

## Study 1 rerun: 24h capture (Nov 2026)

| # | When (UTC) | What | Code | Data | Output | Status / verdict |
|---|---|---|---|---|---|---|
| 3 | 2026-11-05 04:22 → 11-06 04:22 | 24h rerun capture (systemd `kalshi-rec3`, `kalshi-xsec`) | `01-recorders/*` | `data/` | `data/rec3.log` ("DONE books=787897 trades=27996 err=0") | done. This is **seen** data and may be used for discovery only |
| 4 | 2026-11-05 05:38 → 11-06 04:09, every 2h | Checkpoint analysis (`kalshi-analysis.timer`) | `02-analysis/leaks2.py`, `anchors.py` | `data/` | `data/checkpoints/*`, `data/leaks_history.jsonl` | done |
| 5 | 2026-11-06 05:47 | Final passes on the 24h data | `leaks2.py`, `anchors.py`, `fills.py` | `data/` | `data/final/{leaks2,anchors,fills}.txt` | done. Source of the YES/NO-taker asymmetry quoted in `06-prereg/PREREGISTERED_yes_side.md` |
| 6 | 2026-11-06 09:40–09:59 | **Unplanned:** rec3 restarted in `data/` and appended about 20 min of rows | rec3.py | `data/` | `data/rec3.log` ("resumed_trades=27996") | Found by validation on 11-08. These rows came after run 5, so none of its results include them |

## Study 2: YES-taker-only maker rule (pre-registered, 7-day holdout)

| # | When (UTC) | What | Code | Data | Output | Status / verdict |
|---|---|---|---|---|---|---|
| 7 | 2026-11-06 06:07–06:09 | Pre-registration frozen before any data2 rows | `06-prereg/PREREGISTERED_yes_side.md`, `prereg_eval.py`, `CAPTURE_7D_SPLIT.md` | none | `06-prereg/capture7d.sha256` | frozen (see the integrity notes in DATA_VALIDATION.md) |
| 8 | 2026-11-06 06:09 → 11-13 06:09 | 7-day capture (`kalshi2-rec3`, `kalshi2-xsec`) | `01-recorders/*` (hash-checked) | `data2/` | | **running**. Discovery is [T0, T0+4d), holdout is after that and **sealed** |
| 9 | 2026-11-08 12:44 | Discovery-window markouts (holdout not read) | `02-analysis/discovery_markout.py` | data2, ts < T0+4d | `04-raw-outputs/discovery_markout_1108_1244.txt` | done, discovery only, no verdict |
| 10 | 2026-11-08 13:14 | Bucket-sum consistency / taker arbitrage | `02-analysis/bucket_sum.py` | data2 xsec, discovery window | `04-raw-outputs/bucket_sum_1108_1314.txt`, `03-findings/06-bucket-sum.md` | done: "no taker arbitrage after fees" |
| 11 | 2026-11-13 06:20 (scheduled) | Reminder that the capture finished and the holdout is ready to score | `deploy/capture_done.sh` (+ `kalshi-capture-done.timer`) | | `READY_TO_SCORE.md` | fired; scored as run 16 |
| 16 | 2026-11-18 18:29 | **The one** pre-registered scoring of the YES-taker-only rule on the sealed holdout (ts >= 2026-11-10 06:09:53 UTC) | `06-prereg/prereg_eval_holdout.py` (hashes OK just before the run) | data2, holdout only | `04-raw-outputs/yes_side_holdout_20261118_1829.txt` (+ `.stderr`, exit 0, 52s) | **REJECTED** (P1–P4 all FAIL). YES 300s 0.585c, cluster 95% [0.125, 1.206], n=29,268, 34 events; blocks -0.04 / 0.83 / 1.03; NO−YES 0.45 [−0.53, 1.28]; mid 0.35–0.65 2.03c. Rule dropped, not tuned. Contract-weighted −0.18c and the hour/city splits are reported only, holdout-derived, and are not a new hypothesis |

## Study 3: forecast vs market (pre-registered)

| # | When (UTC) | What | Code | Data | Output | Status / verdict |
|---|---|---|---|---|---|---|
| 12 | 2026-11-08 13:17–13:19 | Collect settled events, Open-Meteo previous-run forecasts, NWS CLI highs | `forecast/collect.py` | Kalshi API, Open-Meteo, IEM | `forecast/events.jsonl`, `fcst/`, `cli/` | done |
| 13 | 2026-11-08 13:22–13:23 | Pre-registration and scoring script frozen before any price/forecast comparison | `forecast/PREREGISTERED_forecast_vs_market.md`, `compare.py` | none | `forecast/prereg.sha256` | frozen, hashes OK on 11-08 |
| 14 | 2026-11-08 13:21 → (running) | Hourly candles for 2,986 in-window events | `collect.py candles` | Kalshi API | `forecast/candles/`, `forecast/candles.log` | done 2026-11-08 ~19:56: 2,986/2,986 events, 0 failures in log |
| 15 | 2026-11-09 13:17 | Prereg hashes re-checked OK; `compare.py --selftest` (2,985 events, 5,953 decisions), then the **one** scoring run | `forecast/compare.py` | all of the above | `04-raw-outputs/forecast_vs_market_20261109_1317.txt` | **REJECTED** (P1, P2, P3 all FAIL). Holdout -2.62c/contract, 95% [-3.38, -1.86], n=10,654; discovery -3.24c; null 95th pct -1.84c. Rule dropped, not tuned |

## Data validation runs

| When (UTC) | What | Output |
|---|---|---|
| 2026-11-08 19:38 | `tools/validate_data.py` (first version), every dataset plus hash checks | console; findings in `DATA_VALIDATION.md` |
| each re-run | same, regenerates the manifest | `DATA_MANIFEST.tsv` |
