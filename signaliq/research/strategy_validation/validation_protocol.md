# Strategy A validation protocol (REGISTERED, version 1, 2026-12-04)

Approved by the owner on 2026-12-04. The exact settings are in `validation_protocol.json`; this file
explains them. Both files are fixed by `protocol_registration.txt` (sha256) before any run, and the
harness refuses to run if either changes. Research use only; nothing here is customer-facing.
Revision 4.7, package v8 and every protected database stay unchanged.

We are not trying to make Strategy A pass. We are finding out whether it deserves to exist.

## 1. What is tested

Strategy A exactly as frozen in `strategy_a_freeze.json` (rules version 1.0, parameters hash
`4860ad7f29baad04…`, code at commit `5465885`). `scripts/verify_strategy_a_freeze.py --self-test`
must pass before every run. The logic and parameters are never changed, whatever the results.

## 2. Tests

| Test | Kind | Universe (fixed, point-in-time) | Trading dates | History read from |
| --- | --- | --- | --- | --- |
| **T1** | time out-of-sample (earlier dates) | the 100 members at the 2020-01-31 decision | 2020-02-03 to 2021-05-28 | 2019-01-02 |
| **T2** | universe generalisation on the original dates | the 100 members at the 2021-05-28 decision | 2021-06-01 to 2024-12-31 | 2020-07-27 |

T2 is never reported as a time out-of-sample test. Not run: 2016-2019 (no point-in-time universe)
and 2025 onwards (not authorised). Members come from the primary dataset.

**Primary run** of each test: all 100 members, full window, primary dataset. Secondary runs, each
labelled and reported separately:

- **without the 8 original hand-picked symbols** (AAPL, MSFT, NVDA, AMD, AMZN, META, TSLA, GOOGL),
  as a full new simulation, not a subtraction;
- **T1 untouched window**: 2020-02-03 to 2020-07-24, the dates the original run never read;
- **Stage 1.1 sensitivity**: the same members and windows on Stage 1.1 bars.

## 3. Data and transformation

- Primary data: hybrid dataset version 3, sha256 `7357aa5f…`; sensitivity: Stage 1.1, sha256
  `aca74789…`. Both opened read-only (`mode=ro&immutable=1`); the checksum is verified before
  each run.
- Transformation, the only one applied: for each bar of `security_bars`, open, high, low and
  close are divided by its `split_factor`, and volume is multiplied by it and rounded. This is the
  split adjustment Strategy A was tested with. Dividends are not adjusted (as in the original run).
  Bars after the period end and before the history start are not read.
- The frozen bar-selection rule of `load_daily_bars` is applied unchanged: only trading days, and
  only each security's unbroken run of sessions up to the last bar read.
- Each security is labelled by its last symbol (unique among each test's members).

## 4. Split-adjustment validation (before any simulation; the run stops on any failure)

For every security read:

1. **Vendor cross-check:** the adjusted close divided by Alpaca's own adjusted close is constant
   within 0.2 % across all bars (it may differ from 1 because Alpaca's figure includes corporate
   actions after 2024).
2. **Event cross-check:** every step in `split_factor` matches an event in `split_checks` with
   verdict `consistent` (same date, ratio within 0.1 %), and every such event in the bars read
   has a step. Events with another verdict must have no step.
3. **Continuity:** on every event date and step date, the adjusted close moves by less than 40 %
   from the previous bar.

Registered exceptions (found before any run, from the data alone): RTX (UTX) on 2020-04-03 (spin-off
of Carrier and Otis, not adjusted; Alpaca's 0.5 factor is contradicted by the prices) and PARA
(Alpaca's adjusted close unusable; no split in the data). Trades in RTX are listed in the report.

## 5. Settings

- Costs: 5 bp slippage per side (`base`), 10 bp (`worse`, 2× baseline), 20 bp (`severe`, for
  information). Commission zero, as in the original.
- Starting equity 100,000 USD of virtual money.
- Delisting: the frozen simulator's behaviour, unchanged (a position whose stock stops trading
  is held at its last close until the period ends).

## 6. Gates (primary run of each test)

| Gate | Requirement | Scenario |
| --- | --- | --- |
| Closed trades | at least 100 | base |
| Net performance | net profit positive | base |
| Costs | net profit positive | worse (2× baseline) |
| Maximum drawdown | at most 20 % | base |
| Profit from one stock | at most 25 % of net profit | base |

Outcome per test:

- **INSUFFICIENT EVIDENCE**: fewer than 100 trades, whatever else happens;
- otherwise **FAIL** if any gate is missed;
- otherwise **PASS**.

Secondary runs show the same checks for information; they do not change the outcome.

A pass is not proof of profitability: market regimes, trade distribution, execution assumptions
and point-in-time data are reviewed as well. On a fail, stop and investigate; parameters are not
changed.

## 7. Mandatory reporting (not gates)

- For Strategy A and for both benchmarks, equal-weight buy-and-hold of the same members and SPY
  (each bought at the first session's open and sold at the last close, delisted stocks held at
  their last close):
  - total and annualised return;
  - maximum drawdown;
  - Sharpe and Sortino ratios (risk-free rate zero; Sortino uses the downside deviation of daily
    returns);
  - annualised volatility;
  - share of time invested;
  - results after costs.
- Delisting: every affected position, how many sessions its capital stayed tied up, its result,
  the signals skipped for lack of a free slot while it was held, and, labelled as an indication
  only, how the result would differ at the recorded exit value.
- Per-symbol results, concentration, and the excluded bars per security.
- Python and package versions, git commit, dataset checksums, data and result fingerprints of
  every run.

## 8. Expected limits, stated before running

- T1 has 334 sessions and at most 5 positions. The original made 62 trades in 903 sessions, so
  T1 will probably end as INSUFFICIENT EVIDENCE.
- The universes are large US companies; delisted members are mergers, not failures.
- Benchmarks and strategy both exclude dividends.
