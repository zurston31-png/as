# Ticker-change findings reconciled across Phase 1k and Phase 1l

Phase 1k used the word "gap" for two different findings. They are separate items, both open, and
neither replaced the other:

| Item | What kind of gap | Where it was reported | Can it change membership? |
| --- | --- | --- | --- |
| **LB -> BBWI** (security 316, 2021-08-03) | a **rename record missing** from Alpaca's stored corporate-action pool. Alpaca records only BBWI.WI -> BBWI | Phase 1k, section 2 (check D: 1 violation) and section 6 ("101 of 102 recorded") | **No** for this security: it has daily data under both tickers, so its membership is computed exactly. It matters for the **method**: for the 17,405 tickers without daily data, the bound depends on Alpaca's rename records, and at least 1 in 102 is missing |
| **YNDX -> NBIS** (security 616) | a **trading-history gap**: 665 sessions without any bar (2022-02-28 to 2024-10-21; the trading suspension, a documented exception since Phase 1) | Phase 1k, section 6 ("Gaps: 1") | **No**: it lies in no member's window. The rename itself is recorded by Alpaca |

Why the Phase 1k summary read differently: section 6 counted only sessions-without-bars as
"gaps" (YNDX -> NBIS), while the summary listed "rename records incomplete (LB -> BBWI)"
separately. Both remain in force.

## Other rename-related items

| Item | Status |
| --- | --- |
| Rename targets outside the candidate pool | **316 distinct renames**. Phase 1k's "337" counted records: 21 renames are recorded twice, on consecutive days. Phase 1k's split "314 by symbol convention + 18 CUSIP-style + 3 others + UHAL.B" was **wrong**: its warrant pattern also matched five when-issued (.WI) tickers, and its categories did not add up. Correct split: **289** by symbol form only (83 preferred, 10 called, 155 warrant, 33 right, 8 unit), **18** CUSIP-style identifiers, **9** plain-form (5 when-issued .WI, UHAL.B, HCDIPQ, CORRLQ, AT1P) |
| Why they are outside the pool | the pool's PLAIN_TICKER rule `^[A-Z]{1,5}$` rejects every dotted ticker. The rename targets are a subset of the 1,391 tickers this rule rejects (`excluded_tickers.txt`) |
| Missing rename records for tickers without daily data | not measurable directly. Rate on securities with daily data: 1 in 102 |
