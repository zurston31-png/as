# Phase 1k: audit of the completeness bound (preparation only)

Scope as instructed: stored data only. **No external requests, no database changes, no credentials
accessed** (the four backup variables: names checked, all unset). No Stage 2, no expansion.

This report keeps three questions apart:
- **mathematical correctness:** is the bound true, given its premises?
- **implementation correctness:** does the code compute what the mathematics says?
- **market-data reliability:** are the premises true of the data?

## Result

| Status | Decisions | |
| --- | --- | --- |
| **PASS** | **15** | see the exact meaning below; it is **not** independent verification |
| **CONDITIONAL** | **41** | each with its named condition (`decision_status_final.txt`) |
| **UNRESOLVED** | **3** | 2021-11-30, 2021-12-31, 2022-04-29: membership uncertain (labelled everywhere membership is shown) |

**Why this is not the Phase 1j count (23 / 33 / 3).**
- The Phase 1k fixes improved one decision: 2020-09-30 becomes PASS.
- The audit found a gap that removes nine. UHAL.B, a common share class (U-Haul non-voting,
  renamed from UHALB on 2022-12-19), has **no stored data at all**, so no decision from
  2022-12-30 on can be PASS. Those 9 PASS decisions are now CONDITIONAL.

### What PASS means, exactly

A decision is PASS when, **using only Alpaca's stored data**, no ticker without daily data that
passes the stored price and history tests can have a 63-session median at or above the 100th
member's. That holds:
- with a known defect day losing 15 average days of volume, and
- with an undetected lost day of 9 average days (above the largest full day observed, 8.77) in
  every month of the window.

It **relies on**:
1. Alpaca's stored monthly bars of every candidate being sums of its daily trading. Checked only
   where daily bars exist: 92,515 ticker-months, 0 exceptions. It **cannot be checked** for the
   17,405 tickers without daily data.
2. Alpaca's rename records linking every renamed security. 101 of the 102 ticker changes seen in
   the daily data are recorded; LB to BBWI is missing.
3. The candidate pool containing every ticker that traded:
   - 337 renamed tickers are not in the pool, and none has stored bars;
   - 314 of them are preferred shares, warrants, rights, units or called securities **by symbol
     convention only** (an assumption);
   - 18 are escrow, CVR or CUSIP-style identifiers;
   - 3 are a test symbol and two bankrupt preferreds;
   - UHAL.B is a gap (above).
4. Stored members' medians being as computed from Alpaca's daily bars. Recomputed: 40,359 of
   40,359 identical.
5. Losses being losses, never invented volume. A lower true 100th-member median would only make
   the check stricter in the right direction.

**PASS does not mean:** that any of this was checked against a source other than Alpaca; that
undetected partial losses do not exist; or that the universe is completeness-proven.

## 1. Mathematical correctness of the bound (item 1)

**Claim.** Take a decision D, its 63-session window, and the cutoff T > 0 (the 100th member's
median). If a security's values satisfy Σ_k min(w_k, ⌊S_k / T⌋) < 32, its median is below T.

**Proof, with each boundary checked:**

| Point | Why it holds | Checked on data |
| --- | --- | --- |
| Off-by-one | 63 values: `statistics.median` returns the 32nd smallest; median ≥ T ⟺ at least 32 values ≥ T. NEED = 32 = (63 + 1) / 2 | every decision has ≥ 63 sessions before it (data from 2016) |
| Missing sessions | a session without a real trade is 0 in the window; 0 < T, so it never counts | n/a |
| Calendar boundaries | the window is the last 63 exchange sessions up to D, as in the membership rule | exchange calendar = sessions in the data, 1,321 of 1,321 (2019-09 to 2024-11) |
| Decision month | every decision is the last session of its month, so its month lies wholly inside the window | completeness audit, premise check |
| Partial first month | only its w_k window sessions are counted, while S_k covers the whole month: still an upper bound | n/a |
| Per-month cap | each counted session has close × volume ≥ T. Their sum is ≤ (monthly high) × (monthly volume) = S_k, because close ≤ day high ≤ monthly high, and window volume ≤ monthly volume. So at most ⌊S_k / T⌋ of them, and at most w_k | monthly volume = Σ daily volumes and monthly high ≥ every daily close: 92,515 ticker-months, 0 exceptions (Stage 1.1). Monthly and daily bars are both raw SIP |
| Prices | raw on both sides: no split or dividend adjustment can lower S_k | fetch code: monthly bars "SIP raw, literal tickers"; daily bars raw |
| Ties | the test counts median = T as reaching (a tie can enter by security id) | n/a |
| Ticker changes | the window follows the **security**. S_k must include every ticker the security traded under in month k | see section 6 |
| Rounding | ⌊x + 1e-9⌋: a float error can only raise a count | n/a |

**Eligibility tests:**
- **Price:** the monthly close is the last daily close, 57,837 of 57,837; a monthly close below
  $5 means no qualifying close on D.
- **History:** at most the sessions in months with a trade, counting every earlier ticker in the
  rename chain.
- **Type:** never used.

## 2. Independent reproduction (item 2)

`scripts/independent_bound_check.py` shares no code with Phase 1j. It uses the exchange calendar
the membership rule uses, recomputes every median from daily bars, finds the bound **exactly** by
enumerating every threshold S_k / j (not by bisection), and sums all of a security's tickers.
Results (`independent_bound_check_*.txt`; Stage 1.1 and hybrid identical):

| Check | Result |
| --- | --- |
| Eligible security-decisions | **40,359**: Phase 1j's 40,166 plus the 193 it skipped because the ticker changed in the window |
| Recomputed medians vs stored | **0 differ** |
| Median above the bound (all the security's tickers) | **0**; highest median / bound **0.5250** (same as Phase 1j) |
| Median above the bound from the decision-day ticker alone | **83**. Phase 1j's method, applied to the skipped cases, would have **failed** |
| Same, plus Alpaca's recorded rename chain (date-limited) | **1**: LB to BBWI, missing from Alpaca's records |

The 0 violations validate the premises on securities with daily data. They do **not** validate
the 17,405 tickers without daily data (section "What PASS means").

## 3. Implementation defects found and fixed

`scripts/completeness_recheck_v2.py` is Phase 1j's script with these fixes; Phase 1j's outputs
are left as they were.

| Defect in Phase 1j | Effect | Fix |
| --- | --- | --- |
| The median count used the ticker's own monthly bars only; the history cap followed one rename step | the bound is wrong for a renamed security (83 real cases) | sum every ticker in the rename chain. Each earlier ticker counts only while it belonged to the security, anchored at the decision, with two months' slack for Alpaca's recorded dates, which trail the first trade under the new ticker by up to 10 days |
| Undated chains (my first attempt) pulled in other companies through reused tickers: CTRA (Contura, then Coterra), FISV to FI (Fiserv took Frank's old ticker in 2023), FB to META, PEAK to DOC | the bound stayed valid but useless: false entrants at 0 days | the dating rule above |
| 87 not-selected tickers whose security already has daily data (GOTU = GSX, HYLN = SHLL) were treated as left out | spurious entrants once chains are followed | excluded; their membership is computed exactly |
| Rounding tolerance 1e-12 | negligible | 1e-9, in the safe direction |

**Effect on Phase 1j's numbers** (`completeness_recheck_v2_*.txt`): identical at 56 decisions.
Three breakpoints changed, because SPAQ and SBE were linked tickers:
- 2020-09-30: 8.9 → 9.7 days (now PASS);
- 2020-12-31: 5.0 → 7.3;
- 2021-01-29: 2.8 → 4.0.

The 9-15-day sensitivity is unchanged: **no possible entrant** at any decision.

## 4. The 41 CONDITIONAL decisions (item 4)

`minimum_scenarios_summary.txt` gives, per decision, the smallest hidden-volume scenario that
lets an eligible ticker without daily data reach the 100th member (`decision_status_final.txt`
names the ticker):

| Scenario | Smallest over all decisions | Decisions needing less than 9 average days |
| --- | --- | --- |
| **one lost day in one month** (the defects seen so far) | **6.5** (SMR, Nov 2024, at 2024-11-29) | **2**: 2024-11-29 (SMR, 6.5), 2021-02-26 (BLDP, Jan 2021, 7.6) |
| one lost day in **every** month (Phase 1j's measure) | 3.3 (SMR, 2024-11-29) | 30 |
| cheapest total hidden volume, spread optimally | 8.0 (SMR, 2024-11-29) | 1 |

**Limits:**
- Reaching the bound is necessary for a ticker to become a member, **not sufficient**. The bound
  lets every session that could be at the cutoff be exactly there.
- Real medians were at most 0.525 of their bound in all 40,359 checked cases. That is indicative,
  not a bound.
- 9 of the 41 are CONDITIONAL only because of UHAL.B.

## 5. The 3 UNRESOLVED decisions downstream (item 5)

| Code that shows membership | Before | Now |
| --- | --- | --- |
| stage report (`universe_validation_batch.py`) | labels shown (Phase 1h) | unchanged, now from the shared module `app/universe/uncertainty.py` |
| `compare_stage_versions.py`, `excluded_type_impact.py`, `measure_rules.py`, `audit_issuers.py`, `issuer_gap_check.py` (diagnostics) | **no labels** | the same block, refused if the label no longer matches the data. Rendered on the real databases |
| Strategy A, the API | do not read the universe (IEX data; curated starter symbols) | n/a |

Tests: `tests/test_uncertainty_lines.py` (shown when matching, refused when stale, missing file
reported).

## 6. Ticker changes: gaps and double counting (item 6)

`ticker_change_audit.txt`, `rename_pool_coverage.txt`.

**Daily data:** 99 securities, 102 ticker changes.
- 101 are recorded by Alpaca.
- **Gaps:** 1, YNDX to NBIS (665 sessions; the documented trading suspension). It falls in no
  member's window.
- **Double counting:** impossible in the daily bars (one row per security per session). The 31
  "common session" cases are tickers reused by other companies, such as META for a fund before
  Facebook.
- No ticker reappears after a change.

**Tickers without daily data:**
- Monthly bars are per literal ticker, so the bound needs the rename chain (section 3).
- Alpaca's rename records miss at least 1 in 102 changes.
- 337 rename targets are absent from the pool (section "What PASS means").
- A reused ticker adds another company's volume. That only loosens the bound: safe, never
  undercounting.

## 7. Checks (items 7-8)

| Check | Result |
| --- | --- |
| External requests / database changes / credentials | none / none / not accessed (variables unset) |
| Protected data (`protected_data_check.txt`) | **PASS** (all protected databases, hybrid 7357aa5f…, IEX 15,861 bars e66890e79788fc78, Strategy A 13 of 13, Stage 1.1 21 of 21 tables) |
| Tests | **994 passed** (code consistency, not market-data accuracy) |
| Lint | clean, except the pre-existing findings in `tests/test_validation.py` (left untouched) |

## 8. Summary

**Mathematically correct:** the median bound, with its premises stated. The boundary points are
in section 1.

**Implementation:**
- Phase 1j's code was wrong for renamed securities, and also counted linked tickers as left out.
  Both are fixed.
- An independent implementation agrees (0 violations in 40,359 cases).
- The corrected results differ from Phase 1j's at 3 decisions, all in the safe direction.

**Market-data reliability** (unresolved and material):
- Every number comes from Alpaca.
- The monthly bars of the 17,405 tickers without daily data cannot be checked.
- Alpaca's rename records are incomplete (LB to BBWI).
- UHAL.B has no data.
- 314 rename targets are judged non-common by symbol form only.
- Losses milder than about 90% are invisible.
- No independent source exists here, and there is no external backup.
