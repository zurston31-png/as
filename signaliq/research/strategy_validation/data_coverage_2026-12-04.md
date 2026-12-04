# Existing data for Strategy A validation: coverage check (2026-12-04)

Read-only check of data already in this container. No backtest was run, no data was fetched and no
protected file was written. Source: the hybrid dataset (version 3,
`data/stage_1_1_hybrid/universe_stage.db`, opened `mode=ro`), unless stated. Counts only; no
market data is copied into this repository.

## 1. Dates before June 2021

| Item | Finding |
| --- | --- |
| Daily bars | 2016-01-04 to 2024-12-31, Alpaca **SIP** feed, raw prices with a per-bar `split_factor` |
| Securities with bars | 1,036 (757 already trading in 2016) |
| Point-in-time universe decisions | 59 monthly top-100 decisions, **2020-01-31 to 2024-11-29** only; 17 fall before June 2021 |
| Usable earlier window | trade 2020-02-03 to 2021-05-28 (334 sessions), universe fixed at the 2020-01-31 decision, warm-up from 2019 (98 of its 100 members have bars by 2019-04-01) |
| Already seen? | Strategy A's original run read IEX bars from 2020-07-27 as indicator warm-up but made no trades before 2021-06-01. Strictly untouched: 2020-02-03 to 2020-07-24 (121 sessions) |
| 2016-2019 | **not usable as point-in-time evidence.** The candidate pool was chosen from rankings in 2019-09 to 2024-11, so securities that died in 2016-2019 are mostly missing (only 24 securities in the pool ended before 2020). There are no membership decisions before 2020-01-31. Using it would need new data, which is not authorised |

## 2. Securities and history

- Membership rule: each month-end, the 100 most-traded common stocks by median dollar volume over
  the previous 63 sessions, with price, history and type filters. ETFs are excluded, so SPY and
  QQQ are never members (both have bars 2016-2024 for benchmarking).
- 208 different securities were members at some point. 8 of Strategy A's original 10 symbols
  (all except SPY and QQQ) are members in all 59 decisions.
- About 5 members enter and leave each month.

## 3. Delisted securities

- The pool holds 153 securities that stopped trading (53 cash mergers, 30 stock or stock-and-cash
  mergers, 6 bankruptcies to OTC, 64 exits with no recorded explanation).
- Among the 208 members, 7 stopped trading: RTN, AGN, WORK, DISCA, TWTR, ATVI, PXD. All 7 are
  mergers with recorded deal terms; RTN and DISCA are labelled `unexplained` / `single_source` in
  the exit field even though the deal value is recorded.
- Large-cap universes rarely go bankrupt, so delisted members are mergers, not failures. The test
  does not cover small or failing companies.

## 4. Can the test universe be built without hindsight?

Yes for 2020-2024, with these limits:

- Membership was computed month by month from data known at each decision. The Phase 1k audit
  rates the 2020-01-31 and 2021-05-28 decisions **CONDITIONAL** (correct unless an undetected lost
  trading day exceeds a stated size), not PASS. Three later decisions (2021-11-30, 2021-12-31,
  2022-04-29) are labelled uncertain; a universe fixed at one earlier decision does not use them.
- **A universe fixed at a single decision** (2020-01-31 for the earlier window, 2021-05-28 for the
  original dates) can be fed to the frozen code unchanged, because Strategy A takes a fixed symbol
  list. A monthly-changing universe would need new code around the strategy.
- 8 of the 100 members at either decision are the original hand-picked stocks, which carry the
  hindsight. Results should also be reported without them.

## 5. What the frozen code needs that this data does not give directly

- **Split adjustment.** Strategy A ran on split-adjusted IEX bars. The SIP bars are raw with a
  split factor, so a read-only adapter must build split-adjusted open, high, low, close and volume.
  The adapter is new code outside `app/strategies/`; the frozen files stay unchanged.
- **Feed.** SIP volume is the consolidated tape, larger than IEX. Strategy A's rules use prices
  and ATR, not volume, so the feed change alters prices only slightly.
- **Delisting.** When a held stock stops trading, the frozen simulator keeps the position at its
  last close until the period ends, occupying one of the 5 slots. In the windows above this can
  affect AGN (earlier window) and DISCA and TWTR (original dates), and only if they are held.
- **Data version.** Stage 1.1 (version 1) is the documented reference, but it contains broken
  2021-04-19 bars (1-3 trades for 504 tickers) inside the earlier window. The hybrid (version 3)
  repairs them. The choice must be stated before any run.
