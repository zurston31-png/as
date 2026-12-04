# Vendor public-terms desk review (2026-12-04)

Scope (authorised 2026-12-04): publicly accessible pages only. No vendor contact, account, sample,
purchase or data request. Everything below is a **vendor claim** read from public pages, not
evidence under acceptance rules 4.7 (ACTIVE). Only delivered data tested against the 686 cases, and
signed written terms for R14, count as evidence. Not a legal opinion.

## Summary

| | Sharadar | CRSP (Morningstar) | Massive | EODHD |
| --- | --- | --- | --- | --- |
| **R14 internal business use** | not on the personal licence ("not available to legal entities or institutions"); commercial: contact sales | claimed licensees include "investment practitioners"; terms not public | yes on Business plans ("internal business purposes") | not on personal plans; "Internal use" plan $499/mo is internal only |
| **R14 sell a product built on derived outputs** | personal licence forbids any derivation for commercial use; commercial terms not public | not stated publicly | Business ToS allows distributing derived outputs that "do not contain Information", **but** s.6.1(f) bars creating an "investment product ... or investment strategy" unless licensed in writing | needs a commercial agreement; Enterprise ($2,499/mo) external rights not stated |
| **R14 retention after the subscription ends** | delete data within 30 days; derived works may be kept | not stated | delete within 30 days (backups 90); own results that cannot recreate the data may be kept | downloads may be kept for private, non-commercial use only |
| **Published commercial price** | none (personal: $9-$69/mo) | none | Stocks Business $2,499/mo; Enterprise custom | Internal $499/mo; Enterprise $2,499/mo; Custom on request |
| **R12 unadjusted daily OHLCV** | only `closeunadj`; open/high/low/volume split-adjusted; raw OHLCV "requires full imputation" | not stated on readable pages | `adjusted=false` gives bars not adjusted for splits | open/high/low/close as traded; **volume split-adjusted** |
| **R1 delisted coverage** | active and delisted, prices from Dec 1997; `isdelisted` flag; ACTIONS has delisting dates and reasons | "36,000 active and inactive securities"; delisting fields not readable | delisted kept, `active=false`, `delisted_utc`; history from Sept 2003 | delisted kept (`delisted=1`); before 2018 EOD prices only; **no delisting-date field** |
| **R2-R4 identity** | `permaticker` per share class; ACTIONS has ticker changes and acquirer; ticker reuse not stated | PERMNO/PERMCO, "fixed for the life of a security"; share classes not stated | CIK, composite and share-class FIGI; point-in-time tickers (ticker reuse example L); ticker-change events | ISIN/CUSIP/FIGI/CIK mapping; rename history **only from 2022-07-22**; reuse and share classes not stated |
| **Worth a written quote?** | **yes, second**: commercial derived-product rights, raw OHLCV | **on hold, benchmark only**: expect high price and restrictive terms | **yes, first**: clarify s.6.1(f) for a paid signals product | **parked**: only if the others fail |

Order decided by the owner on 2026-12-04: Massive first, Sharadar second; CRSP on hold as a
benchmark; EODHD parked. Written, non-binding inquiries only (`quote_requests_2026-12-04.md`).

## Questions for a written quote (only after your approval to contact)

- **All:** written permission for (1) internal research, (2) a paid subscription product that shows
  derived outputs (signals, rankings, statistics) without raw data, (3) retention of delivered data
  after the term; price for one company, few users.
- **Sharadar:** commercial licence terms and price; unadjusted open/high/low/volume as delivered,
  not imputed; ticker reuse and share-class handling.
- **Massive:** does a paid signals or rankings product count as an "investment strategy" or
  "investment product" under Businesses ToS s.6.1(f); is `adjusted=false` volume as traded; any
  third-party (exchange) terms on end-of-day SIP data used for derived outputs.
- **CRSP:** commercial (non-academic) licence terms, derived-product rights, seat limits, price.
- **EODHD:** Enterprise external-use rights; unadjusted volume; delisting dates; renames before 2022.

## Sources (read 2026-12-04)

- Sharadar: https://sharadar.com/terms, https://sharadar.com/subscribe, https://sharadar.com/docs/stocks,
  https://sharadar.com/docs/tickers, https://sharadar.com/docs/actions,
  https://www.quantrocket.com/pricing/data/sharadar. Nasdaq Data Link product pages rendered no text;
  https://data.nasdaq.com/terms returned 404.
- CRSP: https://indexes.morningstar.com/research-data-products/crsp-us-stock-databases,
  https://indexes.morningstar.com/research-data-products/permno (crsp.org pages redirect to Morningstar;
  the governance page and the format guide were empty; an old university copy of the subscription
  agreement could not be read).
- Massive: https://massive.com/legal/individuals-terms-of-service,
  https://massive.com/legal/businesses-terms-of-service, https://massive.com/legal/market-data-terms-of-service,
  https://massive.com/pricing, https://massive.com/stocks-data,
  https://massive.com/knowledge-base/article/what-does-polygon-do-with-delisted-tickers,
  https://massive.com/docs/rest/stocks/aggregates/custom-bars.md,
  https://massive.com/docs/rest/stocks/corporate-actions/ticker-events.md,
  https://www.massive.com/blog/new-point-in-time-tickers-api (the later parts of the two longer terms pages were
  read only as summaries; s.2.2(c), 6.1(e), 6.1(f), 6.1(j) and Market Data s.8 were read verbatim).
- EODHD: https://eodhd.com/financial-apis/terms-conditions,
  https://eodhd.com/financial-apis/commercial-vs-personal-license-use, https://eodhd.com/help/commercial,
  https://eodhd.com/help/personal-use, https://eodhd.com/help/storage, https://eodhd.com/lp/b2b-solution,
  https://eodhd.com/pricing, https://eodhd.com/commercial-pricing,
  https://eodhd.com/financial-apis/api-for-historical-data-and-volumes,
  https://eodhd.com/financial-apis/delisted-stock-companies-data-2,
  https://eodhd.com/financial-apis/us-stock-symbol-rename-history-api,
  https://eodhd.com/financial-apis/id-mapping-api-cusip-isin-figi-lei-cik-%e2%86%94-symbol
