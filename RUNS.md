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
| 2026-11-27 ~13:35 | data3 post-scoring structural forensics (books-stall census via consecutive-row deltas; trades-inside-stall counts; restart-window boundaries), after run 27 had scored once | findings V12 in `DATA_VALIDATION.md`; no prices/markouts recomputed beyond run 27 |

## Exploratory and Study 4 setup (Nov 2026)

| # | When (UTC) | What | Code | Data | Output | Status / verdict |
|---|---|---|---|---|---|---|
| 17 | 2026-11-18 19:40–19:41 | **Exploratory** confluence scan of 1,382 factor cells, with and without `PRE=1` (holdout already spent by run 16) | `02-analysis/confluence_explore.py` | data2, all 7 days | `04-raw-outputs/confluence_explore{,_pre}_20261118.txt`; `viz/` (charts, explorer, screenshots) | not evidence. Source of the Study 4 maker-switch hypothesis |
| 18 | 2026-11-20 12:23 → 12-11 12:23 | Settlement-station observation recorder (METAR 60s, NWS 300s, 8 stations) | `01-recorders/obs.py`, `deploy/kalshi3-obs.service` | `data3/obs_*.jsonl` | `data3/obs.log` | **running** |
| 19 | 2026-11-20 12:24 | Study 4 scoring script, mechanics self-test on seen data2 | `07-prereg/prereg_eval_s4.py --selftest` | data2 | console (numbers in `07-prereg/PREREGISTERED_maker_switch.md`) | done, no verdict (seen data) |
| 20 | 2026-11-20 12:26 | Study 4 pre-registration **frozen** (hashes in `07-prereg/prereg.sha256`, files read-only) before any data3 book rows | `07-prereg/PREREGISTERED_maker_switch.md`, `prereg_eval_s4.py`, `CAPTURE_DATA3.md` | none | `07-prereg/prereg.sha256` | frozen |
| 21 | 2026-11-20 12:26 → 11-27 12:26 | data3 7-day market capture (`kalshi3-rec3`, `kalshi3-xsec`), recorder hashes OK | `01-recorders/rec3.py`, `xsec.py` | `data3/` | `data3/{rec3,xsec}.log`; health: `deploy/status3.sh` (counts only) | **running**. All data3 trades are SEALED test data for Study 4; score once after 11-27 12:26 |

## Legitimacy & economics audit (2026-11-20, exploratory)

Answers "is what we're trying to find legitimate / grey / black" against primary documentation. No
data3 trade outcomes touched (Study 4 freeze respected); no new claims made on spent data2 beyond
clearly-labeled post-hoc replay. Full write-up: `03-findings/07-legitimacy-and-feasibility-study.md`.

| # | When (UTC) | What | Code | Data | Output | Status / verdict |
|---|---|---|---|---|---|---|
| 22 | 2026-11-20 ~12:00–13:00 | Compliance/regulatory evidence collection: Kalshi Rulebook v1.32, Developer Agreement v1.1, Member Agreement v1.6, Data Terms of Use, docs/help articles + CFTC releases + press, ALL verbatim with URLs (two parallel research passes) | webfetch/websearch passes + live curl of public API objects (`GET /v2/markets/KXHIGHNY...`, `/v2/series/KXHIGHNY`) and regulator-filed PDFs (Event Contracts Taker Rebate Program Oct 14 2026; GLOBALTEMPERATURE certification) | none (public docs only) | `05-reference/legal_raw_rules.md` (+ cached full texts `05-reference/raw/`), `legal_raw_regulatory.md`, `legal_raw_live_api_20261120.md` (+ cached `event_contracts_taker_rebate_program_20261014.txt`, `GLOBALTEMPERATURE_certification_20260902.txt`) | done. Everything you do as-implemented classifies LEGITIMATE with HIGH-confidence citations; grey items enumerated w/ hygiene steps; black items documented w/ enforcement precedents |
| 23 | 2026-11-20 12:27–12:28 | Post-hoc inventory-capped, fee-sandwiched maker-economics replay of 4 rule families x 3 fill-shares x 2 caps over real data2 trades/books (PRE-trade book gating, 300s mark-to-mid exits, block trades excluded); plus Bonferroni reality check on run-17 cells | `02-analysis/exp_economics_20261120.py` (seed 20261120) | data2 only (spent; holdout already scored by run 16) | `04-raw-outputs/exp_economics_20261120.txt` | done, **NOT EVIDENCE** (post-hoc on spent data). Key results: contract-weighting flips run-17's top NO-wing cells negative (`NO_gt90` −2.66c/ct [−4.44,−1.14]) while `YES_only` holds (+2.24c/ct [+1.08,+3.54]); fee-regime sandwich leaves best post-hoc config at roughly +$70..+$255/day gross-to-net_lo at cap1000/share10%, NEGATIVE at cap200; 193/1382 run-17 cells survive Bonferroni z≥4.13 (nested cells caveat) |
| 24 | 2026-11-20 ~13:30 | Audit synthesis: classification matrix (legit/grey/black per component incl. every strategy idea in repo history), fee-reality verification vs cost-structure premise, weather-settlement landscape (NWS→TWC switch Aug 14 2026), forward recommendations | `03-findings/07-legitimacy-and-feasibility-study.md` (this synthesis) | runs 15–17 + 22–23 outputs | as cited therein | done. Verdict: program's goal/methods legitimate ✅HIGH; grey items hygiene-listed; black areas named by rule text + enforcement precedents (Santos/Perez/CFTC PRs; Rule 5.17, 5.19(f)) — avoid-by-design confirmed unnecessary at our scales (~25x position headroom) |
| 25 | 2026-11-20 13:06–13:08 | **Study 5 discovery lane** (legal pre-scoring per CAPTURE_DATA3.md: observations ↔ settled values ONLY; no prices/trades touched): preliminary-vs-final gap G_h = settled_EV − running_public_METAR_max(h), 2,648 clean city-days × 8 cities × 15 hour-checkpoints, TWC-era vs pre-TWC split; public IEM ASOS station history backfill (cached `forecast/gapstudy/`, gitignored, regenerable) | `02-analysis/gapstudy_discovery.py` (public IEM obs + Study-3 candle EVs only) | candles' expiration_values (frozen inputs) + IEM METAR history (public) | `04-raw-outputs/gapstudy_20261120.txt`, rows in `forecast/gapstudy/dayrows.jsonl`, findings in `03-findings/08-gapstudy-discovery.md` | done, DISCOVERY ONLY — not evidence for any rule. **First execution had a day-window sign bug** (windows cut 19Z→19Z instead of 05Z→05Z); caught same hour by hand-re-deriving two anchor days, fixed, regression-tested, fully re-run; only corrected output kept. Key results: gap CONDENSES to a stable {+0,+1,+2} lottery after h≈15 local-std (frozen through close); settled = OBS-day-max+1 is the MODAL outcome (52.5%; E==obs-max only 36.9%; settled BELOW some public reading just 4 days / 2,648 = 0.16%); wedge exists equally in pre-TWC era → structural to sampled-METAR-vs-official-value chains, NOT a TWC artifact |
| 26 | 2026-11-20 ~13:10 | LIP terms capture (work-item rec.4 of finding 07): verbatim help-center article + audit notes on per-strike reward mechanics, two-sided >100ct requirement, Reference-Price anti-spoof structure, Jan 1 2027 end date; plus live check that unauthenticated market objects do NOT expose reward fields (must read each market page or ask Kalshi; not anonymous-verifiable today) | webfetch of help.kalshi.com article 13823851 + live API probe | none (public docs) | `05-reference/legal_raw_LIP_20261120.md` (+ pointer added in finding 07 §7) | done. LIP revenue must be treated as unverified-per-market until read from authenticated/market-page sources before any future paper-quote/live accounting splits it from edge P&L |
| 27 | 2026-11-27 13:26 | **THE ONE** pre-registered scoring of Study 4 (maker quoting switch) on data3 (capture ended 12:26 UTC cleanly: rec3 DONE books=1,330,136 err=0 [session counter; file 5.48M rows], xsec DONE err=0, trades file 91,665 raw lines; all 5 `07-prereg/prereg.sha256` hashes OK + recorders match `06-prereg/capture7d.sha256` immediately before) | `07-prereg/prereg_eval_s4.py ~/kalshi/data3` (exit 0, 31s) | data3 only, all 7 days | `04-raw-outputs/maker_switch_scored_20261127.txt` | **CONFIRMED** (P1–P4 all PASS). ON n=28,336 (47%), events=57, mean **+0.995¢** cluster95 [+0.788,+1.181]; P2 ON−OFF **+0.616¢** [+0.122,+1.134]; P3 blocks 7/7 positive (+0.53..+1.35); P4 1c-spreads n=12,576 **+0.604¢**. Reported-not-judged: contract-weighted ON mean **+1.111¢** (higher than unweighted → no size-inversion here, unlike run-17 cells); OFF +0.379¢; every city/hour-band/mid-bucket/spread class positive. Prereg limits stand: mark-to-mid ≠ realised P&L, latency unmeasured → next stage = small live test / paper-quote sim, not capital |
| 28 | 2026-11-27 ~13:50 | Post-scoring discovery capacity census (legal lane now Study 4 is scored): qualifying-flow pond the confirmed edge trades on — momentum-gate upper-bound variant of the frozen rule over all data3 (48,070 non-chasing trades, 874k contracts, avg 18.2 ct/trade) with city/spread decomposition and capture-share sizing scenarios for the sanctioned small-live-test design | inline pass (same PRE-book join logic as prereg_eval_s4.py; no pnl/markout claims) | data3 books+trades (structure only) | `04-raw-outputs/onflow_capacity_20261127.txt` | done, DISCOVERY ONLY. Pond ≈ **124.5k qualifying contracts/day** (~$1,245/day total edge at hypothetical 100% capture); realistic solo-API-maker capture shares 5/10/25% ≈ $62/$125/$311/day mark-to-mid basis before unmeasured realized frictions (queue/fill fraction, exit slippage vs hold-to-settle, OFF-switch latency; planning band 40–65%). LIP additive but KXHIGH eligibility unverified |
