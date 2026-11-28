# SIG COLD OUTREACH — solo seller, one-off research package
# Target: Susquehanna International Group — event-contracts / prediction-markets desk
# Sender: [your name], independent quant researcher (solo)
# Re: Kalshi weather-market microstructure + a documented settlement wedge

---

## EMAIL (sendable as-is — fill the [brackets])

Subject: Kalshi weather markets — 1s microstructure + a documented +1°F settlement wedge

Hi [Name / "SIG event-contracts team"],

I'm an independent quant researcher (working solo, no firm) who has been capturing
and studying Kalshi's daily-temperature markets (KXHIGH* — 8 US cities) at 1-second
granularity. I'm reaching out because SIG is the lead market maker on Kalshi and is
actively building out prediction-market trading, and I have two things I believe are
directly useful to a weather-desk quoting strategy:

1. A **documented settlement wedge.** Across 2,648 city-days (8 cities, ~10 months),
   the official settlement value (The Weather Company) exceeds the maximum of *all*
   public METAR readings for the day by **exactly +1°F on 52.5% of days** — the single
   most common outcome. Settlements at-or-below the public max happen on only 36.9% of
   days; below the public max on 0.16%. The KXHIGH ladder resolves *strictly-greater*,
   so integer-adjacent ("boundary") strikes are mispriced by a market that assumes a
   symmetric residual. This is the structural driver of adverse selection on those
   strikes, and it is not publicly documented.

2. A **confirmed market-making edge** on these markets. A quoting-gate (pause quoting
   when takers chase or hit the thin side) that I pre-registered and validated on a
   sealed 7-day holdout: **+0.6¢/contract incremental, positive 7/7 days**, n≈28k fills.
   I can share the gate spec and the validation.

I'm offering a **one-off, NDA'd research package** (not a data subscription): a findings
report, the finding-8 settlement-gap calibration (city- and hour-specific), and a
derived, labeled microstructure dataset (1s books/trades, second-granularity, raw
top-of-book sizes stripped). Scope and terms in the attached one-pager.

Because I work independently, I keep this a single-buyer, completed-deliverable sale —
you get the file and the report, no ongoing feed obligation on either side.

Open to a 20-minute call? I can send the findings report under NDA before any
discussion of the dataset.

[Your name]
[email] · [phone] · [city/timezone]
Independent researcher — Kalshi daily-temperature markets

---

## ATTACHMENT: ONE-PAGE TERM SHEET

### What's included (the deliverable)
- **Findings report** (~15–25 pp): the settlement-wedge structure (the {0,+1,+2}
  residual distribution, city- and hour-specific, with the h≈15-freeze finding); the
  confirmed maker-switch gate (spec + 7/7-day validation summary); microstructure
  summary (adverse-selection by side/mid/spread, the boundary-strike concentration).
- **Finding-8 calibration:** the settled-vs-public-max gap model, per city × hour,
  as a usable calibration object (the irreplaceable piece — requires the 3-capture
  settlement joins + the obs↔EV alignment to rebuild).
- **Derived labeled dataset:** per-trade rows with gate-state, momentum/imbalance
  features, boundary/wedge tags, fill model, settled outcome. 1s capture, **rounded to
  the second, raw top-of-book sizes stripped** (anti-fingerprint). 8 cities, 3 captures.

### What's NOT included
- The raw 1s top-of-book-size tapes (available separately, larger consent surface).
- Any live feed / ongoing capture (this is a completed, static deliverable).
- Rights to resell the derived file to a third party without a separate agreement.

### License (proposed — negotiable)
- **One-off, single-buyer, perpetual** license to use the deliverable for internal
  research and trading.
- **NDA** in both directions before the findings report is shared.
- **No exclusivity on method** — I retain the right to publish aggregate findings and
  to sell a *similar* (not identical-file) package to a non-competing buyer.
- **Seller independence clause:** I remain an independent researcher; nothing in this
  agreement implies an ongoing service, employment, or exclusivity.
- **Delivery:** completed file + report, paid on delivery (or 50/50: half on NDA+report,
  half on dataset delivery). No recurring fee.

### Pricing (anchor — open to discussion)
- Findings report + calibration (the insight): **$[15k–25k]**
- + Derived labeled dataset (the file): **$[25k–50k]** all-in
- Rationale I'll offer if asked: the gate is worth ~$45k/yr to a desk capturing 10% of
  the qualifying flow; the wedge calibration removes a systematic 1°F bias from
  boundary-strike pricing. The package prices at a small fraction of the annualized
  value it unlocks, and at a premium to the cost of rebuilding the 3-capture +
  settlement-join + calibration in-house.

### The 11.1(b) position (for their counsel)
- Acquisition was via Kalshi's documented public JSON API (not website scraping).
- The derived file is a **transformed research product** (features + labels +
  calibration + settlement joins), not a retransmission of the raw feed; timestamps
  rounded to the second, raw book sizes stripped.
- We are happy to have Kalshi's written consent on file (we are separately opening that
  conversation) — this sale is structured to be consent-compatible.

### Why now (the timing hook)
- The settlement source switched NWS → The Weather Company on **Aug 14, 2026**; the
  wedge finding is fresh and post-switch.
- SIG is actively recruiting for prediction-market trading (public, Mar 2026) — this
  feeds a desk you're already staffing.

### Proof points (if they ask "why should I believe a solo researcher")
- Pre-registered, hash-frozen study design; two prior hypotheses rejected on sealed
  holdouts (drop-not-tune discipline).
- The gate result is on a **sealed 7-day holdout**, validated 7/7 days, n≈28k fills.
- The wedge is on **2,648 city-days** with a documented, regression-tested pipeline.
- Full raw output + reproduction scripts available under NDA.
