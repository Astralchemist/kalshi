# Analysis passes

Recovered verbatim from the session transcript. Run in order; each reads the
recorder output from the working directory.

```
python3 leaks2.py && python3 anchors.py && python3 fills.py
```

## leaks2.py (132 lines) — the primary pass
Markout by horizon (30/60/120/300s) with 95% CIs and a stabilization check against
a ±0.05¢ target. Segments by hour, mid-price bucket, trade size, city, taker side.
Also runs the depth-withdrawal test and trade→quote-move coupling.
Appends each run to `leaks_history.jsonl`.

## anchors.py (81 lines)
Reconstructs implied temperature distributions per event (implied mean, implied sd,
sum of probabilities as a coherence check). Tracks Δmean/hr and Δsd/hr to classify
events as RESOLVING vs stable. Computes order-flow imbalance by hour for cooldown
windows — the inventory-event risk signal.

## fills.py (54 lines)
Leg co-arrival within a 60s window; complete-set and dual-hedge viability tables;
delta-neutral subset selection (make legs with mid ≥5¢, take tails <5¢).
