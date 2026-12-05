# Strategy A diagnostics (2026-12-05)

Read-only investigation of validation run `20261204T122726Z`, approved by the owner on 2026-12-05.
**The registered results are unchanged: T1 INSUFFICIENT EVIDENCE, T2 FAIL.** Nothing here replaces
them, and Strategy A was not changed. Produced by `scripts/diagnose_strategy_a.py`; numbers in
`diagnostics.json`.

How the numbers were checked:

- The script re-simulated the frozen strategy and checked every result fingerprint (2 tests × 2
  universes × 3 cost levels) against the run log. All matched, so these diagnostics describe
  exactly the registered runs.
- The pre-run checks passed again: registration, freeze verifier, clean tree, dataset checksums.

## 1. Outliers: does the profit depend on a few trades? (base costs)

| | T1 | T2 | T2 without the 8 |
| --- | --- | --- | --- |
| Trades | 45 | 106 | 113 |
| Net profit | +7,885 | +32,146 | +11,808 |
| … without the best trade | +3,657 | +24,136 | +5,413 |
| … without the best 3 | −3,495 | +9,556 | −6,045 |
| … without the best 5 | −7,761 | **−349** | −14,282 |
| … without the best 10 | −13,234 | −17,368 | −26,771 |
| Profit factor without the best 5 | 0.49 | 0.99 | 0.63 |
| Median trade | −492 (−1.0 R) | −501 (−1.0 R) | −501 (−1.0 R) |
| Trades losing at least 1 R | 26 | 55 | 63 |
| Trades winning at least 3 R | 5 | 12 | 10 |
| Best trades that cover all the profit | 2 | 5 | 2 |

**Finding:** the typical trade is a full stop-out. The result depends on catching a handful of very
large trends. Removing just the best 3 to 5 trades erases the profit in every test.

Removing a trade only subtracts its recorded result. A real run would have used the freed cash and
slot differently, so this is an indication, not a simulation.

## 2. The original 8 hand-picked stocks against the other 92 (inside the primary runs)

| | Trades | Net profit | Win rate | Mean R |
| --- | --- | --- | --- | --- |
| T1: original 8 | 4 | +363 | 25 % | 0.26 |
| T1: other 92 | 41 | +7,521 | 32 % | 0.40 |
| **T2: original 8** | 12 | **+14,010** | **67 %** | **2.22** |
| T2: other 92 | 94 | +18,135 | 28 % | 0.35 |

**Finding:** in T2, the original 8 made 11 % of the trades but 44 % of the profit. Their trades won
two times out of three, against about one in four for everyone else. These are the stocks picked
in 2026 knowing they had been winners, and they overlap the dates the strategy was developed on.
In T1, earlier dates, they contributed almost nothing.

## 3. TWTR delisting sensitivity (SEPARATELY LABELLED; not Strategy A's result)

Rule tested: a stock is sold at the close of its last trading session instead of being held at
that price until the period ends.

How it was built:

- The rule was added to a copy of the frozen simulator by patching its source at one anchor. The
  frozen files are untouched.
- With no delisting dates given, the copy reproduces every frozen result fingerprint exactly, so
  the patch changes nothing else.
- The primary result stays the registered one.

| | Trades | Net profit | Max drawdown | Sharpe | Largest share of profit | Gate outcome (for information) |
| --- | --- | --- | --- | --- | --- | --- |
| T2 primary, frozen (registered) | 106 | +32,146 | 11.5 % | 0.89 | NVDA 26.2 % | FAIL |
| T2 primary, sensitivity | 122 | +32,761 | 11.5 % | 0.83 | NVDA 29.2 % | FAIL |
| T2 without the 8, frozen | 113 | +11,808 | 12.7 % | 0.40 | CRWD 53.5 % | (secondary) |
| T2 without the 8, sensitivity | 135 | +8,697 | 15.5 % | 0.29 | PLTR 66.0 % | FAIL |

- At 2× costs the sensitivity makes T2 primary +28,951, and T2 without the 8 +5,470.
- T1 is unchanged: AGN was never held when it stopped trading. DISCA was also never held.

**Finding:** freeing the blocked slot added 16 trades, mostly stop-outs. Profit barely moved,
risk-adjusted results got slightly worse, and concentration got worse. The blocked slot did not
hide an edge, and it does not explain the failure.

## 4. Dividends (accounting check only; nothing added to either side)

- Neither research database stores cash dividends. The corporate-action types are mergers, splits,
  spin-offs, name changes and removals only.
- The stored Alpaca adjusted close is split-only. For example, AAPL's 8 bars before its 2023-08-11
  ex-dividend date equal Alpaca's adjusted close exactly.
- So every reported return, Strategy A and both benchmarks alike, is a price return without
  dividends. The comparison is consistent, but it understates buy-and-hold more than Strategy A:
  buy-and-hold was fully invested, while Strategy A averaged 37 % (T1) and 47 % (T2) of equity in
  stocks.
- Correcting this needs dividend data that is not in the container (an external request, not
  authorised). Until then, read the benchmark comparisons as favouring Strategy A slightly.

## 5. Market regimes: risk management or stock selection? (base costs)

The regime is SPY above or below its 200-session average, as known at the previous close. Each
row compares Strategy A with:

- SPY and the equal-weight basket of the run's own stocks;
- the same two benchmarks **exposure-matched**: held each day at Strategy A's own invested
  fraction from the previous close, the rest in cash.

The exposure-matched benchmarks show what the same amount of market exposure would have earned
without Strategy A's stock selection.

**T1, time out-of-sample (100 stocks)**

| Period | Sessions | Strategy A | SPY | Equal weight | SPY, matched | Equal weight, matched | Invested |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SPY below average | 62 | −0.9 % | +11.5 % | +12.3 % | +3.9 % | +4.1 % | 13 % |
| SPY above average | 271 | +8.8 % | +16.3 % | +25.1 % | +7.8 % | +10.1 % | 42 % |
| Whole test | 333 | +7.9 % | +29.6 % | +40.5 % | **+12.0 %** | +14.6 % | 37 % |

**T2 without the 8 original stocks (92 stocks; the cleanest view of selection)**

| Period | Sessions | Strategy A | SPY | Equal weight | SPY, matched | Equal weight, matched | Invested |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2021 (from 1 Jun) | 149 | +3.4 % | +13.2 % | +0.5 % | +5.9 % | −0.9 % | 52 % |
| **2022** | 251 | **−1.0 %** | −19.5 % | −23.6 % | **−12.8 %** | −16.7 % | 43 % |
| 2023 | 250 | +3.9 % | +24.3 % | +21.3 % | +8.1 % | +6.9 % | 45 % |
| 2024 | 252 | +5.1 % | +23.3 % | +18.4 % | +9.1 % | +5.8 % | 47 % |
| Whole test | 902 | +11.8 % | +39.7 % | +10.3 % | **+9.0 %** | −6.6 % | 46 % |

**T2 with all 100 stocks:** Strategy A +32.1 % against exposure-matched SPY +11.0 % and
exposure-matched equal weight +0.2 %. Against exposure-matched SPY, year by year:

- 2021: +5.9 % against +6.7 %;
- 2022: −0.3 % against −12.6 %;
- 2023: +12.7 % against +9.2 %;
- 2024: +11.0 % against +9.0 %.

Those wins in 2023 and 2024 include the hand-picked stocks.

**Finding:**

- **Correction to an earlier statement.** The 2022 result was **not** mainly from holding cash.
  SPY held at Strategy A's own exposure lost 12.6 % (12.8 % for the 92-stock run), while Strategy A
  was roughly flat. Its trend rules kept it in the few stocks that were still rising.
- **Outside 2022, without the hand-picked stocks, its selection lost value.** Strategy A trailed
  exposure-matched SPY in 2021, 2023 and 2024. Over the whole test it beat exposure-matched SPY by
  only 2.8 points, all of it from 2022.
- **In the time out-of-sample test (T1) it lost value throughout.** It made +7.9 % against +12.0 %
  for exposure-matched SPY. In the 2020 crash and rebound it missed the recovery: −0.9 % against
  +3.9 % for exposure-matched SPY on the days SPY was below its average.
- Its possible value as risk management rests on **one** bear market (2022), and the other
  downturn in the data (2020) does not confirm it. One episode is not evidence of a repeatable
  effect. It would need its own pre-registered hypothesis and test.
