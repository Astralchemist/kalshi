# Raw primary-source captures — Kalshi official docs/API (fetched live 2026-11-20)

Collected directly from Kalshi's public API endpoints and its public regulatory document bucket by
`webfetch`/`curl` during the 2026-11-20 legitimacy audit (runs logged in `RUNS.md` as part of the
exploratory economics + compliance study). Every quote below is verbatim from the cited retrieval;
these are PRIMARY sources (platform self-descriptions and regulator-filed documents).

---

## A. Market object — live REST response, `GET /trade-api/v2/markets?series_ticker=KXHIGHNY&status=open`
**Retrieved 2026-11-20 ~12:35 UTC**, ticker `KXHIGHNY-26NOV20-T69` ("Will the maximum temperature be >69° on Nov 20, 2026?"`). Verbatim fields:

```json
"price_level_structure": "linear_cent",
"price_ranges": [ { "end": "1.0000", "start": "0.0000", "step": "0.0100" } ],
```

> `"rules_primary": "If the maximum temperature recorded at New York City (CLINYC) for Nov 20, 2026, is greater than 69\u00b0 fahrenheit according to The Weather Company, then the market resolves to Yes."`

> `"rules_secondary": "Not all weather data is the same. While checking a source like AccuWeather or Google Weather may help guide your decision, the official and final value used to determine this market is the maximum/minimum temperature as reported by the Weather Company.\n\nReading weather data\nPreliminary Weather Company data may be subject to rounding and conversion differences from the final reported value.\nUse caution when interpreting preliminary Weather Company readings.\n\nIf it is determined in the sole discretion of the Exchange that there is a material error in the initial non-preliminary publication, Expiration may be held until the publication of a non-materially-erroneous data revision or until the Expiration Date, whichever comes first. If no data is available at the end of this period, all markets will resolve to the last fair price determined by Kalshi. Please note that a status of \"Final\" on weather.com/kalshi is provided for convenience only, and does not guarantee data to be error-free and thus exempt from the above."`

Also present: `"settlement_timer_seconds": 300`, `"notional_value_dollars": "1.0000"`, `"early_close_condition"` states Last Trading Time 11:59 PM local regardless of data releases; expiration on the sooner of the first 7:00 or 8:00 AM ET after the day's data release, or one week later.

**Audit relevance:** (1) tick is $0.01 → KXHIGH temperature markets are NOT "Qualifying Small-Tick
Markets", so even Tier-3 taker rebates stay at the flat 50% level here (net ≈ $0.00875/contract at
mid); (2) the exchange itself warns that PRELIMINARY readings differ from FINAL settlement values
— the exact mechanism Study 4 hypothesizes ("chasing takers react to live station observations")
is formally acknowledged as a caution item, and Study 5 observation-vs-settled-value work is
observing precisely this gap (`data/s4-maker-switch/obs_*.jsonl` vs `expiration_value`).

## B. Series object — live REST response, `GET /trade-api/v2/series/KXHIGHNY`
**Retrieved 2026-11-20 ~12:36 UTC.** Verbatim:

```json
"additional_prohibitions": [
  "Persons who are employed by any of the Source Agencies are not permitted to trade on the Contract.",
  "Persons who hold any material, non-public information on the Underlying are not permitted to trade on the Contract."
],
"fee_multiplier": 1,
"fee_type": "quadratic",
"settlement_sources": [ { "name": "The Weather Company", "url": "https://weather.com/kalshi" } ],
"last_updated_ts": "2026-11-15T23:22:04.01983Z"
```

Plus contract-terms URLs: `https://assets.kalshi.com/contract_terms/GLOBALTEMPERATURE.pdf` and
`https://assets.kalshi.com/regulatory/product-certifications/GLOBALTEMPERATURE.pdf`.

**Audit relevance:** trading-prohibition clauses attach at SERIES level (not just account level):
source-agency employees and MNPI holders are banned from temp markets specifically. An
observation-based strategy must therefore rely ONLY on public feeds (METAR/NWS/TWC-published
values), never non-public feed access. Note obs.py records METAR(60s)/NWS(300s) public sources
only — compliant by construction.

## C. Product certification PDF — GLOBALTEMPERATURE.pdf (regulator-filed contract terms, pre-TWC version)
**URL:** https://assets.kalshi.com/regulatory/product-certifications/GLOBALTEMPERATURE.pdf
(fetched 2026-11-20; cached text extract kept alongside this file as
`GLOBALTEMPERATURE_certification_20260902.txt`). Verbatim excerpts:

> "Source Agency: The Source Agencies are, in hierarchical order, National Weather Service, the national weather service for \<area\> (e.g. Australian Bureau of Meteorology, the Met Office, etc.)."

> "● Only the first official non-preliminary report published by the Source Agencies that includes the relevant data will be used for resolution. Revisions after the Expiration Date are not included in the Payout Criterion."

> "● Contract resolution is based on the full precision reported by the Source Agency. Rounding by media outlets, secondary reporting, or third-party summaries does not affect resolution."

> "Minimum Tick: The Minimum Tick size for the Contract shall be $0.01."

> "**Position Accountability Level: The Position Accountability Level for the Contract shall be $25,000 per strike, per Member.**"

> "Expiration time: The Expiration time for the Contract shall be 10:00 AM ET."

(Part 40 appendix language names "Appendix C (Confidential) - Source Agency"; Source Agencies can
be added via Part 40 amendment. This PDF is the NWS-era certification; NYC dailies switched to
The Weather Company settlement 2026-08-14 per the Aug 27, 2026 Kalshi–TWC partnership release and
the live series object above, which lists TWC as the sole settlement source.)

**Audit relevance:** the $25k/strike position accountability level is what any multi-account
cap-evading scheme would be fighting against (see findings doc).

## D. Event Contracts Taker Rebate Program — Reg 40.6(a) filing letter + Appendix A/B
**URL:** https://kalshi-public-docs.s3.amazonaws.com/regulatory/notices/Event%20Contracts%20Taker%20Rebate%20Program.pdf
(filed Oct 14, 2026; effective via Exchange notice Nov 1, 2026; runs until **Dec 31, 2027** unless
amended/terminated. Full text extract cached alongside this file as
`event_contracts_taker_rebate_program_20261014.txt`.) Verbatim key passages:

Cover-letter purpose:

> "The purpose of the Program is to improve market structure by reducing, for Kalshi's most active Self-Clearing Members, the net effective taker fee in all Kalshi event contract markets and, in markets with narrow minimum tick sizes, to a level at or below $0.005."

Eligibility (who gets rebates):

> "'Eligible Participants' are Self-Clearing Members, except: (i) affiliates of Kalshi; and (ii) Introducing Brokers, Futures Commission Merchants, and customers thereof when transacting via the IB or FCM."

Tier schedule (Appendix A §5(A), Effective Volume = Σ p(1−p)c over fills):

| Rebate Tier | Min Monthly Effective Volume | Taker Rebate % |
|---|---|---|
| Tier 0 | 0 | 0% |
| Tier 1 | 2,000,000 | 15% |
| Tier 2 | 20,000,000 | 30% |
| Tier 3 | 100,000,000 | 50% (*+ enhancement in Qualifying Small-Tick Markets*) |

Enhancement formula (Appendix A §5(D)):

> "Enhanced Taker Rebate Per Contract = max [ 50% x Base Taker Fee, Base Taker Fee - \$0.005] [...] This enhancement is not available to Eligible Participants in Rebate Tier 0, 1, or 2."

Series conditions (must hold PER SERIES to get ANY taker rebate there):

> "(i) the Eligible Participant's Maker Volume Share in that Eligible Series exceeds 0.5%; and (ii) the Eligible Participant is a Net Liquidity Provider in that Eligible Series."

"Qualifying Small-Tick Market":

> "means an individual market within an Eligible Series whose minimum tick size, for prices between \$0.10 and \$0.90, is \$0.005 or smaller."

Anti-abuse language (Core Principle 3 section):

> "(d) Kalshi Rule 5.17's prohibitions on wash trading, pre-arranged trading, spoofing, and other disruptive or abusive practices apply to all transactions regardless of Program participation, and any transaction resulting from, or subject to inquiry or investigation for, potential violation of Rule 5.17, or any transaction cancelled or price-adjusted under Kalshi Rule 5.11, is excluded from Effective Volume, from the Series Rebate Conditions, and from Eligible Taker Fees under the Program."

> "Kalshi Rule 5.17 prohibits spoofing, layering, quote stuffing, wash trading, and other disruptive or abusive practices regardless of whether orders or transactions arise from Program participation. Kalshi surveillance capabilities include alerts for spoofing, layering, quote stuffing, concentrated or coordinated accounts approaching a Rebate Tier, monitoring for maker/taker patterns inconsistent with genuine two-sided liquidity, monitoring for wash trading, and monitoring for pre-arranged or coordinated or linked accounts, including common ownership, devices, IP addresses, or other linkage indicators."

No execution priority change (Core Principle 9):

> "The Program does not afford Eligible Participants any execution priority over other participants and does not alter the order matching engine, other order-execution protocols, or the priority of orders on the central limit order book."

And:

> "Kalshi has evaluated the Program's structure against potential manipulative and abusive trading risks, including the potential for a participant to engage in wash trading, pre-arranged trading, or other non-bona fide activity for the purpose of reaching a Rebate Tier threshold."

**Audit relevance:** (1) at Σ p(1−p)c units, Tier 1 = fee-base of 0.07×2M = $140k gross monthly
fees; Tier 3 EV=100M ⇔ ≈$7M/month — institutional scale only (SIG/Jump/Kalshi Trading class).
Retail/API makers keep paying nothing (maker multiplier default 0; `fee_type: quadratic,
multiplier 1` seen live on KXHIGHNY), and retail takers keep paying full fees. So the repo's core
cost conclusion ("only the maker seat is structurally favored") HOLDS for our scale as of Nov 2026,
but is now scaled-dependent rather than universal. (2) First documented articulation of Rule 5.17
surveillance detail incl. linked accounts across devices/IPs — direct relevance to multi-account
grey/black schemes.

---

*Cross-references:* secondary-source reporting with URLs+quotes collected by the background
research agents lives in `legal_raw_regulatory.md` (topics: CFTC designation history, current fee
schedule & timeline, HFT presence/deals, deanonymization case studies, manipulation enforcement
cases incl. Santos order, Polymarket US arc, weather-market participants/partnership) and
`legal_raw_rules.md` (ToS/rulebook/API terms). Do not cite anything marked UNVERIFIED there as
established fact.
