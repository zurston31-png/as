# Historical listing sources: comparison and recommendation (Phase 1m, research only)

Status: **for your decision. Nothing purchased, no account created, no data requested, no dataset
changed.**

**Evidence limits.** I could not open any vendor's own pages: this session's network allowlist
blocks those domains, and I did not change it. Every fact below comes from web search results.
Some quote the vendor's pages; others are third-party comparison sites, marked as such.
**Prices conflict across sources and must be confirmed in writing with each vendor before any
purchase.**

## Corrections after your documentation check (Phase 1m review)

You checked the vendors' own documentation, which this session could not open. Where it differs
from the table below, **your check prevails**:

1. **Massive: identifiers were overstated.**
   - Its documentation warns that **no permanent identifier survives every change**. FIGIs and CIK
     help, but are not a permanent security id.
   - Its **ticker-events endpoint is experimental**.
   - **Older records can lack a security type.**
   - Its documentation does explain how to rebuild historical ticker lists with dated reference
     queries.
2. **Massive Business is listed at $2,499/month** (Stocks Business). That replaces the
   $1,600-2,500 range, subject to confirming the right licence. Individual plans are not a
   commercial licence.
3. **Sharadar's published coverage is closer to our requirements than the table credited.**
   - Active and delisted securities.
   - **Secondary common-stock classes** and preferred securities.
   - Corporate actions and **ticker changes**.
   - Daily prices **since 1997**.
   - A permanent ticker id (`permaticker`).
   - Its commercial licence and exact historical coverage still need written confirmation.
4. **CRSP** advertises more than 32,000 active and inactive US securities, permanent ids,
   corporate actions and delisting information. Its commercial price and licence need a direct
   quote.
5. **EODHD's** own documentation says delisted data availability **depends on the delisting
   date**, so its coverage would have to be tested carefully.

**Revised order:**
1. **Evaluate Sharadar first.**
2. **Get a CRSP quote second.**
3. **Keep Massive as the fallback.**
4. EODHD only as a low-cost candidate to test.

**No purchase yet.** The evaluation plan is `provider_evaluation_plan.md`.

## What the source must do

A survivorship-aware historical top-100 needs, for every decision date from 2019-10 to 2024-11:

1. **Every security listed on a US exchange that day**, including companies that later
   delisted, went bankrupt, were acquired or failed.
2. **A permanent identifier** that survives ticker changes, with dated ticker history.
3. **Each share class separately**, whatever its symbol format (BRK.B, BRK-B, BRKB).
4. **The security type**: common stock vs ADR, preferred, ETF, warrant, unit, right, fund.
5. **Listing and delisting dates.**
6. **Daily price and volume** for the ranking. The listing master can come from one source and
   prices from another, but they must join on a reliable identifier.
7. **A licence that allows commercial use**: SignalIQ is intended to become a paid product.
   Building it on personal-use data would breach those licences.

## Comparison

| | **CRSP US Stock Database** | **Sharadar** (Nasdaq Data Link) | **Massive** (formerly Polygon.io) | **EODHD** | **Norgate Data** | **SEC EDGAR** (filings) | **Exchange records** (Nasdaq Daily List) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1. Historical US listings 2016-2024 | yes; NYSE/AMEX since 1925, Nasdaq since 1972; the academic standard | yes; equity prices since about 1998, about 21,000 tickers | yes; a `date` parameter lists the tickers available on a given day | yes (exchange symbol lists) | yes, since 1990 (Platinum) | registrants only: not ETFs or non-filers. Covers 10-K / 10-Q / 20-F / 40-F / 8-K filers | Nasdaq-listed only; history since 1998/1999 (sources differ). NYSE and Cboe are separate products |
| 2. Delisted, bankrupt, acquired, failed | yes, with delisting codes and delisting returns | yes; delisted names stay in the same tables (`isdelisted`) | yes (`active=false`, `delisted_utc`) | yes (`delisted=1` symbol list); coverage quality unverified | yes | filings stay on EDGAR after delisting; Form 25 records delistings | yes (delisting events) |
| 3. Permanent ids, dated ticker changes | PERMNO (permanent), dated name and ticker history | `permaticker` (permanent per share class); `relatedtickers` holds prior tickers | composite and share-class FIGI, CIK; ticker-events endpoint (depth unverified) | US symbol-change history endpoint | own symbols (delisted suffixed); detail unverified | CIK per issuer, not per class; ticker per filing (2019+) | symbol and name changes, dated |
| 4. Share classes, any symbol format | yes (separate PERMNOs) | yes ("Domestic Common Stock" vs "... Primary Class"; `relatedtickers` lists other classes) | yes (share-class FIGI) | unverified | unverified | yes since 2019: the cover-page table lists each registered class with its title, ticker and exchange (`dei:Security12bTitle`, `dei:TradingSymbol`, `dei:SecurityExchangeName`) | yes |
| 5. Security type | share code (SHRCD: 10/11 = ordinary common; ADRs, units, REITs and others coded separately) | `category` (domestic common, ADR, ETF, ...) | type codes CS, ADRC, ADRP, PFD, ETF, ETN, WARRANT, UNIT, RIGHT, FUND, ... (list from a third-party course; confirm on the live endpoint) | Common Stock, Preferred, ETF, Fund, Warrant, Unit, Notes | unverified | class title as filed ("Class B Common Stock"), not a coded type | issue type in the record |
| 6. Listing / delisting dates | yes (name-history start and end dates, delisting date) | `firstpricedate` / `lastpricedate` (price dates, a proxy for listing) | list date and delisting time (`delisted_utc`) | not confirmed | not confirmed | Form 25 delisting dates. Listing date only indirectly (Form 8-A / first filing) | yes |
| 7. Daily price and volume | yes (daily stock file) | yes (end-of-day prices) | yes (consolidated SIP data) | yes (end-of-day) | yes (end-of-day) | **no** | **no** |
| 8. Price (to confirm) | quote-based; third-party estimate **$5,000-10,000/year** commercial. Academic access (WRDS) is non-commercial only | personal **$29-69/month** by history length (personal use by individuals only); **commercial: quote from Nasdaq, not published** | Individual **$29-199/month** (non-professional only); **Business about $1,600-2,500/month** (sources conflict) | personal All-In-One **€99.99/month**; commercial internal-use **$399/month**; Enterprise **$2,499/month** (third-party figures) | **$630/year** (Platinum, includes delisted) | **free**, public domain; engineering effort only | **$1,750/month**, proposed in 2024 to rise to **$3,500/month**; Nasdaq only |
| 9. Commercial licence, redistribution | commercial licence by contract; redistribution restricted | commercial via Nasdaq Data Link; the personal licence excludes business use | Business plan needed for professional use, display or redistribution | commercial plans exist; internal use only below Enterprise | **personal use only**; no commercial use, no redistribution (EULA) | free to use | licensed product |
| 10. Can it support a survivorship-aware top-100 by itself? | **yes**: listings, types, ids, delistings, price and volume in one dataset | **yes, if the commercial licence is affordable**, and if its category field separates common share classes reliably (to test) | **probably**: point-in-time ticker lists, types, FIGIs and prices. Delisted depth and ticker events need testing | **uncertain**: coverage quality and point-in-time listing dates unverified | **no** for SignalIQ: the licence forbids commercial use | **no**: no prices; structured class data only from mid-2019 (phase-in by filer size), and not ETFs | **no**: one exchange only, no prices, costly |

**Excluded:**
- **Norgate:** its licence is personal use only, so it is unusable for a commercial product.
- **Exchange records alone:** fragmented across exchanges, no prices, and the Nasdaq product alone
  costs about $21,000-42,000 a year.

## Which foundation

| Foundation | Strength | Weakness | Role |
| --- | --- | --- | --- |
| **Commercial security master** (CRSP, Sharadar, Massive) | one consistent, dated universe with ids, types, delistings and prices | cost; licence terms; it is still a vendor's view | **primary** |
| **SEC filings** | free, legally authoritative and independent of any vendor. Since 2019 each registrant's cover page lists every registered class with ticker and exchange; Form 25 records delistings | no prices, no ETFs; structured class data starts mid-2019 (large filers first, all filers by about 2021); before that only HTML cover text | **independent verification layer** |
| **Exchange records** | authoritative listing events | per exchange, licensed, no prices | not needed if the master passes the SEC check |

The vendor master defines the universe. SEC filings check it independently: every common share
class that a registrant's 2019-2024 cover pages list, and every security a Form 25 delists, must
be present in the master. Each discrepancy is listed and explained. This also catches omissions
we have **not** identified, which the 37 known share classes cannot do.

## Recommendation

1. **Primary: CRSP**, if a commercial quote is affordable. It is the most defensible choice: the
   academic standard, with permanent ids, share codes, delisting codes, price and volume in one
   dataset. A paying customer or reviewer will recognise it.
2. **Alternatives: Sharadar commercial** (permaticker, delisted names, category, related tickers)
   or **Massive Business** (point-in-time ticker lists by date, type codes, FIGIs, SIP prices),
   whichever quote and evaluation comes out better.
3. **Always: the SEC layer as an independent check**, built from free EDGAR data. It needs your
   approval for SEC requests, within SEC's fair-access limits.
4. **Do not buy personal-use licences** (Norgate, Sharadar personal, Massive Individual, EODHD
   personal) for this. Using them to build SignalIQ would breach their terms.

**Estimated cost** (to confirm):
- CRSP: about $5,000-10,000+ a year;
- Sharadar commercial: quote;
- Massive Business: about $19,000-30,000 a year at the quoted monthly range;
- SEC layer: free.

A one-off historical purchase may be possible from some vendors; ask in the quotes.

## Proposed acquisition plan (each step needs your approval)

| Step | What | Cost | Output |
| --- | --- | --- | --- |
| 0 | **Written quotes and licence terms** from CRSP, Nasdaq (Sharadar) and Massive, for internal research now and a commercial product later, including one-off historical purchase terms and redistribution / derived-data rights. You contact them; no credentials are involved here | none | a priced, licence-checked shortlist |
| 1 | **The SEC verification list** (free): EDGAR cover-page data (10-K / 10-Q / 20-F / 40-F / 8-K, 2019-2024) for every registered class with ticker, exchange and title; Form 25 delistings 2016-2024 | none (SEC requests at fair-access rates) | an independent list of US-listed share classes and delistings |
| 2 | **An evaluation sample** from the shortlisted vendor, if its licence allows evaluation: the listing master for 2019-10 to 2024-11 | trial or first month | coverage tests (below) |
| 3 | **The acquisition:** listing master plus daily price and volume, 2019-07 to 2024-12, for every security the master lists. Nothing else | per quote | a new, separately versioned dataset; Stage 1.1, the hybrid and every archive unchanged |
| 4 | **The rebuild and full audit:** universe from the master, membership, completeness, G1/G3, uncertainty labels, look-ahead B2/B3, and a comparison with Stage 1.1 decision by decision | none | a defensible universe, or a list of what still fails |

**Acceptance tests for step 2** (the master is accepted only if each is met, or every miss is
explained):
- every one of our 1,036 batch securities is matched, with its dated ticker history;
- every common share class on 2019-2024 SEC cover pages is present, including the 6
  SEC-confirmed classes (AGM.A, GTN.A, JW.A, JW.B, LEN.B, TAP.A);
- every 2016-2024 Form 25 delisting is present;
- every ticker in Alpaca's stored corporate actions is matched or explained;
- the known hard cases are present and typed correctly: BRK.A / BRK.B, RDS.A / RDS.B (ADR,
  unified 2022), UHALB to UHAL.B, FB to META (and the earlier META fund), LB to BBWI, YNDX to
  NBIS, GSX to GOTU, SHLL to HYLN, and acquired or bankrupt names.

**What this cannot fix:**
- Every vendor master is still one vendor's view; the SEC layer covers registrants only, and
  structured class data only from 2019.
- Securities that never filed with the SEC (most ETFs, some foreign listings) rest on the
  vendor alone. ETFs are not eligible anyway, but their absence must be checked, not assumed.
