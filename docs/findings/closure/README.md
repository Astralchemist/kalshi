# Closure bundle

This directory holds everything for the **2026-12-06 closure** of the Kalshi program. Read in this order:

1. `../10-closure.md` — the finding and verdict (start here).
2. `closure_evidence_final_*.txt` — the decisive numbers (unfiltered vs best cohort vs slippage).
3. `shadow_filter_lab_*.txt` — the full cohort / city / price / slippage decomposition.
4. `archive/` — superseded LP1/LP2 lab outputs (shadow-exit lab, bootstrap self-tests, HOLD0 validation).
   Kept for provenance; not needed to understand the closure.

Code and design for the shelved Window-C live study:
- `analysis/closure/shadow_filter_lab.py` — reproducible lab.
- `studies/05-live-paper/closure/PREREGISTERED_window_C.md`, `studies/05-live-paper/closure/prereg_eval_v3.py` — the Window-C design
  (built but not run; the tape already shows it cannot clear P1 at realistic friction).
