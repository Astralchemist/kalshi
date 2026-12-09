# Finding 12 — The divergence map: where Kalshi's true mechanics beat a naive model, and which side pays

**Date:** 2026-12-07 · **Status:** structural map (discovery) · builds on finding 11 (the concrete bugs)

Finding 11 found four places our code misread the venue. That was the surface. Underneath is a
**system of divergences** between how Kalshi actually works and how a naive model assumes it works.
Each divergence is a fork: if you're on the naive side you lose, if you're on the true side you can be
paid. This note maps them. It is discovery, not evidence — each row needs its own pre-registration.

## The foundation: the ladder is a clean partition
A KXHIGH event is a complete set of strikes that covers every integer exactly once, no gaps, no
overlaps (verified on a live ladder: `T45` "44 or below" = ev≤44, `B45.5` "45 to 46" = 45≤ev≤46, …
`T52` "53 or above" = ev≥53; GAPS=[] OVERLAPS=[] over 40–60). So a complete set pays exactly $1,
always. Everything below is a way the *pricing* of that partition diverges from its *mechanics*.

## The divergences (naive model → true mechanics → who profits)

| # | Naive model assumes | True mechanics | Profitable side |
|---|---|---|---|
| D1 | `taker_side` is the maker's side | it is the taker's outcome; maker is opposite (finding 11 I1) | whoever books the maker side correctly — the tape's own P&L flips sign |
| D2 | `T` prefix = "greater-than" | `T` is both tails: `less` (cap, ev<cap) and `greater` (floor, ev>floor) (I2) | the `less` tail just above the max is the +1 wedge |
| D3 | a tail strike near the boundary is a coinflip | settlement is `obs_max + {0,1,2}` (52.5% on +1); the tail one degree above the max resolves YES ~70% | **buy the `less` tail just above the observed max** (the wedge) |
| D4 | the market prices the wedge strike fairly | it does not: on wedge-eligible fills, strikes priced 0.3–0.6 actually win 76–99% (edge +40–45¢/ct); deep tails (0.0–0.1) are fairly priced (edge ≈0); near-certain strikes (0.8–1.0) are slightly under-priced (+4–18¢) | **buy the 0.3–0.6 priced strike that is really 76–99% likely** — not "cheap tails", which are fair |
| D5 | best book price is the first element | both sides are returned ascending; best is the last (I3) | whoever reads the book right; wrong side = you trade the far touch |
| D6 | `yes_bid/ask` must be rebuilt from `1−no_*` | the venue gives `yes_bid/ask` directly; reconstruction can invent a two-sided book from one side (I4) | reading the direct fields avoids phantom fills |
| D7 | a complete set costs ~$1 (overround) | as a **maker** you can rest the set for < $1 (median 4¢ under) and the fee is 0 | **rest the whole ladder** (the LP4 ladder-sum design) — direction-agnostic |
| D8 | settlement is a clean integer | `rules_secondary` warns preliminary TWC values round/convert differently from final; settlement can be revised | hold-to-settle is safer than intraday marking on the boundary |
| D9 | "44 or below" is a wide safe tail | the `less` tail's cap is *exclusive* (ev<cap); a strike at the max is not the tail, the tail is one above | the gate must be `cap − max ∈ (0,2]`, not "at or above" |

## Why this is a system, not a pile of bugs
The divergences stack. D2 + D3 + D4 are the *same* trade seen three ways: the `less` tail one degree
above the max is (a) a `less` strike (D2), (b) a 70% event (D3), (c) under-priced because the market
treats tails as coinflips (D4). D1 is the accounting that lets you *see* the edge at all. D5–D7 are the
execution layer that lets you *capture* it without being the naive side. D8–D9 are the boundary hygiene
that keeps the gate honest. A naive model gets all of them wrong in the same direction and loses; the
true model gets them right in the same direction and is paid. That coherence is the "complex nature."

## The two harvestable structures
1. **The +1 wedge (directional, LP3).** Buy the `less` tail one degree above the running max, after the
   max freezes, hold to settle. Corrected replay: +35.7¢/ct on the true wedge tickers (2 events, thin).
   The market's D4 mispricing is the edge; D1/D2 are what let you find it.
2. **The ladder-sum set (direction-agnostic, LP4).** Rest the whole partition for Σ<1 as a maker; the
   complete set pays $1 regardless of outcome (D7). 86% of two-sided sets qualify at median 4¢; legging
   completion 77% at front-of-queue + 6h window. Fee-proof by structure.

## D4 evidence — win rate vs price, wedge-eligible fills (LP1 tape, maker long YES)
| price bin | n | win% | mean px | edge ¢/ct |
|---|---|---|---|---|
| 0.0 | 447 | 2.9 | 0.030 | −0.1 |
| 0.1 | 273 | 7.7 | 0.085 | −0.8 |
| 0.2 | 167 | 31.7 | 0.209 | +10.8 |
| 0.3 | 210 | 76.2 | 0.302 | +46.0 |
| 0.4 | 447 | 84.8 | 0.410 | +43.8 |
| 0.5 | 787 | 95.6 | 0.502 | +45.3 |
| 0.6 | 856 | 98.9 | 0.586 | +40.4 |
| 0.7 | 203 | 82.3 | 0.709 | +11.3 |
| 0.8 | 407 | 98.0 | 0.796 | +18.4 |
| 0.9 | 224 | 100.0 | 0.898 | +10.2 |
| 1.0 | 44 | 100.0 | 0.955 | +4.5 |

The edge is a hump centred on 0.3–0.6, not a monotone "cheap tails" story. Deep tails are fair; the
market simply prices a 95%-likely strike at 0.50. That hump is the thing to harvest.

## The trap the system sets (why LP1/LP2 failed)
LP1/LP2 traded the *between* buckets in the liquid mid. Those are the part of the partition with the
least divergence — priced tightly, edge ~0, and the round-trip friction (fee + exit spread) exceeds it.
The divergences concentrate at the **wedge hump** (D3/D4) and in the **set** (D7), which is exactly where
LP1/LP2 were not. That is the whole story of why "the sum total" lost: they were on the naive side of
the map by construction.

## What to do with this
- Treat this table as the design space. LP3 (wedge) and LP4 (set) are the two rows worth capital.
- Every future rule should be checked against the table: *which divergence does it harvest, and is it
  on the true side?* A rule that harvests none is another mid-trade and will lose to friction.
- Each row still needs a pre-registration on fresh data before it is evidence. This map is the "why",
  not the "proof".

## Reproduction
- Ladder partition: pull a live event's markets, map `strike_type`/`cap`/`floor` to integer win-sets,
  assert no gaps/overlaps (done above: GAPS=[] OVERLAPS=[]).
- Tail pricing: `markets` rows show tails at 0.01/0.02 vs adjacent buckets at 0.11–0.67.
- Bugs D1–D6: finding 11 + `analysis/rescore_orientation.py`.
