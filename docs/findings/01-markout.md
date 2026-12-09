# Finding 1 — Markout by horizon (the core result)

Markout = adverse selection against the maker, taker view, in cents.
Positive means the maker was picked off. **Maker breakeven is 0.50¢** — the half-tick earned.

| horizon | markout | net vs 0.50¢ | 95% CI | median | %>0 | n |
|---|---|---|---|---|---|---|
| 30s | 0.220¢ | **+0.280¢** | [0.156, 0.283] | 0.000 | 27.0% | 1,705 |
| 60s | 0.226¢ | **+0.274¢** | [0.150, 0.301] | 0.000 | 28.8% | 1,705 |
| 120s | 0.283¢ | **+0.217¢** | [0.195, 0.371] | 0.000 | 35.2% | 1,645 |
| 300s | 0.531¢ | **−0.031¢** | [0.373, 0.689] | 0.000 | 48.3% | 1,432 |

## Reading it
- The strategy lives or dies on **flatten speed**. Under two minutes you keep roughly
  half the tick. At five minutes the edge is gone.
- At 30s even the pessimistic end of the CI (0.283¢) stays comfortably profitable.
- At 300s the CI spans [0.373, 0.689] → net ranges +0.127¢ to −0.189¢. **The sign was
  genuinely unresolved** at the horizon that matters most for inventory management.
- Median is 0.000 at every horizon — the mean is driven by a tail of bad fills, not a
  broad drift. Most fills are harmless; a minority are very costly.

## Stability — none of these are settled
Target was CI ±0.05¢. At the last checkpoint (18:35 UTC, 3.2h / 13% of intended capture):

| horizon | n now | CI now | n needed | × more |
|---|---|---|---|---|
| 30s | 1,705 | ±0.063¢ | 2,741 | 1.6× |
| 60s | 1,705 | ±0.075¢ | 3,875 | 2.3× |
| 120s | 1,645 | ±0.088¢ | 5,117 | 3.1× |
| 300s | 1,432 | ±0.158¢ | 14,287 | **10.0×** |

Trades arrived at 2,050/hr → ~49,195 projected by 24h. Short horizons would have
locked in within 2–4 hours; 120s in 6–8; **300s might never have settled**.

## Hourly drift (120s horizon)
| hour UTC | n | mean | 95% CI |
|---|---|---|---|
| 15:00 | 400 | 0.564¢ | [0.379, 0.748] |
| 16:00 | 1,060 | 0.253¢ | [0.140, 0.366] |
| 17:00 | 185 | −0.149¢ | [−0.316, 0.019] |

Declining through the session, but 17:00 has only 185 observations. Not enough to
call a time-of-day effect — this is exactly what the 24h run was for.
