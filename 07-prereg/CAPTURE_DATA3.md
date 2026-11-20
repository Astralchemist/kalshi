# data3 capture plan (FROZEN 2026-11-20 12:26 UTC with PREREGISTERED_maker_switch.md)

## Market capture (Study 4 test data)
- Directory: `~/kalshi/data3`. Recorders: `01-recorders/rec3.py` and `xsec.py`, unchanged (their hashes must match
  `06-prereg/capture7d.sha256`).
- Parameters as data2: `rec3.py 604800 1.0 10 5` and `xsec.py 604800 30` (7 days). Units: `deploy/kalshi3-rec3.service`
  and `deploy/kalshi3-xsec.service`.
- T0 = first book timestamp in `data3/books.jsonl`. **All** data3 trades are test data for Study 4. Nothing may compute
  markout, maker P&L or any trade outcome on data3 until the capture has ended and `prereg_eval_s4.py` has run once.
- While it runs, the health check reports counts only.

## Observation capture (Study 5 discovery data)
- `01-recorders/obs.py` (unit `kalshi3-obs`) has been recording settlement-station observations into `data3/` since
  2026-11-20 12:23 UTC, for 21 days (METAR every 60s, NWS every 300s).
- Allowed at any time, because it touches no trade outcomes: observations alone, and observations compared with
  Kalshi's settled values (`expiration_value`). Examples: when the daily high is set, and how often the live running
  max disagrees with The Weather Company's settled high.
- Joining observations to data3 trades or prices is only allowed **after** Study 4 has been scored. data3 then becomes
  discovery data for Study 5 (an observation-based rule), which needs its own pre-registration and a fresh data4.
