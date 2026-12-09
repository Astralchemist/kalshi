# Finding 11 — Kalshi data-presentation vs engine-adoption inconsistencies

**Date:** 2026-12-07 · **Status:** CONFIRMED, live-API verified · **Severity:** HIGH (one is a P&L-sign bug)
**Method:** read-only against the live public API and the existing tapes. No frozen hash touched here.

This audits where Kalshi's actual data semantics diverge from what our recorders/engines assume. Four
inconsistencies found; the first is a real bug that flips the sign of most fills.

---

## I1. ⚠️⚠️ `taker_side` is the TAKER's outcome, not the maker's side — our code treats it as the maker's side

**Live API (verified 2026-12-07):** trades carry three side fields — `taker_side`, `taker_outcome_side`,
`taker_book_side`. A print with `taker_side="no"`, `taker_book_side="ask"` means the taker **bought NO**
(hit the NO ask); the resting **maker sold NO = bought YES**. A print with `taker_side="yes"`,
`taker_book_side="bid"` means the taker **sold YES**; the maker **bought YES**.

So the maker's YES/NO position is the **opposite** of `taker_side`. But every engine does:

```python
isy = (tr["taker_side"] == "yes")          # papermaker.py:179, papermaker_v2.py, papermaker_lp3.py:197
```

and then books `isy=True` as "maker long YES" and `isy=False` as "maker short YES" — which is **backwards
for every `taker_side="no"` print**. On `KXHIGHNY-26DEC06-T54` (settled YES) there are 2,656 `taker_side=no`
prints whose maker was long YES and won, but the code books them as short-YES losses.

**Impact on the LP1 tape (PROPT fills, settle basis):**

| set | code (wrong) | corrected |
|---|---|---|
| all PROPT fills | +8.21 ¢/ct | **+9.39 ¢/ct** |
| boundary fills only | +23.27 ¢/ct | **−3.58 ¢/ct** |

The per-`wedge_side` split looked *unchanged* (+12.6 / −16.4) only because `wedge_side` was computed from
`isy` too — two wrongs cancelling inside the split — but the overall boundary number is wrong by ~27¢/ct.

**Where:** `papermaker.py:179`, `papermaker_v2.py:169`; and every evaluator that does
`payoff = ... if isy else ...` (`prereg_eval_lp.py`, `prereg_eval_v2.py`, `prereg_eval_w.py`).
**Already fixed** in the live path: `papermaker_lp3.py` and `prereg_eval_lp3.py` now derive the maker side
from `taker_book_side` and pay off on `maker_long_yes`. The older engines/evals are frozen (LP1/LP2 hashes)
and are left as-is; `analysis/rescore_orientation.py` recomputes their numbers correctly without editing
them.

**Fix:** maker side is `"no"` when `taker_side=="yes"` and vice-versa. Either flip at read time
(`isy = taker_side == "no"` meaning "maker long YES") or, cleaner, read `taker_book_side` — a maker fill is
`book_side=="bid"` on the YES book (maker bought YES) vs `"ask"` (maker sold YES). `taker_book_side` is the
unambiguous field and should be preferred over re-deriving from `taker_side`.

---

## I2. ⚠️ `T` prefix does NOT mean "greater-than" — it is BOTH tails of the ladder

**Live API:** `KXHIGHNY-26DEC08-T52` → `strike_type="greater"`, `floor_strike=52`, subtitle **"53° or
above"** (resolves YES when settled ≥ 53). `KXHIGHNY-26DEC08-T45` → `strike_type="less"`, `cap_strike=45`
(resolves YES when settled < 45). Both carry the `T` prefix.

`evALL.jsonl` confirms it at settlement: 133 `T`-strikes are `less`, 133 are `greater`. The `T` prefix is
just "threshold"; the numeric is a **cap** (low tail) or a **floor** (high tail) depending on `strike_type`.

**Where it bites:** the wedge gate (`papermaker_lp3.py:pick`) parses `suffix[1:]` as a strike and assumes
"one degree above the max" means a greater-than market. On a `less` strike that is the wrong direction. 6 of
the 8 boundary tickers the gate selected on the LP1 tape were `less`-type. The gate must read `strike_type`
and only treat `greater` strikes as "above the max".

**Fix:** parse `strike_type`; a `greater` strike resolves YES when `ev > floor_strike` (so the wedge wants
`floor_strike` just above the max); a `less` strike is a different animal (`ev < cap_strike`) and should be
handled as the low tail, not folded into the same "one above the max" rule.

---

## I3. Orderbook returns both sides ascending; best price is the LAST element, not the first

**Live API:** `orderbook_fp.yes_dollars` and `.no_dollars` are each sorted **ascending** by price. The best
YES bid is the *highest* yes price; the best NO bid is the *highest* no price. Our `fetch_book` takes
`max(yes)` and `1 - max(no)` — correct, but only because it uses `max`. Any code that reads `[0]` or assumes
descending (best-first) gets the **worst** price.

**Where:** `papermaker.py:62`, `papermaker_v2.py:68`, `papermaker_lp3.py:111` all use `max()` and are safe;
`rec3.py`/`xsec.py` likewise. Not currently broken, but fragile — a reader or a refactor that takes the first
element silently inverts the book. Worth a comment and a unit assertion.

---

## I4. Market list `yes_bid/yes_ask` are already YES-side; the `1 - no_*` reconstruction is redundant and can disagree

**Live API:** `markets` rows carry `yes_bid_dollars`, `yes_ask_dollars`, `no_bid_dollars`, `no_ask_dollars`
directly. Our `pick()` reconstructs `yb = 1 - no_ask`, `ya = 1 - no_bid` instead of reading `yes_bid`/
`yes_ask`. These should be identical but are two independent venue fields; when one side is empty they can
disagree (e.g. `no_ask` present but `yes_bid` absent), and the reconstruction can produce a phantom
two-sided book. `xsec.py` stores `bb=yb, ba=ya` from the reconstruction too.

**Where:** `papermaker.py:44-45`, `papermaker_v2.py`, `papermaker_lp3.py:pick`, `rec3.py:pick`, `xsec.py`.
**Fix:** read `yes_bid_dollars`/`yes_ask_dollars` directly for the YES book; use the `no_*` fields only to
cross-check.

---

## What this means for the studies

- **LP1/LP2 verdicts:** the orientation bug (I1) mis-signs every `taker_side=no` fill. Re-scored with the
  corrected payoff (`analysis/rescore_orientation.py`), LP1 PROPT settle basis moves +8.21 → **+9.39**
  ¢/ct, and **LP2 CROSS30 moves −0.62 → −6.59 ¢/ct** — the no-edge conclusion gets *stronger*, not weaker.
  The closure figures in `10-closure.md` / `RUNS.md` should be recomputed before quoting.
- **The wedge (LP3):** I1 + I2 together mean the wedge as first measured (+32.5¢/ct) was wrong in both
  directions. With both fixed (less-type strikes, correct orientation) the gate returns **+35.7¢/ct** on
  the two true wedge tickers — the mechanism holds, but on only 2 events / 2,130 ct. That thinness is the
  real risk, not the semantics.

## Reproduction
```bash
# live semantics
curl -s "https://api.elections.kalshi.com/trade-api/v2/markets/trades?ticker=KXHIGHNY-26DEC08-B49.5&limit=5"
# orientation impact on the tapes (OLD vs CORRECTED, read-only)
python3 analysis/rescore_orientation.py data/lp1  data/lp1/evALL.jsonl  PROPT     # +8.21 vs +9.39
python3 analysis/rescore_orientation.py data/lp2 data/lp1/evALL.jsonl  CROSS30   # -0.62 vs -6.59
```
