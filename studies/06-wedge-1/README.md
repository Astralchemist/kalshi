# WEDGE-1 — boundary-strike +1°F-wedge hold-to-settle study

Status: **preregistered, not yet launched.** Read `PREREGISTERED_wedge.md` first.

## What this is
The only edge found in this repo big enough to clear Kalshi's taker fee. LP1 and LP2 both traded the
liquid mid, where the maker edge (~1.5¢ gross) is smaller than the round-trip friction (fee ~1.2¢ +
exit spread ~1¢). Finding 8 measured the real edge: settlement lands at `observed_max + 1°F` 52.5% of
the time and `T`-strikes resolve strictly-less, so the strike one degree above the running max resolves
YES ~70%. The market prices it ~50/50. This study trades exactly that, long YES, maker entry, hold to
settle — no exit spread.

## Prior (both existing tapes agree)
| tape | side | n | win% | settle ¢/ct |
|---|---|---|---|---|
| LP1 | +1 (long YES above max) | 3,441 | 70.0% | +12.6 |
| LP2 | +1 | 2,977 | 100% (1 ticker) | +41.5 |

Replaying the frozen gate over the LP1 tape selects exactly the two big boundary winners and returns
**+32.5¢/ct** on 2,306 fills — the mechanism works end to end.

## Files
- `PREREGISTERED_wedge.md` — frozen criteria (P1–P6), tiers, window.
- `../analysis/papermaker_w.py` — engine (METAR running max → strike above it → maker bid, hold to settle).
- `prereg_eval_w.py` — frozen evaluator (settle basis, day-cluster bootstrap).
- `preregW.sha256` — hashes of all three, frozen before launch.

## Run (fresh capture, 14 days, into datap3/)
```bash
mkdir -p datap3 && cd datap3
python3 -I ../analysis/papermaker_w.py 1209600 1.0 12 5   # dur, book_int, nmkt, workers
```
Score once at window close, after the morning evALL fetch:
```bash
python3 -I ../studies/06-wedge-1/prereg_eval_w.py datap3 datap3/evALL.jsonl
```

## Known caveats (recorded in the prereg)
Volume is thin (~1–3k ct/week, a handful of tickers/day); the 23%-loss tail is real; the `−1` side is
excluded (it lost on both tapes). This is a forecasting edge, not a market-making one.
