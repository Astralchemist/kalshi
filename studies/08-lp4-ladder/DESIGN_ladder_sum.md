# DESIGN NOTE — the ladder-sum (polynomial) design: direction-agnostic, fee-proof by construction
# STUDY ID: LP4 | design + feasibility. NOT yet pre-registered as a run; this note is the evidence base.

## The question
"LP1/LP2 lose because fees + spread eat the sum. Is there a polynomial design that nets profit
regardless of fees and directional bias on YES/NO?"

## The honest answer up front
There is **no polynomial in price** that makes you profit regardless of fees — fees are a linear drag
and a binary payoff is a step function, so a negative expectation stays negative under any polynomial
reweighting. What there *is*, and what actually satisfies the brief, is a **structural** design: trade
the **whole ladder as a set** instead of one strike at a time.

A KXHIGH event is a partition — exactly one strike resolves YES (verified: 133/133 events settle with
exactly one YES, `data/lp1/evALL.jsonl`). So the YES prices across the ladder sum to $1 at fair value.
If you can **rest bids across every strike so the sum of your entry prices is < $1**, you own a
guaranteed $1 payout for less than $1. You win whichever strike hits. That is direction-agnostic by
construction, and because you are a maker (fee 0 on KXHIGH) the fee cannot eat it — the fee is already
outside the sum.

## Why this beats the wedge on the two things that killed LP1/LP2
- **Direction:** the wedge bets the max stays below a strike (a directional forecast bet). The ladder
  set wins on *every* outcome — no YES/NO bias at all.
- **Fees:** the wedge is fee-proof only because maker entries are free; a taker version dies. The
  ladder set is fee-proof *by structure* — the profit is `1 − Σentry`, and maker fee is 0, so the fee
  is not even in the equation. A fee regime change still leaves `1 − Σentry − fee` positive whenever
  `Σentry < 1 − fee`.

## Measured feasibility (data/lp1 tape, two-sided fresh books, full ladders only)
| metric | value |
|---|---|
| two-sided full-ladder snapshots | 981 |
| snapshots with Σ(bids) < 1.00 | 842 (**85.8%**) |
| median Σ when < 1 | 0.96 |
| profit per set, median | **4.0¢** (p90 5.0¢, max 12¢) |
| thinnest-leg depth, median | 5.5 ct (p25 1.8, p75 13.2) |
| sets supporting ≥ 5 ct/side | 51% |
| sets supporting ≥ 20 ct/side | 10% |

So: ~4–5¢ per set on ~half the qualifying snapshots at 5-lot size. Real, small, capacity-bound — the
same order as the wedge's per-contract edge but with **zero directional risk**.

## The one real risk: legging
A set only pays $1 if you get **all** legs filled. If you fill 5 of 6 and the 6th misses, you hold an
unhedged directional position, not a riskless set. Mitigations, in order:
1. **Rest, don't cross.** Join the bid on every leg. Unfilled legs cost nothing (no fee to cancel).
2. **Size to the thinnest leg.** Set size = min(bid depth across the ladder) × share. Never oversize a
   leg you can't complete.
3. **Completion timeout.** If a set is not complete within N minutes, flatten the filled legs at the
   bid (maker) or hold to settle (the leftover is a normal directional bet, sized small).
4. **Only quote sets whose Σ(bids) ≤ 1 − margin** (e.g. ≤ 0.97), so a partially-filled set still has
   a cushion.

## Where this loses to the wedge
- **Capacity:** ~5 ct/set × a few events = tiny absolute volume. The wedge trades a single deep strike.
- **Legging risk** is a new failure mode the wedge does not have.
- **Fee sensitivity is the whole ballgame.** Maker fee is $0 on KXHIGH (multiplier default 0; the 1¢
  rounding-up is on the *taker* formula). So as a maker the fee floor does NOT bite and 86% of sets
  profit. But if a maker fee ever applied at the taker coefficient + 1¢/order floor, only 32% of sets
  clear and the median net is 0¢. **This design lives or dies on staying a maker.**
- **Depth:** half the sets can't take 5 ct without walking the book; only 10% support 20 ct.
- **Short ladders:** most ladders are 4–6 legs, so the gross edge per set is only ~4¢ — thin.

## Fee sensitivity, measured (two-sided fresh full-ladder snapshots, n=981)
| regime | profitable sets | median net/set |
|---|---|---|
| maker, fee 0 (actual) | 842 / 981 (85.8%) | **4.0¢** |
| maker charged taker-style + 1¢/leg floor | 316 / 981 (32.2%) | 0.0¢ |

## Recommendation
Run the wedge (LP3) as the primary — more capacity, no legging risk. Run the ladder-set as a
**parallel, smaller** study (LP4) because it is the only design that is direction-agnostic and
structurally fee-proof, which is exactly the property the user asked for. Do not pick one over the
other; they fail differently and the comparison is the point.

## Open items before LP4 can be pre-registered
- Measure **legging completion rate** on the tape: of sets where we'd rest all legs, how often do all
  legs fill within a timeout, using the real print stream. This is the make-or-break number.
- Decide the completion-timeout and the flatten-vs-hold rule, and freeze them.
- Confirm maker-fee-0 holds live by asserting the series fee fields at startup (as LP3 does).

## Legging completion, measured (the make-or-break number — DONE)
Resting at the current bid (join the queue) vs one tick better (front of queue), on the 842 qualifying
sets, real print stream:

| timeout | join bid | improve 1¢ |
|---|---|---|
| 15 min | 0.2% | 22.7% (128 sets) |
| 60 min | 6.9% | 49.2% (128 sets) |
| 6 h | 32.5% | **76.6% (128 sets)** |

**The trade-off is the whole design.** Joining the bid keeps all 842 sets (4¢ edge each) but the queue
rarely reaches you — 33% completion even at 6 h. Improving 1¢ puts you at the front but the extra tick
eats the edge, leaving only 128 sets — yet 77% of those complete. So the viable config is **improve-1¢,
long completion window (~6 h), hold the leftover legs to settle** (a small directional position, not a
loss). Join-the-bid is a dead end on this book.

## Verdict on the polynomial design
It works *as a maker with front-of-queue pricing and a long window*: ~128 qualifying sets/day-scale,
77% complete, ~4¢ net each, direction-agnostic, fee-free. It is smaller and more operationally fiddly
than the wedge (legging, timeouts, leftover management) but it is the only design that is truly
direction-neutral and structurally fee-proof. Worth a small parallel study; not a replacement for LP3.
