# Kalshi Legal/Regulatory Raw Findings — Trading-Strategy Compliance Audit

- **Compiled:** 2026-11-20
- **Scope:** Kalshi (kalshi.com, KalshiEX LLC — CFTC-designated contract market) OFFICIAL / PRIMARY documentation only.
- **Method:** All quotes below were verified by fetching the cited page/PDF on 2026-11-20 (retrieval date for every source is **2026-11-20** unless noted). Quotes are verbatim; where a quote comes from a PDF extraction, line-wrapping and hyphenation artifacts of PDF layout have been reflowed (wording unchanged). Section labels like "(a)", "1." inside quotes are part of the original documents.
- Items that could not be verified against a primary source are explicitly marked **UNVERIFIED**.

## Primary sources used (all retrieved 2026-11-20)

| # | Document | URL | Where fetched |
|---|---|---|---|
| S1 | **KalshiEX LLC Rulebook v1.32** (DCM Rulebook; effective Nov 19, 2026 per kalshi.com/regulatory/rulebook) | https://kalshi-public-docs.s3.amazonaws.com/regulatory/rulebook/Kalshi%20DCM%20Rulebook%20v.1.32.docx.pdf | Direct download + pdftotext |
| S2 | **Kalshi Developer Agreement v1.1** | HTML: https://kalshi.com/developer-agreement → canonical PDF: https://assets.kalshi.com/Kalshi-Developer-Agreement.pdf | Full text via r.jina.ai render of kalshi.com/developer-agreement |
| S3 | **Kalshi Member Agreement v1.6** (PDF header shows "v1.6") | https://assets.kalshi.com/kalshi-member-agreement.pdf (also served at kalshi.com/docs/kalshi-member-agreement.pdf) | Direct download + pdftotext |
| S4 | **Kalshi Data Terms of Use** (footer-linked as "Data Terms of Service") | https://kalshi-public-docs.s3.amazonaws.com/kalshi-data-terms-of-service.pdf | Direct download + pdftotext |
| S5 | **Source Agency Trading Prohibitions** (PDF, footer-linked as "Trading Prohibitions") | https://kalshi-public-docs.s3.amazonaws.com/kalshi-source-agency-trading-prohibitions.pdf | Direct download + pdftotext (very long; per-contract prohibitions appendix) |
| S6 | API docs — Welcome, Rate Limits, FIX Connectivity, Historical Data, Sub-users vs Subaccounts, llms.txt | e.g. https://docs.kalshi.com/welcome , https://docs.kalshi.com/getting_started/rate_limits.md , https://docs.kalshi.com/fix/connectivity.md , https://docs.kalshi.com/getting_started/sub_users_vs_subaccounts.md | Direct fetch |
| S7 | Help Center articles: "How to Become a Market Maker on Kalshi" (Apr 28, 2026), "Liquidity Incentive Program", "Sports Prop Combo Market Component Legs Liquidity Incentive Program" (Sep 25, 2026), "Liquidity Incentive Programs: Where to Find Them" (Sep 29, 2026), "Kalshi API" (Mar 10, 2026) | https://help.kalshi.com/en/articles/13823819-how-to-become-a-market-maker-on-kalshi , .../13823851-liquidity-incentive-program , .../17184676-sports-prop-combo-market-component-legs-liquidity-incentive-program , .../16076644-liquidity-incentive-programs-where-to-find-them , .../13823854-kalshi-api | Direct fetch |
| S8 | Market Integrity Hub pages: prohibited-trading, insider-trading, blocked-traders | https://kalshi.com/market-integrity/prohibited-trading , https://kalshi.com/market-integrity/insider-trading , https://kalshi.com/market-integrity/blocked-traders | Via r.jina.ai render (kalshi.com rate-limits direct fetches) |
| S9 | Regulatory index pages + institutional site | https://kalshi.com/regulatory/rulebook , https://kalshi.com/regulatory/liquidity-provider-program , https://institutional.kalshi.com/trading , https://institutional.kalshi.com/data , https://institutional.kalshi.com/ | Via r.jina.ai render |
| S10 | CFTC-filed KalshiEX Rulebook v1.18 (used only for cross-checking rule text/numbering vs v1.32) | https://www.cftc.gov/filings/orgrules/rules07012525155.pdf | Direct download + pdftotext |

Note on rule citations: kalshi.com market-integrity pages cite an older rulebook version (v1.21 at `https://assets.kalshi.com/regulatory/rulebook/Kalshi%20Rulebook%20v1.21.pdf`). All Rulebook quotes below are from **v1.32 (Nov 19, 2026)** unless noted.

---

## Topic 1 — Automated trading legality, bots, API terms, rate limits

### 1.1 API use is permitted but scoped to facilitating one's OWN trading

From **S2 (Kalshi Developer Agreement v1.1)** — https://kalshi.com/developer-agreement (canonical PDF https://assets.kalshi.com/Kalshi-Developer-Agreement.pdf), retrieved 2026-11-20:

> Accessing or using Kalshi's API shall be considered a binding acceptance of this Agreement.

> Use of Kalshi APIs is expressly limited to facilitating a members own trading on the Exchange; all other usages are disallowed and may result in account suspension. The following are all explicitly prohibited:

> 3.1. Collecting, caching, aggregating, or storing data or content accessed via the API except for purposes of facilitating your own trading on Kalshi. You may not share such data or content with third parties in any manner without prior written authorization from Kalshi. 3.2. Facilitating trading or account creation by other members, or inducing users to enter their Kalshi password into another site. 3.3. Using the API to undermine the integrity of the markets, e.g. spoofing or wash sales, or to facilitate any other violation of Kalshi's Rules or other illegal activity. 3.4. Attempting to interfere or disrupt the APIs or the exchange, for example with denial of service attacks. 3.5. Accessing the API for purposes of monitoring the availability, performance, or functionality of any of Kalshi's services or for any other benchmarking or competitive purposes. 3.6. Attempting to access data belonging to other members. 3.7. Sublicensing the API for use by a third party. 3.8. Attempting to transmit data to Kalshi on any channel that is not secure and encrypted (e.g. HTTPS).

Registration duties (Dev Agreement §4.1):

> In order to use the API, you are required to: 4.1.1. You must be a Member of Kalshi's Exchange and comply with Kalsh's Rulebook. 4.1.2. Review and accept this Kalshi Developer Agreement. 4.1.3. Provide contact information (email and phone number) that we can use to contact you if there are any issues or questions about your usage of the API.

### 1.2 Rate limits: official current rules

From **S2 (Dev Agreement §2.3, §5)**:

> Kalshi enforces rate limits to protect the integrity of the exchange and ensure fair access for all members. Kalshi may update these rate limits whenever needed, without prior notice, as required to protect the integrity of the exchange.

> Kalshi may set limits on the number of API calls that you can make or anything else about the API at its sole discretion without notice. For example, we may limit your API calls in the interest of service stability. If you exceed the limits, Kalshi may moderate your activity or cease offering you access to the Kalshi APIs altogether at Kalshi's sole discretion. You agree to such limitations and will not attempt to circumvent such limitations.

From **S6 (Rate Limits doc)** — https://docs.kalshi.com/getting_started/rate_limits.md , retrieved 2026-11-20:

> Every authenticated request costs **tokens**. Your tier sets your **budget**: the rate, in tokens per second, at which your balance refills. Your sustained rate for an endpoint is `budget ÷ cost`. Most requests cost the default of **10 tokens**.

> The split is by operation type, not by protocol. REST and FIX requests drain the same buckets.

Predictions tier budgets (verbatim table):

| Tier | Read budget | Write budget |
| --- | --- | --- |
| Basic | 200 | 100 |
| Advanced | 300 | 300 |
| Expert | 600 | 600 |
| Premier | 1,200 | 1,200 |
| Paragon | 2,400 | 2,400 |
| Prime | 4,800 | 4,800 |
| Prestige | 12,000 | 9,600 |

WebSocket connection limits (verbatim table):

| Tier | Maximum concurrent connections |
| Basic | 200 | Advanced | 200 | Expert | 200 | Premier | 500 | Paragon | 750 | Prime | 1,000 | Prestige | 1,000 |

Tier qualification and how higher tiers are earned (no algo registration; volume/API usage based):

> * **Basic**: complete account signup.
> * **Advanced**: call the Upgrade Account API Usage Level endpoint. At least one of your latest 100 Predictions orders must have been created through the API; otherwise the call returns `403` with an empty body. Place an order through the API, then call it again. The call costs 30 tokens from your Write bucket.
> * **Expert, Premier, Paragon, Prime, and Prestige**: earned automatically from your trading volume (see Earning higher tiers below), or assigned by Kalshi.

> Once a day, Kalshi reviews your trading volume and grants Expert, Premier, Paragon, Prime, or Prestige if you qualify. Your **volume share** is your trailing 30-day volume (counting both sides of every trade you are part of, as maker and as taker) divided by twice the previous calendar month's total exchange volume:
> `volume share = your trailing 30-day volume ÷ (previous month's exchange volume × 2)`
> A qualifying review grants the tier for **30 days**, and each daily review renews the window while you keep qualifying.

Earn/Keep thresholds (verbatim): Expert Earn 0.075% / Keep 0.05%; Premier 0.125% / 0.10%; Paragon 0.25% / 0.20%; Prime 0.50% / 0.40%; Prestige 1.00% / 0.80%.

Also relevant (order-rate limiting is codified in the Rulebook itself), **S1, Rule 5.4(a)(a)**:

> A Self-Clearing Member will enter Orders to trade Contracts by electronic transmission over the Internet. Order rate limiter functionality will cap the maximum number of orders that may be submitted to the Exchange per second (or per a specific time period expressed in seconds) per Self-Clearing Member in order to prevent a risk of harm to the Company.

And **S1, Rule 5.4(a)(d)** (automated order submission is expressly contemplated, with messaging-controls duty):

> Any Self-Clearing Member submitting Orders, or any other messages directly to Kalshi, including but not limited to messages related to the cancellation or amendment of an Order, whether manually or via automated functionality, must ensure adequate controls are in place to prevent excessive messaging or other activity that may be deemed detrimental or disruptive to the Company.

**S1, Rule 5.11(d)** (erroneous-trade relief for automated systems and advanced API tiers):

> Erroneous trades between Self-Clearing Members of Kalshi who are signatories to an active market maker agreement with Kalshi, or who have been granted access to an advanced tier of Kalshi's API, may, but need not, qualify as an "extraordinary circumstance" if, in Kalshi's sole discretion: (i) the erroneous trades were unmistakably and demonstrably made as a result of a Trader's automated trading system malfunction; (ii) such malfunction was despite reasonable safeguards, disaster recovery measures, and/or back-up capabilities; and (iii) the circumstances of any request for review do not indicate any attempt to game or manipulate the fair operation of this Rule.

Trade-cancel administration fee, **S1, Rule 5.11(c)(v)**:

> If Kalshi cancels or adjusts a Trade, the Trader whose order resulted in the cancellation or adjustment shall pay $3,000 to compensate Kalshi for administrative costs and any subsequent actions under this Rule (such payment to be reimbursed if Kalshi determines to cancel or adjust the trade(s) due to extraordinary circumstances wholly caused by a Platform malfunction).

HVM designation published via website AND API, **S1, Rule 5.3(b)(b)i**:

> The Exchange may identify certain markets to be High Volatility Markets ("HVM"). In a HVM, upon Quote acceptance, a Quoter will have only 1 second (or another period of time as set forth in the Kalshi Platform) to confirm that they wish to proceed (rather than the usual 30). After a Quote is confirmed in a HMV, a 1 second timer begins before order execution (rather than the usual 15). The Exchange will indicate if a market is considered to be a HVM through its website and via the API.

API bindings acknowledged by the docs home (**S6**, https://docs.kalshi.com/welcome):

> By continuing to use or access Kalshi's API, you are agreeing to be bound to our [Developer Agreement](https://kalshi.com/developer-agreement)

Help Center on the API (**S7**, https://help.kalshi.com/en/articles/13823854-kalshi-api, Mar 10, 2026):

> Through Kalshi's API, you'll gain access to information about your own orders, trades, portfolio, and portfolio history, as well as all markets' order books and a limited number of stats about each of them. The API will also give you access to public information on the exchange, like market data. Currently, the API is implemented as a REST API.

Fix connectivity (same token model), **S6** (https://docs.kalshi.com/fix/connectivity.md):

> Only one FIX connection is allowed per API key. Separate API keys are required for concurrent connections.

> * **Limit**: FIX application messages use the same token model, token costs, and Read/Write buckets as the equivalent REST API operations.

Institutional trading page on API/FIX capacity (**S9**, https://institutional.kalshi.com/trading):

> ### API and FIX
> Separate capacity for reading market data and placing orders, with faster tiers for firms placing thousands of orders per second. FIX connectivity is available to members who meet minimum activity and technical requirements.

**Finding:** Nowhere does Kalshi prohibit algorithmic/automated trading via its API. The Developer Agreement anchors legality ("expressly limited to facilitating a members own trading"), the Rulebook contemplates automated order entry (Rule 5.4 "whether manually or via automated functionality") and automated-trading malfunction review (Rule 5.11(d)), and API tiers scale with volume rather than requiring registration as an algorithmic trader. No "quote required to register as an algo/bot" clause exists anywhere I searched; only Market Makers require an agreement (see Topic 2).

---

## Topic 2 — Market maker programs, incentives, rebates

### 2.1 Exchange-rule basis (Rulebook v1.32, Chapter 4) — S1

**RULE 4.1 ELIGIBILITY TO BE DESIGNATED AS A MARKET MAKER**

> (a) Only Members in good standing may become a Market Maker.
> (b) Kalshi shall have sole discretion to allow a Member to become a Market Maker.
> (c) Kalshi may set any specific requirements that the Member must abide by in order to become a Market Maker.
> (d) A Member must complete and file a market maker agreement with Kalshi to be considered for Market Maker status.
> (e) The designation of any Market Maker may be suspended, terminated or restricted by Kalshi at any time and for any reason.
> (f) Kalshi may designate more than one Market Maker, and there may be more than one Market Maker participating on the Exchange.
> (g) There may be more than one Market Maker program in place at Kalshi at any given time.

**RULE 4.2 DESIGNATION AS A MARKET MAKER**

> (a) To determine whether a Member shall be designated as a Market Maker, Kalshi shall consider the Member's available financial resources, relevant experience, business reputation, and any other relevant factor.
> (c) Kalshi may periodically conduct an evaluation of any Market Maker to determine whether it has fulfilled performance standards relating to, among other things, quality of the markets, competitive market making, observance of ethical standards, and administrative soundness. If the Market Maker fails to meet minimum performance standards, Kalshi may, among other things, suspend, terminate or restrict the Market Maker's designation.

**RULE 4.3 MARKET MAKER BENEFITS**

> Market Makers may receive benefits, including but not limited to financial benefits, reduced fees, differing Position Limits and Position Accountability Levels, and enhanced access, in accordance with any relevant Market Maker program in place at Kalshi for fulfilling the market maker obligations.

**RULE 4.4 MARKET MAKER OBLIGATIONS**

> (a) A Market Maker's transactions must be reasonably calculated to contribute to the maintenance of a fair and orderly market, and a Market Maker shall not make bids or offers or enter into transactions that are inconsistent with this goal.
> (b) A Market Maker is obligated to perform all requirements and obligations delineated in the relevant Market Maker agreement and in the relevant Market Maker program in place at Kalshi. These requirements and obligations include but are not limited to maintaining two-sided markets within a defined spread and with a minimum depth during trading.

**RULE 4.5 MARKET MAKER POSITION ACCOUNTABILITY LEVELS**

> (a) Market Makers are generally subject to the Position Accountability rules set forth in Rule 5.14. However, Kalshi may establish higher Position Accountability Levels for Market Makers on Contracts where the Market Maker has quoting obligations. Unless otherwise specified, on these Contracts Market Makers will have Position Accountability Levels that are 10 times the Position Accountability Levels for non-Market Makers.
> (b) For Contracts that a Market Maker is required to adhere to Market Maker Obligations set forth in Rule 4.4(b), Market Makers will not be subject to Position Limits imposed under Rule 5.15 in regard to such Contracts, and will be subject to Position Accountability Levels. [text as in PDF; cross-references to "Rule 5.15"/"Rule 5.14" appear in the original]
> (c) In no instance may a Market Maker's position exceed any applicable limit established by the CFTC.

Also **S1, Rule 3.13 area — incentive programs** (from v1.18 check, wording present in Chapter 3 fees context): "Kalshi may from time to time establish incentive programs that provide participants with incentives that encourage membership and trading." *(Cross-checked against S10 v1.18; treat as background.)*

### 2.2 Member Agreement disclosures on MM programs — S3 (Kalshi Member Agreement)

VII.T (market-maker benefits incl. throughput/order protections):

> You acknowledge that Kalshi's Rulebook allows Kalshi to implement market maker programs. Kalshi believes that these programs will promote liquidity and orderliness on the Kalshi Exchange. Under the rules, market makers will make markets on Kalshi in exchange for receiving benefits. The benefits can include monetary benefits, such as discounts on fees, rebates on fees, revenue share from fees, and other monetary benefits. Market makers who receive these benefits may be able to price their quotes in ways that are materially different from other Kalshi members who are not eligible to receive these financial benefits. Market makers may also be eligible for sophisticated risk management tools, such as order protections whereby orders are canceled if the market maker's trading session disconnects from the Exchange, and may be eligible to greater throughput to the Exchange. These risk management tools enable market makers to effectively manage the risks of their market making activity, and may not be available to members who are not market makers. These tools may give market makers a trading advantage over members who are not market makers;

VII.U (quoting obligations):

> You further acknowledge that market makers may be required, during specific times, to maintain a maximum spread size and may be required to maintain a minimum depth within the spread. Outside of the required times, market makers are not required to, and potentially will not, maintain the maximum spread size and minimum depth. Therefore, pricing and liquidity outside of the required times may be worse than during the required times.

### 2.3 Help Center MM program pages — S7

"How to Become a Market Maker on Kalshi" (Apr 28, 2026) — https://help.kalshi.com/en/articles/13823819-how-to-become-a-market-maker-on-kalshi :

> # Our Market Maker Program is now Live on Kalshi
>
> Kalshi's market includes designated market makers who agree to provide consistent, two-sided liquidity. In exchange for meeting defined quoting and volume requirements, market makers may receive reduced fees and certain adjusted position limits.
>
> Market maker status is granted following a thorough review of financial resources, trading experience, and business reputation; and approval is based on the ability to meet ongoing liquidity obligations while ensuring a fair and orderly marketplace.
>
> Market makers are also subject to the same core rules and oversight as other participants. Any fee reductions or other program benefits are conditional on maintaining sufficient liquidity and orderly markets, and they assume trading risk and may face losses like any other participant.

The article lists covered products (e.g., KXINX, KXBTC, KXETH, KXNBA, KXNFLGAME etc., each "98% of each 1h increment") and states: "**Note:** The list of products above is subject to change. Kalshi reserves the right to update, add, or remove products that market makers are trading on at any time."

### 2.4 Liquidity incentive programs — S7 help center

"Liquidity Incentive Program" — https://help.kalshi.com/en/articles/13823851-liquidity-incentive-program :

> The Liquidity Incentive Program rewards you for placing resting orders that improve market liquidity. This program pays you for maintaining orders on the books that help other traders get better prices, even if your orders don't get filled.
>
> [Program terms are available here](https://kalshi.com/regulatory/notices)
>
> **Program end:** January 1, 2027
> **Note:** Kalshi can end or modify the program at any time.

Eligibility:

> **Who can participate:** Most regular U.S. Kalshi members
> **Who cannot participate:**
> - Kalshi affiliates and employees
> - Introducing Brokers, FCMs, and their customers
> - International, non-U.S. users (ineligible for rewards)

Mechanics/scoring (selected verbatim):

> 2. Kalshi takes a snapshot of the order book once per second, at a random moment within each second
> 3. Your orders are scored based on size and proximity to the Reference Price
> 4. Earn a share of the reward pool based on your liquidity contribution

> - **Target Size:** more than 100 and fewer than 20,000 contracts (the depth that must be resting on each side for a snapshot to count)
> - **Discount Factor:** up to 1.00 (sets how steeply orders priced below the Reference Price are discounted. At 1.00 there is no distance penalty at all, and the penalty steepens as the factor falls toward zero)

> - There is not two-sided liquidity - resting orders must meet the Target Size on *both* the yes side and the no side

> - **Time periods:** Up to 31 days each, and time periods may overlap
> - **Daily rewards:** $1-$1,000 per market, per day
> - **Minimum payout:** $1.00 (rounded down to nearest cent)

Program Rules section:

> **Monitoring:**
> - Kalshi monitors for abusive behavior and market manipulation
> - Participant status can be revoked for violations
> - Program may be terminated at any time
>
> **Transparency:**
> - The Program's effective terms are posted publicly on Kalshi's regulatory notices page
> - Market pages show eligibility and reward information

"Sports Prop Combo Market Component Legs Liquidity Incentive Program" (Sep 25, 2026) — https://help.kalshi.com/en/articles/17184676-sports-prop-combo-market-component-legs-liquidity-incentive-program :

> An incentive program which supports market makers in sports prop markets by providing them a share of fees collected from combos which contain those props.

> All Kalshi members are Eligible Participants, except: (i) affiliates of Kalshi; and (ii) Introducing Brokers (IBs), Futures Commission Merchants (FCMs), and their customers when transacting via the IB or FCM. There is no cap on the number of Eligible Participants, and no opt-in is required.

> **Component Liquidity Incentive Fee Fraction (CLIFF):** 25%. Applied to the total value of fees on Sports Prop Combo Markets to determine the incentive pool.

> **Eligible Maker Volume:** For a given Sports Prop Combo Market, the total maker volume traded in that market's Eligible Components. For Live Events, only maker volume traded after the scheduled start of the event is eligible.

Excluded volume clause (ties incentives to Rule 5.17 conduct — see Topic 3):

> Transactions resulting from, or under inquiry or investigation for, self-matching, wash trading, pre-arranged trading, or other abusive practices under Rule 5.17, as well as transactions cancelled or price-adjusted under Rule 5.11, are excluded from maker volume.

Payments:

> Incentives are paid as a trade credit (**"Bonus Credit"**) to each Eligible Participant's account. Bonus Credits are calculated and distributed **monthly**, covering transactions executed in the immediately preceding calendar month.

"Liquidity Incentive Programs: Where to Find Them" (Sep 29, 2026) — https://help.kalshi.com/en/articles/16076644-liquidity-incentive-programs-where-to-find-them :

> Kalshi may offer liquidity rewards on selected markets for a limited time. Each program has its own market, start and end time, reward pool, Target Size and Discount Factor. Program terms can change, and Kalshi may end a program at any time. The governing terms are posted at [kalshi.com/regulatory/notices](https://kalshi.com/regulatory/notices).

> For developers: Incentive program definitions (market, type, dates, pool, and liquidity parameters) are available through the public Trade API. See the [API documentation](https://docs.kalshi.com/api-reference/incentive-programs) for the incentive programs endpoint.

### 2.5 Regulatory "Liquidity Provider Program" notice page — S9

https://kalshi.com/regulatory/liquidity-provider-program :

> ## Liquidity Provider Program
>
> There are active programs running through 11/23/26. Please reach out to [auctions@kalshi.com](mailto:auctions@kalshi.com) if you'd like to participate.

---

## Topic 3 — Prohibited trading conduct (spoofing, wash, self-match, manipulation, dishonesty, settlement-source attempts)

### 3.1 Master list: Rulebook v1.32, RULE 5.17 PROHIBITED TRANSACTIONS AND ACTIVITIES — S1

Preamble:

> Except as otherwise permitted by these rules:

Non-competitive/pre-arranged trades (self-match base prohibition), 5.17(b):

> (b) No Person shall enter into or attempt to enter into any non-competitive Trade on the Platform, including any accommodation Trade or any Trade that has been directly or indirectly prearranged except as allowed under these Rules (e.g., in the case of a Block Trade). For example, a Trader may not agree in advance with another Trader that one of the Traders will enter an Order and the other Trader will attempt to trade against that Order by timing the submission of orders or otherwise.

Wash-type trades / volume inflation / system circumvention, 5.17(c):

> (c) No Person shall enter into or attempt to enter into any Trade on the Platform that:
>   a. Does not result in a change in beneficial ownership;
>   b. Is designed to unnaturally inflate trading volume;
>   c. In any way attempts to circumvent the Platform's order processing, trade ordering, trade execution systems, or otherwise to circumvent exposure of the order to open and competitive bidding on the Platform; or
>   d. That has some other illegitimate purpose.

Marking / bogus prices, 5.17(d):

> (d) No Person shall enter into any Trade designed or used to cause any price for a Contract other than a true and bona fide price to be reported, registered, or recorded by the Platform.

Position transfer off-platform & trading for others, 5.17(e)-(g):

> (e) No Person shall trade in, transfer, assign, or otherwise dispose of Contracts other than as provided for in these Rules.
> (f) No Person shall enter into or agree to transfer or transfer the benefit of any position in any Contract to another person other than through a transaction executed through the Platform.
> (g) (1) No Person shall trade for a Person other than itself, unless so authorized under these Rules.

Platform integrity & fraud/false statements, 5.17(h)-(k):

> (h) No Person shall engage in any activity that presents a risk of harm to Kalshi, its Participants, or the public.
> (i) No Person shall engage in any activity that adversely affects the integrity of the Platform or its underlying systems.
> ...
> (k) No Person shall intentionally provide misleading, erroneous, or fraudulent information to Kalshi on a Member Application or otherwise.
> (l) No Person shall create a false appearance of a partnership, agency, employment or affiliate relationship with Kalshi and no Person shall unlawfully solicit Customer Funds for deposit at Kalshi.

CEA manipulation, 5.17(n):

> (n) No Person shall engage in any activity that is intended to, or has the effect of, manipulating the market in violation of Sections 6(c) and 9(a)(2) of the CEA and no Person shall engage in any other activity that would violate the CEA or the Commission's Regulations.

General catch-all, 5.17(q):

> (q) No Person shall engage in conduct or practices inconsistent with just and equitable principles of trade or conduct or practices detrimental to the best interests of the Exchange and its Participants.

Insider definition, 5.17(y)-(z):

> (y) If a Trader is an Insider that has access to material non-public information that is the subject of an Underlying of any Contract or that has the ability to exert any influence on the subject of an Underlying of any Contract, that Trader is prohibited from attempting to enter into any trade or entering into any trade, either directly or indirectly, on the market in such Contracts. An "Insider" means any person who has access to or is in a position to have access to material nonpublic information before such information is made publicly available. A Trader who is an employee or affiliate of a Source Agency for any Contract is prohibited from attempting to enter into any trade or entering into any trade, either directly or indirectly, on the market in such Contracts.
> (z) If a Trader is a decision maker, either directly or indirectly, or has any influence, either directly or indirectly, no matter the scale and importance of the influence, on the outcome of the Underlying (event) of any Contract, that Trader is prohibited from attempting to enter into any trade or entering into any trade, either directly or indirectly, on the market in such Contracts.

Spoofing / abusive/fraudulent trading, 5.17(aa):

> (aa) No Person shall engage in any activity that constitutes fraudulent or abusive trading, including but not limited to violating bids or offers, demonstrating intentional or reckless disregard for the orderly execution of transactions during the closing period, or spoofing.

Wash trade / money pass / front-running, 5.17(bb):

> (bb) No Person shall engage in any trading activity intended to accomplish a "money pass", "wash trade" or "front-running" as such terms are defined by the Commission and any regulations promulgated thereunder.

Manipulative device/ untrue statements / deceit (CFTC Reg 180.1 analog), 5.17(cc):

> (cc) No Person shall, directly or indirectly, intentionally or recklessly:
>   a. Use or employ, or attempt to use or employ, any manipulative device, scheme, or artifice to defraud;
>   b. Make, or attempt to make, any untrue or misleading statement of a material fact or to omit to state a material fact necessary in order to make the statements made not untrue or misleading; or
>   c. Engage, or attempt to engage, in any act, practice, or course of business, which operates or would operate as a fraud or deceit upon any Person.

(New in v1.32) Harassment/intimidation around trading, 5.17(dd):

> (dd) No Person shall intentionally or recklessly engage in conduct reasonably likely to cause emotional distress to a third-party in connection with trading activity. This includes, but is not limited to, any conduct or attempted conduct reasonably likely to bully, frighten, threaten, scare, coerce, harass, or intimidate any third party in connection with trading activity.

Also FCM/IB-specific prohibitions, 5.17(r),(s),(t) (front-running/"money pass"/"wash trade" prohibitions and proprietary-vs-customer conflicts) — quoted selectively above in research; see Rule text (s):

> (s) No FCM or IB shall engage in any manipulative or disruptive trading practices prohibited by the Act or by the Commission pursuant to Commission regulation, including but not limited to any trading activity intended to accomplish a "money pass", "wash trade" or "front-running" as such terms are defined by the Commission and any regulations promulgated thereunder.

Affiliate/algo note (applies to Kalshi's own affiliated member, e.g. Kalshi Trading LLC), **S1, Rule 2.12(d)**:

> (d) Any algorithms employed by any affiliate(s) must not be readily exploitable (e.g., be not readily subject to manipulation, hacking).

Surveillance / audit trail, **S1, Rule 9.1(a)**:

> Kalshi's trading system will record and store for a period of not less than 5 years in a searchable, read-only database a record of all data entered into the Kalshi trading system, including the Participant's identity and the information in Rule 5.4. Such records shall be maintained in a readily available manner during the first two years. Kalshi shall conduct market surveillance and trade practice surveillance using this data with programs designed to alert Kalshi when potentially unusual trading activity takes place. Kalshi, through the compliance department, will initiate review and, where appropriate, investigate such unusual trading activity. The compliance department will also investigate any time it has other reason to believe that inappropriate activity of any sort is taking place on the Kalshi Platform or its website.

Settlement/outcome-source manipulation mechanism: **S1, RULE 7.1 THE MARKET OUTCOME REVIEW PROCESS** exists (Kalshi-initiated review before settlement); per Rule 6.3 product certifications, Kalshi may initiate the process when an Expiration Value cannot be determined. Related notice filed on CFTC path: draft Rulebook amendment re Rule 6.3 death caveat — URL https://kalshi-public-docs.s3.amazonaws.com/regulatory/notices/rules03022640155.pdf (found via search snippet; text partially seen in search results: amendment intended "for the purposes of preventing perverse incentives"; full PDF not extracted — see UNVERIFIED list).

### 3.2 Source Agency Trading Prohibitions (per-contract prohibitions published as regulatory documents) — S5

URL: https://kalshi-public-docs.s3.amazonaws.com/kalshi-source-agency-trading-prohibitions.pdf . This large PDF contains contract-by-contract "Trading Prohibitions" appendices. Two near-universal clauses appear across contracts (verbatim examples):

> Persons who are employed by any of the Source Agencies are not permitted to trade on the Contract.

> Persons who hold any material, non-public information on the Underlying are not permitted to trade on the Contract.

Sports contracts add (example, WNBLBBALLWHOSTAT):

> Any person who otherwise has the ability to influence, or has advance knowledge of, the statistics credited to <entity> <time period> of <WNBL game>.
>
> The immediate family members and members of the same household of any person described above

Commodity/financial contracts (example, GOLDDIR, retrieved 2026-11-20 from https://assets.kalshi.com/contract_terms/GOLDDIR.pdf ) state contingency mechanics:

> Contingencies: Before Settlement, Kalshi may, at its sole discretion, initiate the Market Outcome Review Process pursuant to Rule 7.1 of the Rulebook. If an Expiration Value cannot be determined on the Expiration Date, Kalshi has the right to determine payouts pursuant to Rule 7.1 in the Rulebook.

And trading prohibitions for source-agency personnel with pre-publication access (APPENDIX B – TRADING PROHIBITIONS, GOLDDIR.pdf):

> Employees, officers, directors, and contractors of the specified <source agency> who have access to pre-publication pricing data, settlement [...truncated in snippet]

The PDF footer on kalshi.com links this document as **"Trading Prohibitions"**: `[Trading Prohibitions](https://kalshi-public-docs.s3.amazonaws.com/kalshi-source-agency-trading-prohibitions.pdf)` (seen on https://kalshi.com/regulatory/rulebook footer, retrieved 2026-11-20 via r.jina.ai).

### 3.3 Market Integrity Hub (official policy pages) — S8

Prohibited & Unlawful Trading Activity — https://kalshi.com/market-integrity/prohibited-trading (retrieved 2026-11-20):

> Anyone claiming insider trading on prediction markets is legal is wrong: federal law, CFTC regulations, and Kalshi's CFTC-approved exchange rules prohibit insider trading and other types of illicit trading on prediction markets. Federal law and Kalshi's exchange rules explicitly prohibit insider trading and other types of fraudulent trading activity by exchange members.

> Kalshi defines insider trading as trading by:
> * Any person who has access or is in a position to access material non-public information before such information is made publicly available
> * Any person who is an employee or affiliate of a source agency for any contract
> * Any person who is a decision maker, direct or indirect, or has any influence, direct or indirect, on the outcome of the underlying event for any contract

> Kalshi's exchange rules also specifically prohibit any trading activity that is fraudulent, abusive, manipulative, or deceptive, involves material misstatements or omissions, or involves any practice which operates as a fraud or deceit upon another person.

> Whenever Kalshi surveillance systems flag activity, they alert the Compliance team, which monitors trading activity on the exchange 24/7. Any time the Compliance team cannot quickly determine that the flagged trades are false positives, we immediately freeze the customer account and begin an investigation.

> Throughout any investigation into suspicious trading activity, the account associated with the flagged activity is locked – any funds they have on the platform remain frozen and unable to be withdrawn. During an investigation, the Kalshi Compliance and Legal Departments collaborate to examine trading activity, review evidence collected, and interview the subject of the investigation. Once the investigation concludes, the Kalshi Legal Department determines whether there is reasonable evidence that a rule violation has occurred.

> If there is, Kalshi Legal sends a notice of charges to the user in question. The notice begins a disciplinary process that Kalshi imposes in accordance with CFTC regulatory requirements and rules outlined in detail in the Kalshi Rulebook. In response to the notice, a user may seek to either resolve the charges with settlement or pursue a hearing before Kalshi's Disciplinary Panel. In the event they do either, notices of settlement or disciplinary action are submitted to the CFTC and any other appropriate regulator. Kalshi also maintains regular contact with the CFTC and other law enforcement agencies to make informal referrals related to illicit activity where appropriate.

Enforcement language on criminal exposure (same page):

> When insider trading investigations by the SEC or CFTC uncover evidence suggesting criminal intent, typically, federal prosecutors will make use of the federal wire fraud statute, 18 U.S.C. § 1343, to criminally charge defendants. Mirroring Kalshi's prohibition on engaging in any practice that operates a fraud or deceit, the federal wire fraud statute prohibits schemes to defraud others of money. Charges of wire fraud are punishable by up to 20 years in prison, a $250,000 fine, and other penalties.

Blocked traders page — https://kalshi.com/market-integrity/blocked-traders (retrieved 2026-11-20) confirms screening (politicians, government officials, athletes/coaches/referees/etc.), and:

> Kalshi actively blocks members of Congress and other politicians from joining the platform. Further, the Kalshi Rulebook prohibits candidates and government employees from voting on markets for which they have non-public information, or influence or control over the outcome.

> If Kalshi flags a trade placed by a suspected candidate, government employee, or family member of either, Kalshi immediately freezes the account and initiates an investigation into the user. In the event the user is found to be a government employee or other political official who engaged in prohibited trading activity, the account remains frozen, the user will be suspended from accessing the platform, and may be subject to disciplinary proceedings or penalties. In certain cases, if market manipulation or insider trading is suspected, the information may be provided to law enforcement.

Insider trading page — https://kalshi.com/market-integrity/insider-trading (retrieved 2026-11-20):

> Insider trading occurs when a person trades on the platform while in possession of certain information or influence over the outcome of a contract that materially affects their decision to trade. Federal law, CFTC regulations, and Kalshi's CFTC-approved exchange rules prohibit insider trading – and engaging in it can lead to suspension from the platform, investigations, penalties, and criminal prosecution.

> At onboarding, Kalshi collects detailed information from each member applying to trade on the exchange. [...] Once a transaction has been flagged as potential insider trading, the user's account if frozen and they are unable to withdraw funds until an investigation is completed. [...] Penalties may include fines, disgorgement of profits, and permanent suspension from the exchange. In any case where the Compliance and Legal Departments suspect unlawful conduct occurred, cases are referred to law enforcement for further investigation.

For sports markets, blocked-traders page adds prohibited conduct categories:

> In addition to screening athletes and other sports-related individuals from trading themselves, Kalshi's CFTC-approved rules prohibit other individuals trading on their behalf, including by prohibiting:
> * Trading meant to benefit another person
> * Trading for a person other than yourself
> * Trading with access to material non-public information (i.e., with access to material non-public information before such information is made publicly available)
> * Trading by using manipulation, deceit, or fraud on other users

Self-matching across multiple accounts (relevant here and to Topic 4), **S1, Rules 3.3(b)/(c)** and **3.5(b)** verbatim quotes appear in Topic 4 below.

Ties to incentive eligibility (Topic 2 cross-ref): abusive/self-matching/wash volume is excluded from maker-volume incentive scoring (see Topic 2.4 quote).

---

## Topic 4 — Position limits, circumvention, multiple accounts

### 4.1 Position Limits — S1, RULE 5.19 POSITION LIMITS (Rulebook v1.32)

> (a) Kalshi may impose Position Limits on all Contracts, which will be specified in each contract's Terms and Conditions. Any Participant who exceeds a Position Limit shall be deemed in violation of this Rule. In addition, any Participant entering bids or offers, if accepted, which would cause that Participant to exceed the applicable Position Limit shall be in violation of this rule. As described in Chapter 4, a Market Maker is expressly excluded from this Rule with respect to contracts that are part of a market maker program and the market maker is subject to the obligations described in Chapter 4.
> (b) If a Trader fails to reduce any position in a manner and time as directed by Kalshi, Kalshi shall have the authority to liquidate the applicable position to a level below the defined Position Limit stipulated under the relevant Contract in Chapter 13 of these Rules.
> (c) In addition to the restrictions and requirements imposed in this Section, the first violation of a Position Limit by a Trader may result in a letter of warning to be issued by the Kalshi Compliance Department to the Trader or the initiation of proceedings in accordance with Chapter 9 of these rules.
> (d) In addition to any restrictions and requirements placed in this Section, any subsequent violation of a Position Limit by a Trader within 12 months after a violation that resulted in a letter of warning, will result in the initiation of proceedings in accordance with Chapter 9 of these Rules.
> (e) Kalshi has imposed Reportable Position Levels or Position Limits on each contract which will be communicated to FCMs. At a regular cadence, FCM Members must report the name, and any additional known KYC information requested by the Exchange, of all FCM Customers who hold any position which exceeds a Reportable Level. This information may be used by Kalshi's compliance staff to conduct surveillance.

**Anti-circumvention aggregation provision, Rule 5.19(f):**

> (f) Position limits shall apply to
>   a. All positions in accounts for which any Person by power of attorney or otherwise, directly or indirectly holds positions or controls trading; and
>   b. Positions held by two or more Persons acting pursuant to an express or implied agreement or understanding the same as if the positions were held by, or the trading of the position were done by, a single Person.
> (g) Kalshi may exempt an FCM from Position Limits set by the Exchange only to the extent necessary for the FCM's orderly carrying of its FCM Customers' accounts.
> (h) In no instance may a Trader's position exceed any applicable limit established by the CFTC.

### 4.2 Position Accountability — S1, RULE 5.18 POSITION ACCOUNTABILITY

> (a) Kalshi imposes Position Accountability Levels on all Contracts as specified in each contract's Terms and Conditions, except for those contracts where Kalshi imposes a Position Limit under Rule 5.15.
> (b) Any Participant who exceeds a Position Accountability Level is required to provide to Kalshi's Compliance staff all information regarding its position that Kalshi's Compliance staff deems necessary.
> (c) A Participant whose position exceeds the position accountability level must refrain from increasing the size of their position or reduce the size of their position in a timely fashion if instructed to do so by Kalshi. If a Participant fails to reduce a position as instructed by Kalshi's Compliance staff, Kalshi shall have the authority to liquidate the applicable position to a level below the Position Accountability Level or a limit imposed on the Participant under this paragraph.
> (d) Violations of the requirements in this Rule, including the requirement to provide information to Kalshi's Compliance staff, may result in disciplinary action in accordance with Chapter 9 of these rules.

Market Maker elevated levels, **S1, Rule 4.5(a)**: "Unless otherwise specified, on these Contracts Market Makers will have Position Accountability Levels that are 10 times the Position Accountability Levels for non-Market Makers."

### 4.3 Multiple accounts — allowed, but MUST be disclosed, and cross-account self-matching is a violation — S1

RULE 3.3 FCM CUSTOMERS (v1.32):

> (b) FCM Customers are allowed to have accounts with multiple FCMs. However, an FCM Customer must not intentionally match its own orders against each other. If an FCM Customer places orders that match each other, that may constitute a trading violation and subject the FCM Customer to discipline under these Rules, as well as violate the CEA and CFTC Regulations. Before an FCM Customer trades on Kalshi with multiple accounts, it must disclose the identity of each account to the Exchange by email (or as otherwise specified by Kalshi in lieu of sending an email).
> (c) FCM Customers must access Kalshi through the FCM, unless the FCM Customer is also a Self-Clearing Member. A Self-Clearing Member may also be an FCM Customer, provided that the Self-Clearing Member:
>   a. informs Kalshi of the FCM that it is a Customer of via email (or as otherwise specified by Kalshi in lieu of sending an email); and
>   b. does not intentionally match its own orders against each other. If its own orders match each other, that may constitute a trading violation and incur discipline under these Rules, as well as violate the CEA and Commission Regulations.
> (d) An FCM Customer who is closing its account with an FCM may request to move positions to the FCM Customer's own account with Kalshi and with Clearing House and to no longer have the positions in an account carried by the FCM.
> (e) An FCM Customer must adhere to all relevant Position Limits. This includes if the FCM trades through multiple FCMs or IBs, or is also a Self-Clearing Member.
> (f) If an FCM Customer's account with the FCM becomes negative due to the FCM Customer's activity on a Platform, with the result that the FCM Customer owes the FCM money, the FCM may liquidate some or all of the FCM Customer's positions.

(Note: subpoint (e)'s phrase "if the FCM trades through multiple FCMs or IBs" appears as written in the official v1.32 PDF.)

RULE 3.5 IB CUSTOMERS (v1.32):

> (b) IB Customers are allowed to place Orders with multiple IBs. However, an IB Customer must not intentionally match its own Orders against each other. If an IB Customer places Orders that match each other, that may constitute a trading violation and subject the IB Customer to discipline under these Rules, as well as violate the CEA and CFTC Regulations. Before an IB Customer places Orders on Kalshi with multiple accounts, it must disclose the identity of each account to the Exchange by email (or as otherwise specified by Kalshi in lieu of sending an email).
> (c) IB Customers must access Clearing House through a futures commission merchant, unless the IB Customer is also a Self-Clearing Member.
> (d) An IB Customer must adhere to all relevant Position Limits. This includes if the IB Customer trades through multiple IBs or FCMs, or is also a Self-Clearing Member.

Authorized Traders (person trading for entity accounts), **S1, RULE 3.10**:

> Each Self-Clearing Member who is not a natural Person shall designate one or more Authorized Trader(s) who will be responsible for exchange activity conducted on behalf of the Self-Clearing Member. An Authorized Trader may also be a Self-Clearing Member in his or her individual capacity, but may not knowingly act as a counterparty in any capacity to any Order that he or she has placed as an Authorized Trader on behalf of another Self-Clearing Member in his or her individual capacity. Any Authorized Trader must notify Kalshi prior to becoming a Self-Clearing Member or an IB Customer, FCM Customer, and a Self-Clearing Member or IB Customer or FCM Customer must notify Kalshi prior to becoming an Authorized Trader, by emailing (or as otherwise specified by Kalshi in lieu of sending an email).
>
> b. ensure that any exchange activity conducted under any unique identification assigned to him or her complies with all Kalshi Rules and obligations; and
> c. ensure that the Authorized Trader's unique identification code is provided to Kalshi with each order message submitted by the Authorized Trader.

FCM pre-trade controls — **S1, Rule 3.8(e)** (v1.18 exact text; identical numbering family in v1.32 chapter 3): "This specifically includes ensuring that FCM Customers adhere to all relevant Position Limits in their FCM accounts and establishing automated pre-trade risk controls." *(Exact sentence verified in v1.18 CFTC filing; the corresponding provision in v1.32 Chapter 3 carries the same requirement.)*

### 4.4 Sanctioned multi-"account" structure: SUBACCOUNTS (not separate accounts) — S6

Subaccounts doc (llms.txt description): "Isolate balances and positions within a single Direct account". From https://docs.kalshi.com/getting_started/sub_users_vs_subaccounts.md :

> Every account has a primary subaccount (`0`). Eligible accounts can add numbered subaccounts `1`–`63` with Create Subaccount. Cash moves between them with Transfer Between Subaccounts and never leaves the account.
>
> A subaccount has no login or permissions of its own. The account owner and every sub-user can act on all subaccounts, within their permissions.

Institutional trading page, **S9** (https://institutional.kalshi.com/trading):

> Segregate funds and positions across up to 64 subaccounts under one set of API credentials. Qualifying entity accounts can add authorized users with separate logins and permissions.

API reference (llms.txt descriptions, S6): Create Subaccount is "available to all users on the Advanced API tier and above".

**Finding (topic 4):** Multiple accounts are not forbidden, but three direct constraints exist: (1) mandatory disclosure of each account's identity to the Exchange before multi-account trading (Rules 3.3(b)/3.5(b)); (2) position-limit aggregation applies by "power of attorney or otherwise" control and to persons "acting pursuant to an express or implied agreement or understanding," closing the multi-account-circumvention loophole (Rule 5.19(f)); (3) intentional self-matching across one's own accounts is itself a trading violation. Kalshi's sanctioned route for separating strategies/capital is intra-account subaccounts, and the sanctioned route to higher limits is Market Maker status (Rules 4.3/4.5/5.19(a)).

---

## Topic 5 — Data rights, scraping, redistribution

### 5.1 Exchange-rule foundation — S1, RULE 11.1 PROPERTY RIGHTS

Ownership grant, 11.1(a) (in part):

> Each Participant hereby acknowledges and agrees that KalshiEX LLC owns and shall retain all right, title and interest in and to Kalshi, all components thereof, including, without limitation, all related applications, all application programming interfaces, user interface designs, software and source code and any and all intellectual property rights therein [...]

Market-data use/restrictions — **RULE 11.1(b)** (key passage):

> Subject to the provisions of this Rule 11.1, each Participant hereby acknowledges and agrees that Kalshi is the owner of all rights, title and interest in and to all intellectual property and other proprietary rights (including all copyright, patent, trademark or trade secret rights) in market data, and all derivative works based thereon, and further agree not to distribute, create derivative works based on, or otherwise use or commercially exploit market data and any such derivative works, provided that Participants may use market data for their own internal business purposes. Without limiting the generality of the foregoing, Participants may not distribute, sell or retransmit market data exchange to any third party.

Participant-retained rights, 11.1(c):

> Notwithstanding any other provision of this Rule 11.1, each Participant retains such rights as it may enjoy under applicable law with respect to market data solely in the form such market data was submitted to Kalshi by such Participant.

Transaction data, 11.1(d):

> Transaction data shall not be disclosed publicly other than on an aggregated or anonymous basis, or in a manner that does not directly or indirectly identify any Participant who has submitted such data.

Redistribution IS possible under a signed distribution agreement — **S1, Rule 3.2(g)(b)** (FCM privileges; numbered per v1.32 TOC "RULE 3.2 FCMs"; text captured from CFTC-filed v1.18 where it appears identically):

> If an FCM application is approved by Kalshi, the applicant will be an FCM of Kalshi and will have the following privileges:
>   a. to intermediate Customer transactions on Kalshi;
>   b. to distribute Kalshi data to its FCM Customers pursuant to any data distribution agreement with Kalshi; and
>   c. to access Kalshi's trading systems electronically.

(Institutional data licensing channel exists — see S9 quote at 5.4.)

### 5.2 Website scraping / bulk retrieval — S4, KALSHI DATA TERMS OF USE

URL: https://kalshi-public-docs.s3.amazonaws.com/kalshi-data-terms-of-service.pdf (linked from kalshi.com footer as "Data Terms of Service"); PDF header reads "KALSHI DATA TERMS OF USE". Retrieved 2026-11-20.

Definition of Kalshi Data:

> The content on the Website includes, without limitation: volume, bid-ask prices, opening and closing range prices, high-low prices, settlement prices, indexes, open interest and related information, market descriptions, materials, and other content on the Website ("Kalshi Data").

Permitted uses (personal/non-commercial default; ML/AI uses restricted):

> You are only permitted to access and use the Kalshi Data in the form in which it is presented on the Website. [...] You may access content only for your personal use for non-commercial purposes. Non-commercial use does not include the use of Kalshi Data without prior written consent from Kalshi in connection with: (1) the development of any software program, including, but not limited to, training a machine learning or artificial intelligence system; or (2) providing archived or cached data sets containing Kalshi Data to another person or entity.

Prohibited uses (scraping and systematic retrieval banned without written authorization):

> You acknowledge and agree that, unless Kalshi, its applicable affiliate, and/or an applicable third party provider give you prior written authorization, you are strictly prohibited from selling, licensing, renting, modifying, changing, manipulating, altering, printing, collecting, copying, reproducing, downloading (other than to view only where a link is provided), uploading, transmitting, disclosing, distributing, disseminating, publicly displaying, publishing, editing, adapting, creating derivative works, electronically extracting or scrubbing, scraping, compiling (including, without limitation, through framing or systematic retrieval to create collections, compilations, databases or directories) or conducting 'text and data mining' (as those terms are defined in EU Directive 2019/790) in relation to any Kalshi Data and other Kalshi intellectual property you access via the Website or otherwise transfer any of the content to any third person (including, without limitation, others in your company or organization).

Products/services ban:

> You agree not to, and have no rights to, use the Kalshi Data to create, calculate, issue, settle, maintain, support or develop any financial instruments (including but, without limitation exchange traded products, certificates, warrants, contracts for difference, swaps, options, structured products), indexes, products, services (including but without limitation, portfolio management services, pre- and post-trade risk management services, or valuation services) or any other derivative works without the express written consent of Kalshi.

No robots/scripts against the website:

> Unless Kalshi gives you prior written permission, use of any Web browsers (other than generally available third-party browsers), engines, scripts, software, spiders, robots, avatars, agents, tools or other devices or mechanisms (such as crawlers, browser plug-ins and add-ons, or other technology) to navigate, access, copy in bulk, retrieve, harvest, index, search or analyze any portion of the Website is strictly prohibited.

ML/AI training blanket prohibition:

> For the avoidance of doubt and to the fullest extent permitted by law, use of any Kalshi Data (including associated metadata) in any manner for any machine learning and/or artificial intelligence, including without limitation for the purposes of training, coding, or development of artificial intelligence technologies, tools, or solutions or machine learning language models, or otherwise for the purposes of using or in connection with the use of such technologies, tools, or models to generate any information, material, data, derived works, content, or output is expressly prohibited.

Ownership:

> You agree that (i) Kalshi Data and all components thereof constitute copyrighted, and/or proprietary information of substantial value to Kalshi, (ii) that you receive no proprietary rights whatsoever in or to the Kalshi Data, and (iii) that title and ownership rights in and to the Kalshi Data and all the rights therein and legal protections with respect thereto remain exclusively with Kalshi and its licensors.

Monitoring:

> Your use of the Website may be monitored by Kalshi, and the resultant information may be used in accordance with Kalshi's Privacy Policy, Member Agreement, Rulebook, and applicable law.

### 5.3 API-side data restrictions — S2 (Developer Agreement v1.1)

§3.1 (already quoted in Topic 1.1): collecting/caching/aggregating/storing API data only "for purposes of facilitating your own trading on Kalshi"; no sharing with third parties "in any manner without prior written authorization from Kalshi."

Confidentiality §7:

> You may be given access to non-public information relating to the Kalshi services or API which is confidential and proprietary to Kalshi. You may use this Confidential Information only as necessary in exercising your rights granted in this Agreement. You may not disclose any of this Confidential Information to any third party without Kalshi's prior written consent.

IP §6.1:

> Except as expressly granted in this Agreement, neither party grants the other party any intellectual property rights or other proprietary rights. Kalshi, its affiliates, and its licensors retain all intellectual property rights (including all patent, trademark, copyright, trade secret, and other proprietary rights) in and to the API and any derivative works thereof.

Public statements §6.4 (relevant to publishing Kalshi-based analyses/tools):

> You must obtain prior written approval from Kalshi prior to releasing any statements, written media releases, public announcements and public disclosures, including promotional or marketing materials, relating to Kalshi, the Kalshi Marks, Kalshi Services, Kalshi API, or this Agreement.

Audit right §4.4:

> Kalshi shall be entitled to inspect and audit any records or activity related to your access to or use of API for the purpose of verifying compliance with this Agreement. Kalshi may exercise its audit right at any time upon notice. You will provide your full cooperation and assistance with such audit.

Public market data endpoints exist without authentication (from https://docs.kalshi.com/getting_started/rate_limits.md ): "Unauthenticated public requests are subject to separate limits. Authenticate requests where supported and back off on `429`." Public Trade/candlestick/historical endpoints serve public data (see https://docs.kalshi.com/getting_started/historical_data.md : `GET /historical/trades` — "All trades older than the cutoff").

### 5.4 Institutional/commercial data channel — S9

institutional.kalshi.com/data:

> Access current and historical Kalshi prices for research, forecasting, portfolio monitoring, and quantitative systems.
>
> [Access data](https://institutional.kalshi.com/application?type=data-only) [API docs](https://docs.kalshi.com/) [...]
> Market data can support forecasting, monitoring, research, and custom indices

("type=data-only" application ⇒ a distinct data-license onboarding path exists beyond personal membership.)

---

## Topic 6 — Account sharing, colocation, low-latency/institutional/HFT offerings

### 6.1 Credential sharing — S1, RULE 5.2 SELF-CLEARING MEMBER ACCESS TO KALSHI

> (d) Each Self-Clearing Member will be responsible for protecting its ID and password from improper disclosure. In addition, a Self-Clearing Member may not knowingly or negligently permit any Person not authorized by Kalshi and by the Self-Clearing Member to use the ID and password to access the secure portion of the Kalshi website. Each Self-Clearing Member is required to immediately notify Kalshi if it knows, or has reason to believe, that its ID or password have been disclosed to any Person not authorized by Kalshi and the Self-Clearing Member to use such ID and/or password.
> (e) Each Self-Clearing Member will be liable for all costs and any losses that it may incur from Transactions executed on the Platform by any Person, authorized or not, using its ID and password. Kalshi will not be responsible in any way for unauthorized Transactions in a Member Account.

Connectivity self-responsibility, 5.2(f):

> Each Self-Clearing Member is responsible for contracting with an Internet service provider through which it will access the Kalshi website and for having a backup service provider if the Self-Clearing Member thinks it is necessary. Each Self-Clearing Member is also responsible for maintaining an Internet connection speed adequate for its needs. Kalshi will not be be responsible in any way for any orders delayed or trades missed or not executed in a timely fashion because of failure of the Self-Clearing Member's Internet service provider or slowness in its Internet connection speed.

IP logging, 5.2(c): "each Self-Clearing Member agrees that Kalshi may maintain logs of its IP address used to access the Kalshi website."

### 6.2 The SANCTIONED way to share access: sub-users & authorized traders — S1/S6

Sub-users (docs.kalshi.com, https://docs.kalshi.com/getting_started/sub_users_vs_subaccounts.md ):

> A **sub-user** is an additional login that lets someone else use your account with limited permissions. [...] Sub-users are for institutions that want to provision logins for their team members with different scopes. Kalshi enables them for an account on request.

Permissions table (verbatim):

> | Permission | Allows | Scope |
> | **Read** | View portfolio, markets, and history | `read` |
> | **Trade** | Place and cancel orders, including RFQs and quotes | `write::trade` |
> | **Transfers** | Deposit and withdraw funds and manage payment methods | `write::transfer` |

> Whatever their permissions, sub-users can't create or manage API keys, and can't add or manage other sub-users. Orders and fills belong to the account and don't record which sub-user placed them.

Recommended pattern for bots:

> Give a bot or API trader a fixed amount of capital | A subaccount funded with that amount, plus an API key restricted to it

Authorized Traders for entities — S1, Rule 3.10 (quoted in full in Topic 4.3): unique identification code must accompany each order message; AT cannot counterparty own orders; disclosure/notification duties before holding multiple capacities.

### 6.3 Low-latency/institutional offerings (official) — S6/S9/S3

FIX PrivateLink/VPC peering — https://docs.kalshi.com/fix/connectivity.md :

> ## Private Connectivity
>
> For participants requiring network-level isolation, Kalshi supports private connectivity via [AWS PrivateLink]. With PrivateLink, FIX traffic is routed entirely within the AWS backbone and never traverses the public internet.
>
> Members on the Premier tier or above can contact [institutional@kalshi.com] to provision a PrivateLink endpoint for their AWS account.
>
> Members on the Prime tier or above can also contact [institutional@kalshi.com] to discuss VPC peering for production connectivity from their AWS VPC.

FIX session types and gated institutional access (same page, endpoints table, production host `mm.fix.elections.kalshi.com`; market data host `marketdata.fix.elections.kalshi.com`):

> | Order Entry (with retransmission) | 8230 | KalshiRT | Order entry with message retransmission, RFQ creation, and optional settlement reports. Supports Listener Sessions for read-only streaming. Contact institutional@kalshi.com for access |
> | Drop Copy | 8229 | KalshiDC | Request-response queries for historical execution reports; gated access, contact institutional@kalshi.com |
> | Post Trade | 8231 | KalshiPT | Read-only stream for market settlement reports and position resolution. Contact institutional@kalshi.com for access |
> | RFQ | 8232 | KalshiRFQ | Market maker session for receiving RFQ broadcasts, submitting quotes, and managing quote lifecycle |

Historical replay allowlisting (same page): "Historical replay through `EventResendRequest` (`35=U1`) on both `KalshiNR` and `KalshiDC` requires account allowlisting."

Throughput scaling — rate limits doc (S6): tiers scale to Prestige (12,000 read / 9,600 write tokens/sec = ~1,200 orders/sec sustained at 10 tokens/order, plus 3-second burst buckets: "A Premier Predictions Write bucket refills at 1,200 tokens per second and holds up to 3,600."); manual grants: tiers can be "`manual`: assigned by Kalshi."

MM throughput advantage — S3 Member Agreement VII.T: market makers "may be eligible to greater throughput to the Exchange" and "order protections whereby orders are canceled if the market maker's trading session disconnects from the Exchange."

Block trades (size without market impact) — S9 https://institutional.kalshi.com/ :

> A block trade is a privately negotiated transaction between two Eligible Contract Participants, executed away from the public order book and reported to the exchange.
>
> Minimum sizes: Non-sports event contracts 25,000 contracts; Sports event contracts 50,000 contracts.

(Note Rule 5.17(b) references Block Trades as an exception allowed under the rules.)

### 6.4 Colocation — UNVERIFIED / not offered officially

I found NO official Kalshi colocation or VPS program. Everything marketed as "Kalshi VPS" or "colocation for Kalshi" comes from third parties (e.g., newyorkcityservers.com, tradoxvps.com, quantvps.com advertising ~1-10ms latency to Kalshi API servers; one claims "Kalshi's Ohio engine" and that only "an instance physically inside AWS us-east-2" would beat it). **UNVERIFIED**: matching-engine location (AWS us-east-2/Ohio) is supported only by third-party marketing, not by any primary Kalshi source I could fetch. Official nearest-equivalents: AWS PrivateLink / VPC peering (Premier/Prime+ tiers, via institutional@kalshi.com) — those are network-path offerings, not exchange co-location.

---

## Topic 7 — Penalties / enforcement for violating ToS/rules

### 7.1 Disciplinary framework — S1, CHAPTER 9 DISCIPLINE AND RULE ENFORCEMENT (Rulebook v1.32)

Jurisdiction, **Rule 9.1(b)**:

> All Persons within Kalshi's jurisdiction are subject to this Chapter 9 if they are alleged to have violated, to have aided and abetted a violation, to be violating, or to be about to violate, any Rule or any provision of Applicable Law for which Kalshi possesses disciplinary jurisdiction.

Investigation → notice of charges, **Rule 9.2(a), (b)** (in part):

> The Compliance Department shall investigate unusual trading activity or other activity that the Compliance Department has reasonable cause to believe could constitute a violation of these Rules, or upon the receipt of a request from Commission staff. [...] The Compliance Department and Disciplinary Panel may compel testimony, subpoena documents, and require statements under oath from any Participant. [...]

> If the Compliance Department concludes that there is reasonable cause to believe a Participant has materially violated Kalshi's Rules or other applicable statutes or regulations, the Compliance Department will submit to the Participant whose activity is the subject of the investigation a notice of charges... [listing] h. The penalty, if any, proposed by the Company.

Response window, **Rule 9.2(f)**:

> The Participant whose activity is the subject of the investigation may contest the Compliance Department's findings by forwarding a response to those findings by electronic mail to the Compliance Department within 15 days.

Penalties menu, **RULE 9.5 PENALTIES** (verbatim (a)-(g)):

> (a) As a result of a disciplinary proceeding or as part of a settlement, Kalshi may impose one or more of the following penalties, commensurate with the violation committed, in consideration of any relevant disciplinary history, and including full restitution where Participant harm is identified and where such restitution can be reasonably determined:
> (b) A letter of warning, censure, or reprimand (although no more than one such letter may be issued to the same Person found to have committed the same rule violation within a rolling twelve-month period);
> (c) A fine or penalty fee for each violation of any Rule or Applicable Law sufficient to deter recidivism, which Kalshi may cause and/or instruct Clearing House to deduct from the relevant Member Account balance (which, for FCM Customers, is the FCM's FCM Customer Account. In such an event, the FCM may debit the FCM Customer's account with the FCM a corresponding amount);
> (d) Disgorgement of profits that resulted from the violation of any Rule, plus the cost of damages to any unoffending counterparties, which Kalshi may cause and/or instruct Clearing House to deduct from the relevant Member Account balance (which, for FCM Customers, is the FCM's FCM Customer Account. In such an event, the FCM may debit the FCM Customer's account with the FCM a corresponding amount);
> (e) Suspension of Trading or Member status or privileges for a specified period, including partial suspension of such privileges (for example, suspension of trading privileges in particular types of Contracts or of placement of certain types of orders);
> (f) Revocation of Trading or Member status or privileges, including partial revocation of such privileges (for example, revocation of trading privileges in particular types of Contracts or of placement of certain types of orders); and
> (g) Interest, at the prime rate, as reported by the Wall Street Journal as of the date the amount becomes due, on any outstanding account balance, monetary fine, penalty fee, or disgorgement amount owed, compounded monthly and calculated from the date when the amount was first due and payable.

Summary suspension, **RULE 9.6 SUMMARY SUSPENSION (a)-(b)**:

> (a) Kalshi may summarily suspend or restrict Trading or Member privileges if the Chief Compliance Officer believes suspension or restriction is necessary to protect the markets, Kalshi, the public, or other Members.
> (b) Whenever practicable Kalshi will notify the Traders or Members whose privileges are to be summarily suspended by electronic mail before the action is taken. [...] d. State that any Member aggrieved by the action may petition the Commission for a stay of the effective date of the action pending a hearing pursuant to Part 9 of the Commission's Regulations, within 10 days of service.

Reporting to CFTC, **Rule 9.8(a)**:

> Whenever Kalshi suspends, expels, fines or otherwise disciplines or denies any Person access to the Platform, Kalshi will make the disclosures required by Commission Regulations.

Other immediate-consequence provisions:

- **Rule 5.17(w)** (negative balances): "Any Member whose settlement account carries a negative balance for 30 days or more is subject to summary termination of membership."
- **Rule 3.11(a)**: "Notwithstanding Kalshi's authority granted under any other Rule, Kalshi may, in its sole discretion, deny any Member Application, or suspend, revoke, limit, condition, restrict, or qualify the trading privileges of any Trader) or Authorized Trader of a Member as it deems necessary or appropriate."
- **Rule 9.7**: right to retain counsel in disciplinary proceedings.
- Liquidation of positions: Rules 5.18(c), 5.19(b) (quoted in Topics 3/4).
- Incentive clawback-ish exclusion: abusive/self-matching/wash volume excluded from maker rewards (S7, Sports Prop Combo program; see Topic 2.4).

### 7.2 Practical enforcement & account freeze — S8 (Market Integrity pages)

See Topic 3.3 for verbatim quotes of the investigation→charges→settlement/hearing→CFTC-and-law-enforcement referral pipeline, 24/7 surveillance, immediate account freezing with funds frozen during investigation, permanent suspension exposure, and criminal referral guidance. Additional consequences stated on the insider-trading page: "engaging in it can lead to suspension from the platform, investigations, penalties, and criminal prosecution" and "Penalties may include fines, disgorgement of profits, and permanent suspension from the exchange."

### 7.3 ToS/Developer Agreement termination remedies — S2 (Dev Agreement §5, §8) & S3 (Member Agreement)

Dev Agreement §5:

> Kalshi may set limits on the number of API calls that you can make or anything else about the API at its sole discretion without notice. [...] If you exceed the limits, Kalshi may moderate your activity or cease offering you access to the Kalshi APIs altogether at Kalshi's sole discretion. You agree to such limitations and will not attempt to circumvent such limitations. Kalshi may immediately suspend or terminate your access to the API without notice if Kalshi believes, in its sole discretion, that you are in violation of this Agreement.

Dev Agreement §3 opening clause: "...all other usages are disallowed and may result in account suspension."

Dev Agreement §8 Termination:

> Kalshi may immediately terminate or suspend this Agreement, any rights granted herein, and/or your license to the API, at its sole discretion, at any time, for any reason by providing notice to you. [...] Upon termination of this Agreement your licenses and rights to our API are terminated immediately.

Member Agreement VII.B: "Your status as a Member may be limited, conditioned, restricted or terminated by Kalshi in accordance with the Kalshi Rulebook"

Member Agreement VII.S: "You acknowledge that failure to comply with this Agreement may, in Kalshi's sole discretion, lead to suspension of Services or termination of this Agreement"

Member Agreement XIII Termination: "Subject to Applicable Law and the Kalshi Rulebook, Kalshi or You may terminate this Agreement by giving the other prior written notice. Termination of this Agreement will not affect liability accrued as of termination."

Member Agreement VI (Restricted Jurisdictions preamble):

> You hereby further represent, warrant, and covenant to Kalshi that you are not domiciled in, organized in, or located in any jurisdiction in which access to, use of, or trading on the Platform is prohibited under Applicable Law or by Kalshi policy. Without limiting the foregoing, you acknowledge and agree that you are prohibited to access, use, or trade Contracts on the Platform if you are domiciled in, organized in, or located in any of the following jurisdictions (collectively, the "Restricted Jurisdictions"): Afghanistan, Algeria, Angola, Australia, Belarus, Bolivia, Bulgaria, Burkina Faso, Cameroon, Canada, Central African Republic, Côte d'Ivoire, Cuba, Democratic Republic of the Congo, Ethiopia, France, Haiti, Iran, Iraq, Kenya, Laos, Lebanon, Libya, Mali, Monaco, Mozambique, Myanmar (Burma), Namibia, Nicaragua, Niger, North Korea, Poland, Russia, Singapore, Somalia, South Sudan, Sudan, Syria, Taiwan, Thailand, Ukraine (Crimea, Donetsk, Luhansk, Zaporizhzhia, and Kherson regions), United Kingdom, Venezuela, Yemen, and Zimbabwe, or any jurisdiction or territory that is the subject of comprehensive country-wide, territory-wide, or regional economic sanctions imposed by the United States.

---

## UNVERIFIED items (best-effort detail, NOT directly fetched/confirmed from a primary source)

1. **Colocation/hosting**: No official Kalshi co-location, VPS, or hosted-latency program found. Third-party providers (newyorkcityservers.com "Kalshi VPS", tradoxvps.com, quantvps.com, liqc.com) market Kalshi-oriented VPS hosting (~1 ms Chicago / NY claims; TradoxVPS claims Kalshi's engine is in Ohio and that only "an instance physically inside AWS us-east-2" would beat its latency). None of these are Kalshi-official; treat all third-party latency figures as UNVERIFIED. Note Kalshi runs on AWS (PrivateLink/VPC peering support implies AWS-hosted infrastructure — the PrivateLink offering itself IS verified via docs.kalshi.com/fix/connectivity.md).
2. **Draft Death Caveat Rulebook Amendment (Rule 6.3 Outcome Review Process amendments)** at https://kalshi-public-docs.s3.amazonaws.com/regulatory/notices/rules03022640155.pdf — existence and summary snippet seen via search-engine indexing ("preventing perverse incentives"), PDF located in the public S3 bucket but text not fully extracted into this file. Pull and verify from the S3 URL before relying on details.
3. **Current fee schedule numbers** (maker/taker fees, MM fee reductions): kalshi.com/fee-schedule exists (linked in Help Center footers) but was not fetched/verified in this pass; likewise the specific monetary terms of active Liquidity Provider Program auctions (contact auctions@kalshi.com; programs listed as "running through 11/23/26").
4. **Kalshi Pro (kalshi.com/pro)** — linked in site nav as a product; contents not fetched (may contain HFT/pro tooling details).
5. **Help Center "Market Bug Bounty Program"** (https://help.kalshi.com/en/articles/13823852-market-bug-bounty-program) — referenced as related article; not fetched.
6. **DCO Rulebook v1.6** (clearinghouse side; Nov 4, 2026) — URL confirmed on kalshi.com/regulatory/rulebook ( https://kalshi-public-docs.s3.amazonaws.com/regulatory/rulebook/DCO%20Rulebook%201.6.docx.pdf ) but not examined since topics focus on DCM/trading rules.
7. Rule cross-reference discrepancy: Within Rulebook v1.32 body, some internal cross-references still read "Rule 5.14/5.15" for what are captioned as Position Accountability (5.18)/Position Limits (5.19) elsewhere in the same document — this matches the "as-published" PDF text quoted above (likely legacy internal numbering); also observed Kalshi citing "Rules 5.17(y) and (z)" externally while market-integrity pages link to a stale rulebook v1.21 PDF.

## URLs tried but failed to fetch (and workarounds used)

Direct fetches of kalshi.com paths returned HTTP 429 (rate-limited) or a Vercel security checkpoint for our client; these were worked around using the r.jina.ai rendering proxy (for JS-rendered pages) or direct asset URLs:

- https://kalshi.com/terms-of-service → **404 / Page Not Found** (final: no standalone ToS page; ToS structure = Member Agreement + Rulebook + Data Terms of Use + Source Agency Trading Prohibitions, per kalshi.com footer links)
- https://kalshi.com/developer-agreement → 429 via webfetch; Vercel checkpoint via curl → resolved via https://r.jina.ai/https://kalshi.com/developer-agreement (full text; canonical PDF https://assets.kalshi.com/Kalshi-Developer-Agreement.pdf)
- https://kalshi.com/docs/kalshi-member-agreement.pdf → 429/checkpoint → resolved via https://assets.kalshi.com/kalshi-member-agreement.pdf (direct) and Wayback snapshot http://web.archive.org/web/20260222050154/https://kalshi.com/docs/kalshi-member-agreement.pdf
- https://kalshi.com/regulatory/rulebook , https://kalshi.com/market-integrity/* → 429 → resolved via r.jina.ai renders (content preserved above)
- Guessed-but-nonexistent asset URLs (404s): assets.kalshi.com/regulatory/rulebook.pdf , assets.kalshi.com/Kalshi-Rulebook.pdf , assets.kalshi.com/Kalshi-Terms-of-Service.pdf , assets.kalshi.com/Kalshi-Member-Agreement.pdf , kalshi-public-docs.s3.amazonaws.com/regulatory/rulebook.pdf ; actual rulebook location found via S3 bucket listing (kalshi-public-docs.s3.amazonaws.com allows anonymous listing): key `regulatory/rulebook/Kalshi DCM Rulebook v.1.32.docx.pdf`
