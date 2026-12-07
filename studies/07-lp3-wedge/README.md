# LP3 — boundary-strike +1°F-wedge hold-to-settle study

Status: **preregistered, not yet launched.** Read `PREREGISTERED_lp3.md` first.

## What this is
The only edge in this repo big enough to clear Kalshi's taker fee. LP1 and LP2 traded the liquid mid,
where the maker edge (~1.5¢ gross) is smaller than the round-trip friction (fee ~1.2¢ + exit spread
~1¢). Finding 8 measured the real edge: settlement lands at `observed_max + 1°F` 52.5% of the time and
`less`-type `T`-strikes resolve YES when the settled value is below the cap, so the strike one degree
above the running max resolves YES ~70%. The market prices it ~50/50. LP3 trades exactly that, long YES,
maker entry, hold to settle.

> **Corrected 2026-12-07 (finding 11).** Two live-API semantics were wrong in the first cut: `taker_side`
> is the taker's outcome (maker is opposite), and the `T` prefix is both tails (`less` = the strike above
> the max, `greater` = far high tail). Both are fixed (amendment A1). The uncorrected replay number was
> +32.5¢/ct; the corrected gate (less-type, correct orientation) returns **+35.7¢/ct** on the two true
> wedge tickers (2,130 ct). The mechanism holds; the sample is small.

## Prior (both existing tapes agree)
| tape | side | n | win% | settle ¢/ct |
|---|---|---|---|---|
| LP1 | +1 (long YES above max) | 3,441 | 70.0% | +12.6 |
| LP2 | +1 | 2,977 | 100% (1 ticker) | +41.5 |

Replaying the corrected gate over the LP1 tape selects exactly the two big boundary winners and returns
**+35.7¢/ct** on 1,532 fills — the mechanism works end to end. Under a worst-case maker fee (0.0175)
the net stays positive: the fee is real and the edge survives it by ~30¢.

## Costs (fees / slippage / comms) — all three catered for
- **Fees:** maker entries free on KXHIGH (asserted from the series object at startup); eval charges a
  configurable maker fee anyway (`MAKER_FEE_A`, default 0) so a fee change can't flatter the result.
  No exit fee (hold to settle).
- **Slippage:** binary settlement → no exit slippage; we rest, never cross → no spread paid. Entry-vs-
  touch slippage is measured and reported.
- **Comms:** `bk_age_s` + `metar_age_s` recorded per decision; gate closes when either is stale
  (book > 30 s, METAR > 300 s); P1 counts comms-clean fills only.

## Files
- `PREREGISTERED_lp3.md` — frozen criteria (P1–P6), tiers, window, cost model.
- `../analysis/papermaker_lp3.py` — engine (METAR running max → strike above it → maker bid, hold to settle).
- `prereg_eval_lp3.py` — frozen evaluator (settle basis, fee sweep, comms gating, day-cluster bootstrap).
- `../ops/kalshi4-*` — paper/obs/ev units, `../ops/status4.sh`, `../tools/fetch_ev_lp3.sh`.
- `preregLP3.sha256` — hashes of all of the above, frozen before launch.

## Run (fresh capture, 14 days, into data/lp3/)
```bash
mkdir -p data/lp3
systemctl --user link ~/kalshi/ops/kalshi4-obs.service ~/kalshi/ops/kalshi4-paper.service \
  ~/kalshi/ops/kalshi4-ev.service ~/kalshi/ops/kalshi4-ev.timer
systemctl --user daemon-reload
systemctl --user enable --now kalshi4-obs kalshi4-paper kalshi4-ev.timer
```
Score once at window close, after the morning evALL fetch:
```bash
python3 -I ../studies/07-lp3-wedge/prereg_eval_lp3.py data/lp3 data/lp3/evALL.jsonl
```

## Known caveats (recorded in the prereg)
Volume is thin (~1–3k ct/week, a handful of tickers/day); the 23%-loss tail is real; the `−1` side is
excluded (it lost on both tapes). This is a forecasting edge, not a market-making one.
