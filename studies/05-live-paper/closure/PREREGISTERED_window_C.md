# PRE-REGISTERED C: Window-C Filtered CROSS-FAST (maker-touch, wide-book, wide-exit)
# STUDY ID: LP3-C | supersedes nothing; runs AFTER Window A closes and is scored before Window B opens.

**Frozen BEFORE any Window-C fill. Fresh tape in `datap3/`. Fresh hash freeze (`preregLP_C.sha256`).
No verdict data inherited. Only the frozen gate rule, CROSS exit model and book hygiene carry forward.**

## Why this study exists (the honest premise, and what it is NOT)
Window A ran the frozen gate unfiltered and is bleeding to friction. Post-hoc replay of the Window-A tape
(`docs/raw-outputs/shadow_filter_lab_*.txt`, EXPLORATORY) shows the CROSS-net P&L is almost entirely decided by
three things the gate ignores:

- **entry spread.** 1¢ books round-trip a full tick to capture a half-tick: −1.25¢/ct. 2¢+ books: +1.7¢/ct.
- **fills at 1.00.** 248 fills at the touch at 1.00 = −9.8¢/ct (only exit is 0.99, full spread + fee, no upside).
- **exit-book width.** Even a good entry is destroyed if the exit book is 1¢ wide (you give the edge back crossing).

Window C does NOT invent new edge. It **subtracts the fills where the half-tick is not collectible.** The
candidate cohort is a strict subset of the Window-A gate's fills; no new signal, no new market.

## The candidate cohort (the ONLY change vs Window A)
A fill is admitted only if ALL hold at entry:
1. **MAKER-AT-TOUCH** — entry price sits on our own side of the book (short sold at ask / long bought at bid)
   within 1e-9, i.e. we are the resting maker, not a taker into the spread.
2. **WIDE ENTRY** — entry book spread ≥ **2¢**.
3. **NOT-1.00** — not (LONG and entry ≥ 0.995).
4. **WIDE EXIT** — at the scheduled exit, the exit book spread ≥ **3¢**; else the lot is **UNRESOLVED**
   (excluded from P1 counts, same false-FAIL guard as A5/B3). This is checked at exit, not entry.

Everything else is Window A verbatim: s=0.10, chase/thin gate, book age tol 30s, two-sided only, dedup, block
exclusion, CROSS exit at `t+H_exit`, taker fee `ceil(0.07·q·px·(1−px)·10000)/10000`, arms {30,60,120}s, primary 30s.

## Tiers (unchanged from Window A; the cohort is a subset so capital is not the variable)
T100/T600/T1000/T2500 at CAP_TOT 4/25/120/300, CONC_EV 1/3/12/30.

## THE FROZEN VERDICT (Window C only; single scoring execution at close)
Identical criteria and thresholds to Window A (P1 CI-lower > +0.35¢ ∧ ct ≥ 8,000 ∧ events ≥ 20; P3 ≥80% days
positive; P4 DD ≤ deposit; P5/P6/P7 as A5). **Additional, because the cohort is thin:**
- **P8 Volume sufficiency** — cohort must reach the 8,000-ct P1 floor on its own. Post-hoc the cohort is
  ~24.5k ct/7d (22% of fills), so this is feasible but not free; if it fails, the study is UNDERPOWERED, not rejected.
- **P9 Slippage stress (reported, not gating)** — the eval re-prices every exit at +1¢ and +2¢ adverse slippage
  and reports ¢/ct at each. **Capital-commit-grade requires the +1¢ figure to still clear +0.35¢/ct.** Post-hoc:
  +2.67¢/ct at 1¢, +1.67¢/ct at 2¢ on the cohort+wide-exit cut — but that is one day of spent tape.

**VERDICT:** tier is CAPITAL-COMMIT-GRADE iff P1∧P3∧P4∧P5∧P6∧P7∧P8, AND the P9 +1¢ figure clears +0.35¢/ct.

## Known concentration (recorded now, do not "fix" mid-window)
HAUS and LAX carry the cohort; CHI/NY/ATL are flat-to-negative at 1¢ slip. City is NOT a gate in v1 — it is a
reported split. A city filter is a v2 candidate, not part of this freeze.

## What CANNOT be irrefutable (recorded now)
Real queue priority at the touch (the cohort assumes we are filled as maker — the single biggest optimistic bias);
sub-second reaction; LIP revenue (excluded). The cohort is the subset most sensitive to queue, so a real-money
test will underperform this replay by construction.

## Sequencing
Window A closes and is scored FIRST. Window C opens on fresh `datap3/` only after that scoring is committed.
Window B (SETTLE) is deferred until C closes. No tape shared between windows.

## Amendments
Additive only, dated. `preregLP_C.sha256` freezes this file + `papermaker_v2.py` (unchanged engine; the cohort is
applied in the EVAL and the desk, not the engine) + `prereg_eval_v3.py` before first fill.
