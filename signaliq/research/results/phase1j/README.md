# Phase 1j results: strict completeness recheck of all 59 decisions

Scope as instructed: research only, stored data only. **No data requests** (the K request was not
sent), **no database changes**, no universe expansion, **no credentials accessed** (the four
backup variable names checked: all unset).

> **Phase 1k** (`research/results/phase1k/`) found and fixed two implementation defects (renamed securities; linked tickers) and a pool gap (UHAL.B). The corrected status is 15 PASS / 41 CONDITIONAL / 3 UNRESOLVED.

## Status of the 59 decisions

| Status | Decisions | Meaning |
| --- | --- | --- |
| **PASS** | **23** | verified on stored data: no ticker without daily data can reach the 100th member even if a known defect day lost 15 average days, or if every month of the window hid a lost day of 9 average days (above the largest full day observed, 8.77) |
| **CONDITIONAL** | **33** | passes on stored data, but a named ticker could reach if every month of its window hid an undetected lost day larger than 2.8-8.9 average days |
| **UNRESOLVED** | **3** | 2021-11-30, 2021-12-31, 2022-04-29: **membership uncertain** from the two unrepaired defect days (labelled; stored members kept). Their completeness check passes on stored data |

Per-decision table with the condition named: `decision_status.txt`. The universe is
**provisionally screened with documented exceptions**. It is not completeness-proven.

## 1. A strict median bound (new)

Phases 1h and 1i used the proof's bound, twice the mean, which is an upper bound on any median
and loose. Phase 1j bounds the **median** directly (`scripts/completeness_recheck.py`):

- **The argument:**
  - A 63-session median of at least T needs at least **32 sessions** with close x volume ≥ T.
  - Month k holds w_k window sessions, whose dollar volume is at most S_k = monthly high x
    monthly volume. So month k can supply at most min(w_k, floor(S_k / T)) such sessions.
  - If those caps sum to less than 32, the median cannot reach T.
- **Checked against real medians** (`validate_median_bound_*.txt`): across all 40,166 eligible
  security-decisions with daily data, **0** stored medians exceed their monthly-bar bound. The
  highest is 52.5% of the bound.
- **Eligibility tests** (strict, from stored monthly bars):
  - **Price:** monthly close equals decision-day close, verified 57,837 of 57,837.
  - **History:** at most the sessions in months with a trade. History follows the security, so
    the months of earlier tickers are counted too (2,536 renames in Alpaca's stored
    corporate-action pool).
  - **No ticker is excluded for its type.**

## 2. Sensitivity at 9, 10, 12 and 15 days (item 1)

`completeness_recheck_hybrid.txt`, section 1 (Stage 1.1 gives the same result):

| Allowance on known defect months | Possible entrants, all 10 affected decisions |
| --- | --- |
| 9 days | **none** |
| 10 days | **none** |
| 12 days | **none** |
| 15 days | **none** |

The first ticker to reach under a known-defect allowance is TRIP on 2021-04-30, at **19.5**
average days. Next: XLRN 25.2 (2021-11-30), MQ 24.0 (2021-12-31), CHKP 27.8 (2022-04-29). The
others reach nothing up to 30 days.

The Phase 1i exceptions are gone because the median bound counts window sessions month by month.
For example, the 2022-06-30 window holds a single March session (2022-03-31), so March's volume,
however large, supplies at most one of the 32 sessions needed. 2022-03-08 lies outside that window
altogether.

## 3. DRIP (item 2)

- **Excluded? No.** DRIP no longer reaches the 100th member at any allowance up to 30 days. That
  follows from the strict bound, which assumes nothing about its type.
- **Stored classification evidence** (`drip_evidence_scan.txt`):
  - Two SEC exhibits filed in 2020 by unrelated filers (accessions 0001193125-20-056109 and
    0001398344-20-008824, holding lists) name **"DRIP: DIREXION DLY SP OIL GAS EXP BEAR 3X"**.
  - Stored EDGAR full-text search results attribute related filings to "Direxion Shares ETF
    Trust".
  - Alpaca's stored corporate actions show DRIP's reverse splits (2016, 2019), but no type.
- **What that evidence does and doesn't establish:** it is dated before the decision and
  consistent with a leveraged fund. It is not the project's formal type resolution, which never
  ran on DRIP because DRIP never received daily data. **It was not used to exclude DRIP.**

## 4. VRSN and CFLT: the median, not the average (item 3)

`completeness_recheck_hybrid.txt`, section 3:

| | VRSN, 2020-01-31 | CFLT, 2022-02-28 |
| --- | --- | --- |
| 100th member's median | 369,461,305 | 714,358,497 |
| Sessions that could be at or above it (32 needed) | **at most 22** (window months: 1 + 7 + 7 + 7) | **at most 24** (2 + 8 + 6 + 8) |
| **Strict upper bound on its median** | **261,371,997 = 0.707 x the cutoff** | **545,147,380 = 0.763 x the cutoff** |
| Median gap to the cutoff | at least 108,089,308 | at least 169,211,117 |
| Lost day needed in **every** month of the window | 8.5 average days | 6.8 average days |
| Eligibility tests (price, history) | pass | pass |

**What this replaces:** in Phase 1i both were within 0.2-0.3 days, under the twice-the-mean
bound. Their true medians are unknown, because they have no daily data; these are strict
**upper** bounds.

**What risk remains:** the detector never examined them. Under the strict bound, crossing would
need an undetected lost day of 8.5 / 6.8 average days in each of the four months.
2022-02-28 stays CONDITIONAL because CFLT itself sets that decision's breakpoint, at 6.8.
2020-01-31 stays CONDITIONAL because of RAD, at 7.2.

## 5. Uncertainty labels (item 5)

Unchanged and still shown. The stage report prints the three uncertain decisions, and refuses a
label that no longer matches the data (`tests/test_uncertainty_lines.py`, passing). In the table
above they are the three UNRESOLVED decisions.

## 6. Checks (items 6-8)

| Check | Result |
| --- | --- |
| Data requests | 0 (K request held; no other request) |
| Credentials / backup | not accessed; four variables unset; backup waits for your setup |
| Protected data (`protected_data_check.txt`) | **PASS** (all protected databases, hybrid 7357aa5f…, IEX 15,861 bars e66890e79788fc78, Strategy A 13 of 13, Stage 1.1 21 of 21 tables) |
| Tests | **994 passed** (code consistency, not market-data accuracy) |
| Lint | clean, except the pre-existing findings in `tests/test_validation.py` |

## 7. Verified, conditional, unresolved

**Verified on stored data:**
- The strict median bound holds on every one of 40,166 real medians.
- Known defect days cannot let any ticker without daily data reach the 100th member unless a
  lost day exceeded **19.5** average days (largest full day observed: 8.77). This holds at all
  59 decisions, on both datasets.
- 23 decisions also withstand an undetected lost day of 9 average days in every month.
- The VRSN and CFLT medians are at most 0.707 and 0.763 of their cutoffs.

**Conditional** (33 decisions; condition named per decision in `decision_status.txt`):
- No undetected lost day above the stated size, between 2.8 and 8.9 average days, in every month
  of the named ticker's window.
- Weakest: SBE on 2021-01-29 (2.8), SMR on 2024-11-29 (3.3), BLDP on 2021-02-26 / 2021-03-31
  (4.0 / 4.4).
- "A lost day in every month" is stricter than the single-day defects seen so far.

**Unresolved:**
- The three uncertain membership decisions.
- No source independent of Alpaca, for anything.
- Losses milder than about 90% are invisible to the detector, and tickers without daily data are
  never examined.
- K (likely defect, unconfirmed).
- No external backup.
