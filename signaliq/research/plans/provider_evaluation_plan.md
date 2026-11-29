# Provider evaluation plan: Sharadar first, CRSP quote second, Massive as fallback

Status: **for your approval. Nothing purchased, no account, no data requested.** Each step below
that touches a vendor needs your approval, and any account or contact is made by you.

The acceptance tests decide, not the brand. A vendor is chosen only after its **actual records**
pass our difficult cases, not because it says it is survivorship-bias-free.

## The six questions, as measurable tests

The test set has **630 cases**, built from our stored data (`research/results/phase1m/difficult_cases.tsv`,
generator `research/results/phase1m/scripts/difficult_cases.py`). Each row gives the symbols,
dates, what to verify, what our data says, and what counts as a pass.

| # | Question | Test cases | Pass criterion |
| --- | --- | --- | --- |
| 1 | **Can we reconstruct the universe at each historical month-end?** | H (3 decisions: 2020-01-31, 2022-06-30, 2024-11-29). Also: the vendor's list of US-listed common stocks at those dates against our pool, and against the SEC verification list | our rule, run on the vendor's listings and raw bars, gives the same 100 members, or every difference is explained by data the vendor has and we lack (e.g. a dotted share class). Every common stock in our pool at that date is in the vendor's list |
| 2 | **Can we identify delisted securities?** | D (all 153 securities in our data that ended: 83 mergers, 6 bankruptcies, 64 unexplained) | each present after its delisting, with a delisting date within 3 sessions of our last trade and a consistent reason. **Unexplained exits in our data that the vendor explains are a gain**, recorded as new evidence |
| 3 | **Can we tell two share classes of one company apart?** | A (7 pairs: GOOG/GOOGL, FOX/FOXA, NWS/NWSA, LEN/LEN.B, UHAL/UHAL.B, BRK.A/BRK.B, BF.A/BF.B; and the 37 classes our pool rejected) | separate permanent ids, each with its own type and dated listing. For the 37: present with type and dates, or a documented reason it is absent |
| 4 | **Can we track ticker reuse and historical renames?** | B (102 ticker changes in our daily data), C (36: 31 reuse overlaps plus CTRA, FI, META, DOC, COHR), E (YNDX to NBIS, 665 sessions suspended) | same permanent id across each rename, dated within the sessions shown; each reused ticker-date attributed to the right security; the suspension shown as one security with no trading |
| 5 | **Can we get unadjusted OHLCV and volume?** | G (100 fixed random bars from 2019-10 to 2024-11; the values are kept out of git in `data/phase1m/sample_bar_values.tsv`. Plus 7 defect-day bars: AFL, SPGI, AJG, AME, K, A, AA). I (4: DASH, SPGI, PANW, AMC on the unrepaired days) | raw close within 0.5% and volume within 2% of our Alpaca SIP raw bars, or explained. **On the defect days, a full day's volume from a record independent of Alpaca's defect would be the first independent evidence for those days, and could settle the three uncertain decisions.** A vendor showing the same defect is recorded as such |
| 6 | **Can we legally use the data in a paid SignalIQ product?** | the licence questions below | written terms that allow (a) internal research and backtesting, (b) customer-facing products built on derived data (rankings, signals, universe membership) without redistributing raw data, (c) keeping historical data after the subscription ends, or a clear statement that we cannot |

Also checked, as F (180): every ETF, ADR, partnership, preferred and unknown-type security in our
data must get the same type from the vendor. Any type the vendor gives for our 21 unknown-type
securities is recorded as new evidence.

**A vendor is accepted** when tests 1-6 pass, or each failure is listed with a cause we can live
with and a documented treatment. Then the SEC verification layer must also pass: every common
share class on 2019-2024 SEC cover pages, and every 2016-2024 Form 25 delisting, present in the
vendor's master.

## The order of work

| Step | Vendor | What | Needs from you | Cost |
| --- | --- | --- | --- | --- |
| 1 | **Sharadar** | written answers to the licence questions (below), and to what history the tickers table and price table cover (start dates, delisted coverage, secondary classes, ticker changes, raw vs adjusted prices) | contact Sharadar / Nasdaq Data Link | none |
| 2 | **Sharadar** | **an evaluation sample**, only if its terms allow evaluation before a commercial licence: the full tickers table plus raw prices for the 630 cases. Run the six tests; report pass, fail or explained per case | approval; an account in your name; any key added as a credential by you (never in chat or git) | sample / trial terms |
| 3 | **CRSP** | **a written quote and licence terms** for the same use: internal research now, a paid product later, derived data only. Ask whether a one-off historical purchase exists | contact CRSP | none |
| 4 | **Massive** (fallback) | only if Sharadar fails a test that cannot be lived with, or its commercial terms do not fit. Its own caveats go into the test: no permanent id survives every change, the ticker-events endpoint is experimental, older records can lack a type | approval | trial / plan terms ($2,499/month listed for Stocks Business) |
| 5 | **Decision** | compare test results, licence terms and cost; recommend one source with its documented exceptions | your decision | n/a |
| 6 | **Acquisition** (after your approval only) | the listing master plus raw daily OHLCV, 2019-07 to 2024-12, for every security it lists. Nothing else | approval | per quote |
| 7 | **Rebuild** | a new dataset version (Stage 1.1, the hybrid and every archive unchanged): the universe from the master, membership, then every audit rerun (completeness, G1/G3, uncertainty, look-ahead B2/B3) and a decision-by-decision comparison with Stage 1.1 | approval | none |

The **SEC verification list** (free EDGAR cover-page data and Form 25 notices) can be built in
parallel with steps 1-3, once you approve the SEC requests. It is what catches securities neither
we nor the vendor flagged.

## Licence questions (in writing, for each vendor)

1. Is the data licensed for a **business** (not a natural person) doing internal research and
   backtesting?
2. May we build a **paid product** whose outputs derive from the data (rankings, signals, universe
   membership, performance statistics) without redistributing the raw data? What attribution is
   required?
3. Is any raw data display allowed (e.g. a price on a chart)? Under what tier?
4. After cancellation, may we **keep and use** data already delivered (for reproducing past
   results)?
5. Is a **one-off historical purchase** possible (2019-2024) instead of a running subscription?
6. Is there an **evaluation licence or sample** for testing before purchase, and what may we do
   with results obtained under it?
7. What is the exact coverage: start dates of the listing master and the raw prices, delisted
   securities included since when, secondary share classes, ticker-change history, and whether
   prices are unadjusted or adjusted (and both available)?
8. Price for: (a) internal research only; (b) research plus a paid product with derived data.

## What this plan does not do

- **It does not prove completeness by itself.** A vendor master plus the SEC check is the
  strongest evidence available here. Securities that never filed with the SEC rest on the vendor
  alone.
- **It does not change any dataset** until step 7, which needs your approval.
- **It does not assume** the 37 known share classes are the full set of omissions. Test 1
  compares whole lists at month-ends, and the SEC layer checks every registered class.
