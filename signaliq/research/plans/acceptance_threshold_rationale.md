# Acceptance threshold rationale (to be frozen before any vendor data is seen)

Every number below is measured from stored data (`research/results/phase1m/threshold_evidence.txt`)
or follows from the consequence of an error. Once you approve it, the rules are frozen
(`acceptance_rules_frozen.txt`). A later change needs a new, dated version with its reason,
written **before** any vendor result is looked at.

**What the checks so far do and don't show:**
- The package's 22 of 22 checks show the test set is **reproducible and internally consistent**.
- The 994 passing tests show the **software passes its current tests**.
- **Neither shows that the historical universe is complete or that the data is accurate.** Only
  independent data can show that, and these thresholds decide whether a source qualifies.

## 1. Three principles

1. **Thresholds apply only to independently confirmed cases** (our type confirmed by two or more
   agreeing sources, or resolved by the documented rules).
   - A disagreement on a single-source case is not counted for or against the vendor. It is
     recorded and settled with SEC evidence.
   - If the vendor proves right, that is a finding about our data, and it is reported.
2. **Where an error changes the universe, the tolerance is zero.** It is a hard failure,
   whatever the sample size and whatever the vendor scores elsewhere.
3. **A pass on a small sample is a screen, not a proof.** Each threshold below states what a pass
   proves, as an exact 95% upper bound on the vendor's true error rate (Clopper-Pearson).

## 2. Type thresholds

| Category | Confirmed cases (n) | Rule | What a pass proves (95% upper bound on true error) | Why |
| --- | --- | --- | --- | --- |
| **Membership-relevant common stocks**: ever a member (208), or ranked 101-150 at some decision (95) | **303** | **100%**. Any disagreement is investigated with SEC evidence. A confirmed vendor error is a FAIL; a confirmed error of ours is reported as a membership correction | 0 errors in the 208 members: at most **1.43%** | A wrong type here changes who is in the top 100, directly or at the margin. A large pool of ordinary stocks cannot dilute an error in this set: it is judged alone |
| **Other confirmed common stocks** | **510** (813 confirmed minus 303) | **99%**: at most 5 disagreements, each investigated individually | 0 errors: **0.59%**; 5 errors: **2.05%** | These affect the pool, not current membership. One percent leaves room for genuine classification disputes (e.g. REIT or tracking-stock edge cases) without hiding a pattern; every disagreement is still listed |
| **Non-common securities large enough to matter**: 27 ADRs, 46 ETFs, 3 of unknown type whose 63-session median reached the 150th eligible rank at some decision | **76** | **0 tolerance in the critical direction.** If the vendor types any of them as common stock and SEC evidence confirms the vendor is wrong, it is a FAIL: that error would admit a fund or an ADR to the universe | n/a (each case judged) | These are the securities where a type error would actually change membership (e.g. TSM, ASML, BABA, PDD, NVO; SPY, QQQ, TQQQ) |
| **Other confirmed ADRs** | **36** (all confirmed ADRs; those also in the 76 are judged by that row first) | **97%: at most 1 disagreement. A screen only** | 0 errors: up to **7.98%**; 1 error: up to **12.51%** | 36 cases cannot prove good ADR classification. They can only catch a vendor that is plainly bad. Strength comes from the critical row above and from the SEC check: 20-F covers list the ADS. Passing this row is **not** reported as evidence of accurate ADR typing |
| **ETFs** (outside the 76) | 2 confirmed, 92 single-source | no percentage. Disagreements recorded and settled with SEC evidence | n/a | Too few confirmed cases for any rate |
| **Share classes** | **13**: the 7 pairs and the 6 SEC-confirmed common classes, extended by every class pair the SEC verification finds | **100% distinguished: a hard failure** (H3) | 0 errors in 13: up to **20.58%**. **The sample is too small to prove anything by itself**; that is why it is a zero-tolerance identity rule, and why the SEC layer must add every registered class pair to the denominator | A merged share class is an identity error, not a classification dispute. It corrupts every window it touches |
| **Our unknown-type securities** | 21 (18 outside the 76) | not scored; the vendor's type is new evidence | n/a | We have no confirmed type to compare with |

**Identity errors are never part of a type rate.** A merged company or a merged share class
(H2, H3) fails the vendor even at 100% type accuracy.

## 3. Delisting dates: three different events, three comparisons

The proposed single "3 sessions" tolerance is withdrawn. It compared different events with one
number.

**Measured:** for the 97 ended securities with a Form 25, the gap from our last trade to the
Form 25 filing was:
- 0 sessions (9), 1 session (69), 2-6 sessions (6), and 11-54 sessions (13);
- median 1, 90th percentile 15, maximum 54.

A Form 25 takes effect 10 calendar days after filing (about 7 sessions). The long tail is
securities whose trading stopped well before the notice: suspensions, bankruptcies, late
filings.

| Comparison | Our reference | Vendor field | Rule | Why |
| --- | --- | --- | --- | --- |
| **(a) Last trading date** | our last session with a real trade (consolidated SIP bars) | the vendor's last price date | **exact: 0 sessions.** A later vendor date is CONDITIONAL only if it is shown to be over-the-counter trading after the exchange delisting. **An earlier vendor date is a FAIL** for the 117 confirmed cases: it would leave out real trading and shorten a median window | Both come from the consolidated tape of the same days. There is no measurement reason for any gap |
| **(b) Official delisting date** | the Form 25 notice: its filing date and its effective date (filing + 10 calendar days) | the vendor's delisting or effective date | **within that window** (filing date to effective date, inclusive). Outside it, a FAIL for the 97 cases with a Form 25, unless the vendor's date matches another documented event (e.g. a trading suspension date from an SEC filing), which is then CONDITIONAL | Vendors record either the filing or the effective date. Both are official; anything else is not that event |
| **(c) Vendor inactive date** | none (an administrative date) | when the vendor marked the security inactive | **consistency only**: it must not precede the vendor's own last price date. Not compared with our data | It records when the vendor updated its database, not a market event |
| **Cases without a Form 25** (confirmed mergers or bankruptcies only) | the event date from the confirming 8-K / Alpaca record | the vendor's delisting date | within **10 sessions** after our last trade, otherwise CONDITIONAL with the vendor's reason recorded | Without an official notice there is no exact date to test against. Ten sessions spans the Form 25 effective lag measured above for the typical case. A bigger gap is investigated, not automatically failed, because the reference itself is weaker |
| **Unexplained and single-source cases** | none confirmed | any | recorded as new evidence; never scored | We cannot test a vendor against a fact we do not have |

## 4. The other zero-tolerance rules

| Rule | Why zero |
| --- | --- |
| **All 59 decisions rebuilt** (H4), each difference traced to a cause | One untraceable difference means the vendor's universe and ours disagree for a reason nobody knows. That is the question this whole evaluation exists to answer |
| **Renames and ticker reuse** (H2: 102 + 36 cases) | One identity error puts another company's prices into a security's window |
| **Licence** (H6) | A paid SignalIQ built on data licensed only for internal research, or for personal use, would breach the licence whatever the data's quality |
| **Unadjusted OHLCV** (H5) | The membership rule uses raw prices (the $5 filter) and raw volume. Adjusted data cannot reproduce it |

## 5. Price samples (G)

**Rule:** close within **0.5%** and volume within **2%** of our Alpaca SIP raw bar. A mismatch is
CONDITIONAL with its cause recorded; the absence of unadjusted data is a FAIL (H5).

**Why these numbers:**
- **Close:** consolidated closing prices should agree exactly. 0.5% leaves room only for a
  different official-close convention, such as the closing auction price versus the last trade.
- **Volume:** vendors differ legitimately on whether odd lots and some late or corrected trades
  count. 2% covers that and no more.
- **The real check is the cause:** a systematic pattern (many mismatches in one direction) is
  investigated as a data-definition difference before any decision.

## 6. Freeze procedure

1. You approve this rationale and the package (`provider_evaluation_plan.md`).
2. Both files' sha256 are recorded in `acceptance_rules_frozen.txt` and committed **before any
   vendor data exists**. `verify_package.py` checks the frozen hashes on every run.
3. A later change is a new, dated rules version with its reason, made before vendor results are
   seen. The vendor report states which version it was judged by.
