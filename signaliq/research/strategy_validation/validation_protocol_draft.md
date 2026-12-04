# Strategy A validation protocol (DRAFT, not registered)

Status: **draft for the owner's review.** Nothing here is registered until the owner approves it,
and no backtest runs before then. Revision 4.7, package v8 and every protected database stay
unchanged. Research use only; no customer-facing use.

## 1. What is tested

Strategy A exactly as frozen in `strategy_a_freeze.json`: rules version 1.0, parameters hash
`4860ad7f29baad04…`, code at commit `5465885`. Before each run,
`scripts/verify_strategy_a_freeze.py --self-test` must pass. No change to the logic or
parameters after freezing, whatever the results.

## 2. Tests, reported separately

| Test | Kind | Universe (fixed, point-in-time) | Trading dates | Warm-up from |
| --- | --- | --- | --- | --- |
| **T1** | time out-of-sample (earlier dates) | the 100 members at the 2020-01-31 decision | 2020-02-03 to 2021-05-28 | 2019 |
| **T2** | universe generalisation (original dates) | the 100 members at the 2021-05-28 decision | 2021-06-01 to 2024-12-31 | 2020-07-27 |

- T2 is **not** a time out-of-sample test and is never reported as one.
- T1 caveat: its dates from 2020-07-27 were read as warm-up by the original run (no trades). Its
  sub-window 2020-02-03 to 2020-07-24 is also reported on its own.
- Each test is also reported **without the 8 original hand-picked symbols** (AAPL, MSFT, NVDA,
  AMD, AMZN, META, TSLA, GOOGL), to answer whether the result depends on them.
- Not run: 2016-2019 (no point-in-time universe; see `data_coverage_2026-12-04.md`) and 2025
  onwards (not authorised).

## 3. Fixed settings (proposed)

- Data: hybrid dataset version 3, read-only; split-adjusted from the raw SIP bars by a new
  read-only adapter outside `app/strategies/`.
- Costs: baseline 5 bp slippage per side (`base`), and 10 bp (`worse`, 2× baseline). 20 bp
  (`severe`) reported for information.
- Starting equity 100,000 USD of virtual money, as in the original.
- Delisting: frozen simulator behaviour (position held at its last close until the period ends).
  Every trade affected is listed.
- Results go to a new database and new files, never to a protected one.

## 4. Gates (proposed by the owner, 2026-12-04)

| Gate | Requirement |
| --- | --- |
| Closed trades | at least 100 |
| Maximum drawdown | at most 20 % |
| Profit from one stock | at most 25 % of net profit |
| Costs | net profit positive at 2× baseline (10 bp) |
| Net performance | positive after costs at baseline |
| Benchmark | beats the relevant buy-and-hold benchmark (to define: see section 6) |

Outcome per test: **PASS** (all gates met), **FAIL** (100 or more trades and any gate missed), or
**INSUFFICIENT EVIDENCE** (fewer than 100 trades, whatever else happens). A pass is not proof of
profitability: market regimes, trade distribution, execution assumptions and point-in-time data
are reviewed as well. On a fail, stop and investigate; parameters are not changed.

## 5. Expected limits, stated before running

- T1 has 334 sessions and at most 5 positions. The original run made 62 trades in 903 sessions,
  so T1 is likely to end as INSUFFICIENT EVIDENCE.
- The universes are large US companies; delisted members are mergers, not failures.

## 6. Decisions needed before registering

1. **Benchmark.** Which buy-and-hold: the equal-weight same 100 stocks, SPY, or both? Note the
   original in-sample run would already fail this gate against either (+38.0 % against SPY at
   +38.7 % and the equal-weight original 10 at +129.9 %), as well as the trade-count gate (62)
   and the one-stock gate (NVDA about 41 %). Strategy A is mostly in cash, so raw return against buy-and-hold is a hard
   test for it; a risk-adjusted comparison would be a different gate.
2. **Data version.** Hybrid (version 3, recommended: repairs the 2021-04-19 bars inside T1) or
   Stage 1.1 (version 1, the documented reference).
3. **Delisting.** Keep the frozen simulator behaviour (recommended: no code change; at most 3
   stocks can be affected) or define a separate exit convention.
4. **Approval** of this protocol and of building the read-only data adapter and run harness.
