# Strategy A validation: results of run 20261204T122726Z

**Simulated results on historical data. No order was placed and no real money was involved.**
Run under the registered protocol (version 1, `../../validation_protocol.md`) at commit `0e27cac`,
with every pre-run check passed. The full numbers are in `run_log.json`; trades, signals and
equity curves are in the gitignored `data/strategy_validation/20261204T122726Z/`.

## Outcome

| Test | Outcome | Why |
| --- | --- | --- |
| **T1** (time out-of-sample, 2020-02-03 to 2021-05-28) | **INSUFFICIENT EVIDENCE** | 45 trades, fewer than the 100 required |
| **T2** (universe generalisation, original dates, not a time test) | **FAIL** | NVDA supplied 26.2 % of net profit; the limit is 25 %. All other gates passed |

Per the protocol: stop and investigate. No parameter is changed.

## Gates (primary runs)

| Gate | T1 | T2 |
| --- | --- | --- |
| Closed trades ≥ 100 (base) | 45 ✗ | 106 ✓ |
| Net profit > 0 (base, 5 bp) | +7,885 ✓ | +32,146 ✓ |
| Net profit > 0 (2× baseline, 10 bp) | +7,473 ✓ | +28,476 ✓ |
| Maximum drawdown ≤ 20 % | 8.4 % ✓ | 11.5 % ✓ |
| One stock ≤ 25 % of net profit | AMAT 53.6 % ✗ | NVDA 26.2 % ✗ |

Starting equity 100,000 USD of virtual money in every run.

## Strategy against the benchmarks (base costs)

| | Total | Annualised | Max drawdown | Sharpe | Sortino | Volatility | Time with a position | Average invested |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **T1 Strategy A** | +7.9 % | +5.9 % | 8.4 % | 0.57 | 0.78 | 11.2 % | 93 % | 37 % |
| T1 equal-weight, same 100 | +41.2 % | +29.9 % | 33.9 % | 0.99 | 1.36 | 31.2 % | 100 % | 99 % |
| T1 SPY | +29.9 % | +22.0 % | 34.2 % | 0.83 | 1.13 | 29.0 % | 100 % | 100 % |
| **T2 Strategy A** | +32.1 % | +8.1 % | 11.5 % | 0.89 | 1.32 | 9.2 % | 98 % | 47 % |
| T2 equal-weight, same 100 | +21.0 % | +5.4 % | 36.0 % | 0.37 | 0.52 | 19.4 % | 100 % | 100 % |
| T2 SPY | +38.7 % | +9.5 % | 25.4 % | 0.63 | 0.89 | 16.8 % | 100 % | 100 % |

After costs, buy-and-hold loses about 0.1 percentage point. Strategy A at 2× costs: T1 +7.5 %,
T2 +28.5 %; at 20 bp: T1 +7.1 %, T2 +24.2 %. Dividends are excluded everywhere.

## Secondary runs (for information; they do not change the outcome)

| Run | Trades | Net profit | Annualised | Max drawdown | Sharpe | Largest share of profit |
| --- | --- | --- | --- | --- | --- | --- |
| T1 without the 8 original stocks | 45 | +8,501 | +6.4 % | 6.8 % | 0.64 | AMAT 49.7 % |
| T1 untouched window (2020-02-03 to 07-24) | 18 | −605 | −1.3 % | 8.4 % | −0.09 | no net profit |
| T1 on Stage 1.1 | 46 | +7,784 | +5.9 % | 8.4 % | 0.56 | AMAT 54.3 % |
| **T2 without the 8 original stocks** | 113 | **+11,808** | +3.2 % | 12.7 % | 0.40 | CRWD 53.5 % |
| T2 on Stage 1.1 | 106 | +32,146 | identical to primary | | | NVDA 26.2 % |

In the T2 run without the 8 original stocks, equal-weight buy-and-hold made +9.6 % (Sharpe 0.23)
and SPY +38.7 % (Sharpe 0.63).

## What the results say about concentration

- **T2:** the 8 hand-picked stocks are only 8 of the 100, but removing them cuts net profit from
  32,146 to 11,808 and the Sharpe ratio from 0.89 to 0.40, below SPY's 0.63. Without them, a
  different single stock (CRWD) supplies 53.5 % of the profit.
- **Top five trades:** in T2 they supply 101 % of net profit, so the other 101 trades together
  lost slightly. In T1 the top five supply 198 %.
- **T1** is mostly one trade: AMAT supplied 53.6 % from a single trade. The strictly untouched
  window lost money on 18 trades.
- The pattern is the same as in the original backtest: a few large trends carry the whole result.
  Under the registered gates, that is not evidence of a repeatable edge.

## Delisting (frozen behaviour, unchanged)

| Run | Stock | Last trade | Held until | Sessions tied up | Capital tied up | Trade result | At recorded exit value (indication only) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T2 primary | TWTR | 2022-10-27 | 2024-12-31 | 546 | 8,270 | +522 | +77 more |
| T2 without the 8 | TWTR | 2022-10-27 | 2024-12-31 | 546 | 8,001 | +505 | +75 more |

- One of the 5 position slots was blocked for 26 of T2's 43 months.
- In that time 2,391 signals were skipped for lack of a free slot. Most would have been skipped
  anyway with the other four slots full; the true effect cannot be measured without a different
  simulator convention, which would be a separately labelled sensitivity run.
- AGN (T1) and DISCA (T2) were never held when they stopped trading.

## Data notes

- **Split validation passed** for every security in every window, on both datasets, with only the
  two registered exceptions. There were no RTX trades.
- **BIIB:** trading was halted all day on 2020-11-06, so the frozen gap rule drops its bars before
  2020-11-09 (467 bars). BIIB therefore had too little history to trade in T1.
- **Stage 1.1 sensitivity:** T2 is identical. T1 differs by one trade (net 7,784 against 7,885)
  because of the repaired 2021-04-19 bars.

## Reproducibility

- The base scenario of each primary run was rerun in the same process from freshly loaded data,
  and its fingerprint matched.
- A second full run in a new process (20261204T122845Z, deleted afterwards) gave identical result
  fingerprints for all 21 runs and identical data fingerprints.
- Recorded in `run_log.json`:
  - Python 3.12.3 and every installed package version;
  - dataset sha256 (hybrid `7357aa5f…`, Stage 1.1 `aca74789…`);
  - the freeze verifier output (PASS, 14 of 14 tamper checks);
  - data and result fingerprints of every run.
- The protected-data check passed after the run.
