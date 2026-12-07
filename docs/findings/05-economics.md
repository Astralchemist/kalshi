# Finding 5 — Translating edge into dollars

## Gross ceiling (before adverse selection)
Basis: 300,424 contracts across 94 active strikes in 24h, half-tick = $0.005/contract.

| maker share | contracts/day | gross $/day | gross $/yr |
|---|---|---|---|
| 2% | 6,008 | $30 | $10,965 |
| 5% | 15,021 | $75 | $27,414 |
| 10% | 30,042 | $150 | $54,827 |
| 25% | 75,106 | $376 | $137,068 |
| 50% | 150,212 | $751 | $274,137 |

## Capital required
Median top-of-book total size 137 contracts; median mid 0.050. To hold 10% of queue
across 94 strikes: 6.8 contracts/side/strike → $643 collateral in resting quotes,
plus ~$1,500 inventory buffer.

| sizing | capital | net $/day | ROC/yr |
|---|---|---|---|
| bare minimum | $2,143 | $60 | 1022% |
| prudent 2× | $4,285 | $60 | 511% |
| 3× drawdown buffer | $6,428 | $60 | 341% |

**The ceiling is flow, not capital:**

| share of complex flow | $/day | capital needed |
|---|---|---|
| 10% | $60 | $4,285 |
| 25% | $150 | $10,713 |
| 50% | $300 | $21,426 |
| 100% | $600 | $42,853 |

Capturing *every contract traded in the entire complex* yields $600/day. That is the
hard ceiling on this market, and it is why more capital does not scale the strategy.

## Applying measured adverse selection
The tables above assume the full 0.5¢ half-tick. The markout data says otherwise.
At 10% share (30,042 contracts/day):

| flatten horizon | net edge/contract | net $/day | % of gross retained |
|---|---|---|---|
| 30s | 0.280¢ | **~$84** | 56% |
| 60s | 0.274¢ | ~$82 | 55% |
| 120s | 0.217¢ | **~$65** | 43% |
| 300s | −0.031¢ | **−$9** | negative |

On ~$4,285 at prudent 2× sizing.

## The honest framing
This is a **fractions-of-a-cent-per-contract business with a $600/day hard ceiling**,
requiring sub-2-minute inventory turnover and 10%+ maker share of a complex you'd be
competing for. The ROC percentages look spectacular precisely because the capital base
is tiny — they are not evidence of a scalable edge, and they invert to a negative number
if flatten speed slips past ~4 minutes.
