# Acceptance threshold rationale (revision 4: for review; the freeze is NOT active)

**Status.** Research only. No vendor has been contacted, and no vendor data has been requested or
seen. Revisions 2 and 3 and their five candidate files are unchanged. **This revision cannot be
activated as it stands:** two defects found during this review (D5, D6) need new versions of the
test set, its generator, the package and the verifier. Section 9 lists the exact changes. None has
been made.

## 0. Changes from revision 3

| # | Defect | Change in revision 4 |
| --- | --- | --- |
| **D2** (reworked) | Revision 3 counted unresolved disagreements as errors in R9 and R10. That blocks acceptance correctly, but it **reports a vendor error that was never shown** | Unresolved disagreements **block acceptance** but are **never counted or reported as vendor errors**. Error rates use **resolved cases only**. Section 2 |
| **D4** (defined) | "Systematic, undocumented difference" had no operational test | A two-part statistical test, minimum observations, the documentation required, and the consequence of each outcome. Section 5 |
| **D5** (new) | Stored Form 25 rows are attached **by issuer, not by class**. 4 securities carry only a notice for another class: QTS and TCO (preferred), PSAC and SGAM (units). PSAC and SGAM are FAIL-class in the test set **only because of a units notice** | R1 field 2 is scored for **93**, not 97. PSAC and SGAM are not confirmed ended: **115** FAIL-class ended securities, not 117. The test set needs a new version. Section 4 |
| **D6** (new) | 125 D cases in the test set still state the **withdrawn** rule ("delisting date within the Form 25 filing-to-effective window, or within 10 sessions"), which relies on **calculated** effective dates | The test set needs a new version whose D-case text states revision 4's field rules. Until then this rationale prevails (as the package already says). Section 4 |
| The 47 | "Confirmed" read as more than it was | Two separate columns: **Alpaca-supported** (all 47) and **independently supported** (SPY only, partially). All 47 stay in R7. Section 3 |

Every number comes from stored data:
- `research/results/phase1m/threshold_evidence.txt` and `threshold_evidence_v2.txt`;
- `critical_47_review.tsv`, `form25_review.tsv`;
- `form25_class_match.tsv` (new, from `scripts/form25_class_match.py`);
- `sign_test_thresholds.txt` (new).

**What the checks show:** the test set is reproducible and internally consistent, and the software
passes its tests. **Neither shows that the historical universe is complete or accurate.** These
rules decide whether an independent source qualifies to show that.

## 1. Principles

1. **The vendor is never the authority on whether the vendor is right.** Disagreements are settled
   only by independent evidence, in this order:
   1. SEC filings (Form 25, 8-K, cover pages);
   2. exchange records;
   3. historical data sourced independently of the vendor.

   Our Alpaca data is independent of the vendor but is **not ground truth**. Where Alpaca and the
   vendor disagree and nothing else settles it, the case is **UNRESOLVED**.
2. **Every disagreement is investigated individually** and written down: the case, both values,
   the evidence consulted, and the outcome.
3. **Case outcomes** (each case gets exactly one):

   | Outcome | Meaning | Counts as a vendor error? |
   | --- | --- | --- |
   | **AGREED** | the vendor matches our record (and the independent evidence, where our record has it) | no |
   | **CONFIRMED VENDOR ERROR** | independent evidence shows the vendor's value is wrong | **yes** |
   | **CORRECTION** | independent evidence shows **our** value is wrong and the vendor's right | no: the vendor counts as correct; we report a correction |
   | **CONDITIONAL** | a documented definition difference, allowed only where a rule says so | no |
   | **UNRESOLVED** | the vendor and we disagree, and no independent evidence settles it | **no, and never a pass** |

4. **A vendor that cannot be shown wrong has not been shown right.** UNRESOLVED is reported as
   unresolved: never as a confirmed vendor error, never as a pass.
5. **Where an error can change the universe, the tolerance is zero.**
6. **A pass on a small sample is a screen, not a proof.** Each threshold states what it proves:
   the exact one-sided 95% upper bound on the true error rate (Clopper-Pearson).
7. **Passing the test cases validates those cases only.** Completeness comes from the 59 rebuilds
   (R5) plus the SEC layer (R16).

## 2. D2: confirmed vendor errors vs unresolved disagreements

### Rules

- **The error rate** of a rated rule (R9, R10) is
  **confirmed vendor errors ÷ resolved cases**, where resolved = AGREED + CONFIRMED VENDOR ERROR +
  CORRECTION. **Unresolved cases are outside both numerator and denominator.**
- **The threshold** is met when confirmed vendor errors are at most **1% (R9) or 3% (R10) of the
  resolved cases, rounded down**. With every case resolved this is exactly revision 3's limit: 5 of
  510; 1 of 36.
- **Acceptance** additionally requires **no open UNRESOLVED case**. Each must be resolved by
  independent evidence, or decided by you, case by case and in writing.
- **Every report states three counts separately:** agreed (including corrections), confirmed vendor
  errors, unresolved. It may also show a **sensitivity bound**: the error-rate bound *if* every
  unresolved case were an error. That is labelled as a hypothetical, **never as a finding**.
- **Zero-tolerance rules (R1-R7, R13, R16)** are unchanged in effect: a confirmed vendor error is a
  FAIL; an unresolved case blocks. The unresolved case is still **not** reported as an error.

### Vendor-level result

| Result | When |
| --- | --- |
| **ACCEPTED** | zero confirmed vendor errors in zero-tolerance rules; rated rules within threshold; no open UNRESOLVED case; every CONDITIONAL written down |
| **NOT ACCEPTED: FAIL** | at least one confirmed vendor error in a zero-tolerance rule, or a rated rule above threshold on **confirmed** errors. Reported with the confirmed errors only |
| **NOT ACCEPTED: UNRESOLVED** | no FAIL, but at least one open UNRESOLVED case. **Reported as "not shown correct", never as "failed"**, with every open case listed |

A FAIL takes precedence: a vendor with confirmed failures is reported as FAIL, and its unresolved
cases are listed as well.

### Worked examples (R9: 510 other confirmed common stocks)

| Agreed | Confirmed errors | Unresolved | Rate (resolved only) | 95% bound | Threshold (1% of resolved, rounded down) | R9 result | Sensitivity (all unresolved as errors) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 510 | 0 | 0 | 0/510 | 0.59% | 5 | met | n/a |
| 505 | 5 | 0 | 5/510 = 0.98% | 2.05% | 5 | met | n/a |
| 500 | 2 | 8 | 2/502 = 0.40% | 1.25% | 5 | **met on errors; acceptance blocked until the 8 are resolved or decided.** Reported "2 confirmed errors, 8 unresolved", **not** "10 errors" | 10/510: bound 3.30% |
| 504 | 6 | 0 | 6/510 | 2.31% | 5 | **FAIL** | n/a |
| 396 | 4 | 110 | 4/400 = 1.00% | 2.27% | 4 | met on errors; **blocked by 110 unresolved** | hypothetical |

Revision 3 would have reported the third row as 10 errors and a FAIL. That claim would not be
supported by evidence. Revision 4 reports it as not accepted, pending the 8.

**R10 (36 confirmed ADRs, a screen only):** 0 errors in 36 bounds the rate at 7.98%; 1 error at
12.51%. With one case unresolved, the threshold is 3% of 35, rounded down: 1. Either way a pass is
**not** evidence of accurate ADR typing.

## 3. Types, and the 47 membership-critical securities

### The 47: Alpaca-supported vs independently supported

The original list is preserved exactly: 18 ADRs, 28 ETFs, 1 of unknown type. **All 47 remain in R7
with zero tolerance.** What differs is the evidence that each could enter the top 100.

| Evidence | Securities | What it rests on |
| --- | --- | --- |
| **Alpaca-supported capability** | **all 47** | the stored Alpaca SIP raw bars: their 63-session median reached the actual 100th member at one or more decisions, with every other eligibility condition met. For all 47, at least one such decision has a window with no known defect day and no repaired day. A known defect only lowers a median, so it cannot create capability. Undetected partial losses cannot be excluded. **This is one source, not validation** |
| **Independently supported, partially** | **1: SPY** | IEX exchange volume alone, a strict lower bound on consolidated volume, reaches the 100th member at **21 of 59** decisions. It is a separate exchange feed, but delivered by the same distributor (Alpaca), so the support is partial |
| **Independent evidence stored, inconclusive** | **1: QQQ** | IEX volume stays below the line. As a lower bound it proves nothing either way |
| **No independent evidence stored** | **45** | Alpaca only |

**Not independently supported (46: QQQ plus the 45), with the decisions at which Alpaca's data shows
them capable:**
- **ADRs (18):** ARM 9, ASML 38, AZN 2, BABA 59, BIDU 16, BILI 3, BNTX 6, FUTU 4, JD 30, LI 2,
  LK 2, NIO 34, NVO 1, PDD 46, SE 21, TSM 55, VALE 5, XPEV 3.
- **ETFs (27):** BIL 19, DIA 59, EWJ 5, GLD 59, IBIT 5, JNK 49, MDY 2, NVDL 7, QQQ 59, SDS 3, SH 9,
  SLV 16, SMH 53, SOXL 40, SOXS 25, SOXX 13, SPXL 41, SPXS 10, SPXU 5, SQQQ 57, TNA 25, TQQQ 59,
  TZA 2, UPRO 6, UVXY 23, VXX 27, XOP 34.
- **Unknown type (1):** TVIX 4.

**How R7 uses this:**
- A vendor typing any of the 47 as common stock is a **confirmed vendor error** only if independent
  evidence of the type shows the vendor wrong. Otherwise it is **UNRESOLVED**. Never accepted on
  the vendor's word.
- The **membership consequence** of such a type error is described from evidence:
  - for SPY, "independently shown capable at 21 decisions";
  - for the other 46, "capable on Alpaca's data only". **The actual consequence is established by
    the R5 rebuild with the vendor's own bars**, not asserted.
- No security is dropped from the 47 for lack of independent data.

### The 29 plausible large non-common securities (R8)

- **ADRs (9):** BP, GOTU, JMIA, NTES, PBR, SHEL, TAL, TME, VIPS.
- **ETFs (18):** BOIL, FBTC, FNGU, IAU, IBB, IGV, IJH, IJR, LABU, NUGT, PSQ, QLD, SDOW, SSO, TMF,
  UDOW, USO, GBTC.
- **Unknown type (2):** CRH, UGAZ.

They reached the 150th eligible rank but never the 100th member, or failed another eligibility
condition (GBTC). Each type disagreement is investigated individually. It is not described as a
membership threat; any effect shows in R5.

### The other type rules

| Category | n | Rule | 95% bound if passed |
| --- | --- | --- | --- |
| Membership-relevant common stocks (208 ever members + 95 ranked 101-150) | 303 | 100% (R6) | 0 errors in 208 members: 1.43% |
| Other confirmed common stocks | 510 | confirmed errors ≤ 1% of resolved (R9) | 0: 0.59%; 5: 2.05% |
| Confirmed ADRs outside the 47 | 36 | confirmed errors ≤ 3% of resolved: a screen (R10) | 0: 7.98%; 1: 12.51% |
| ETFs outside the 47 | 94 (2 confirmed, 92 single-source) | per case (R11) | n/a |
| Share classes | 13 + every SEC pair | 100% distinguished (R4) | 0 in 13: 20.58% |
| Our unknown types | 21 (18 outside the 47) | per case (R11) | n/a |

**Identity errors** (merged companies or classes, or a security split across a rename) are a FAIL
at any accuracy, never part of a rate.

## 4. Delisting and Form 25

### Form 25 deduplication: 103 records → 97 securities (`form25_class_match.tsv`)

| Security | Records | Why more than one | Effect on dates |
| --- | --- | --- | --- |
| DISCA | 3 | the issuer's Series A, B and C notices are all attached. The Series A notice (exhibit `disca-form25.txt`) is DISCA's own | none: all three filed 2022-04-08 |
| DISCK | 3 | the same three notices. The Series C notice (`disck-form25.txt`) is DISCK's own | none |
| TCO | 2 | two **preferred** notices (Series J and K). **TCO's common-stock notice is not stored** | field 2 not scored (D5) |
| TIF | 2 | an original and an amendment, both "Common Stock" | none: both filed 2021-01-07 |
| 93 others | 1 each | | |

**Total:** 4 securities hold 10 records (6 more than one each), giving 103 records for 97
securities. Within each security every record carries the same filing date, so deduplication
changes no date. Every symbol maps to one security.

**Per security:**

| Field 3 (effective date) | Securities |
| --- | --- |
| **Confirmed by the notice text** | **4**: BBBY 2023-07-20, SIVB 2023-05-12, SPWR 2024-09-30, RSX 2023-01-23 |
| **Calculated only** (filing + 10 calendar days, Rule 12d2-2(d)(1)) | **93**: 32 with the notice read but no date stated, 61 with only the filing index stored |
| Unresolved (notice not located) | 0 |

**Calculated effective dates are never evidence.** No rule, outcome or comparison in revision 4
uses one. RSX shows why: the notice says 2023-01-23, while the calculation gives 2023-01-22, a
Sunday. **D6:** the current test set's text for 125 D cases still uses the withdrawn
filing-to-effective window. It is superseded here and must be replaced in the next test-set version
(section 9).

**Class match (D5).** 93 securities have a notice naming their own class. 4 have only another
class's notice:

| Security | Notice stored | Consequence |
| --- | --- | --- |
| QTS | 7.125% Series A preferred | field 2 not scored. Still FAIL-class: the merger is confirmed by Alpaca and SEC evidence at issuer level |
| TCO | Series J and K preferred | the same |
| PSAC | units | field 2 not scored. **Not a confirmed end:** single source, and the only notice is for the units. FAIL-class → CONDITIONAL-class |
| SGAM | units | the same |

The original records are not changed. This is a reading of them, not a repair.

### The dates kept separate

| Date | Definition | Our reference | Comparison |
| --- | --- | --- | --- |
| **1. Last exchange trading date** | last session with a regular-way trade on a US exchange | the last real trade in the stored consolidated SIP bars | **exact**, for the 115 confirmed ended securities. Earlier than ours: FAIL. Later: must be explained by a confirmed OTC or exchange record, else FAIL. No independent evidence: UNRESOLVED |
| **2. Form 25 filing date** | the date the exchange filed Form 25 | EDGAR, **own-class notice: 93** | **exact**, if the vendor states its field is the filing date |
| **3. Form 25 effective date** | the date the delisting takes effect | **stated in the notice: 4**. 93 calculated, never a reference | **exact for the 4 only.** For the 93 the vendor's value is recorded, not scored, and never used for a FAIL |
| **3a. Suspension date** | the date trading on the exchange was suspended | **stated in 4 notices:** BBBY 2023-05-03, SIVB 2023-03-28, SPWR 2024-08-16, RSX 2023-01-12 | compared exactly **only** if the vendor states a field means suspension. Never compared with fields 1, 2 or 3. Example: SIVB's last trade is 2023-03-09 and its suspension 2023-03-28, so they are different events |
| **4. OTC trading period** | trading after exchange delisting | none stored | UNRESOLVED unless independently confirmed |
| **5. Vendor inactive date** | administrative | none | consistency only, never evidence of a market event |

**No date for one event may be accepted as the date of another**, and a vendor field whose meaning
is undocumented is UNRESOLVED.

## 5. D4: systematic, undocumented price or volume convention differences

**Scope:** R13, the 100 fixed random bars (G; seed 20261129). Close and volume are evaluated
**separately**. The same test applies to any later comparison set of at least 20 differing bars.

### Evidence collected per bar

The vendor's raw, unadjusted regular-session close and volume against our stored SIP bar, same
session. Direction = sign(vendor − ours).

- **Close differs** when |difference| > $0.005 (more than rounding).
- **Volume differs** at any difference in shares.
- **Breach** when the difference exceeds the screen tolerance: 0.5% for close, 2% for volume.

### What counts as systematic (either condition)

**(a) Direction:** at least **20 bars differ**, and the majority direction reaches the exact
two-sided sign test at p < 0.01:

| Bars that differ | 20 | 25 | 30 | 40 | 50 | 60 | 80 | 100 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Minimum in one direction** | 17 | 20 | 23 | 29 | 35 | 41 | 52 | 64 |

**(b) Breaches:** at least **5 bars breach the tolerance in the same direction**. By chance that
has probability about 0.7% if 2% of bars breach in random directions.

**Fewer than 20 differing bars and fewer than 5 same-direction breaches:** "not shown systematic".
That is **not evidence of no convention difference**: 100 bars cannot detect a convention that
touches only a small share of bars. The R5 rebuild still uses every bar's exact value, and each
differing bar is investigated individually (R15).

Magnitude does not matter: a small but consistent difference (for example, odd lots excluded) is
systematic. Its effect on rank depends on the security, which is why R5 decides the membership
consequence.

### What documents a difference

All three are required:
1. a **written vendor definition**: its documentation, or a written answer to package question 8 (prices);
2. which **names the convention** (for example official closing auction price vs last sale; odd
   lots, late or corrected trades included or not; consolidated vs primary-venue volume);
3. and **predicts the observed direction** for the period tested.

When an exchange record or another independent source is available, it is checked too.

### Consequences

| Finding | R13 outcome | Effect on acceptance |
| --- | --- | --- |
| Not shown systematic | no R13 finding | none. Differing bars investigated individually |
| Systematic, **documented**, and the documentation explains the direction | **CONDITIONAL** | recorded. The R5 rebuild uses the vendor's values exactly and traces every member difference. **If the vendor's definition differs from the membership rule's (consolidated, regular-hours, unadjusted), which definition the universe uses is your decision**, not a vendor error |
| Systematic and **undocumented**, or the documentation does not explain the direction | **UNRESOLVED** | **blocks acceptance.** Not reported as a vendor error |
| Independent evidence shows the vendor's value wrong **under its own stated definition** | **CONFIRMED VENDOR ERROR** | FAIL |

## 6. Price and volume: no tolerance for membership

At the 59 decisions the gap between the 100th and 101st median is minimum 0.017%, median 0.469%,
maximum 2.66%. A 0.5% shift in one security could swap them at 32 of 59 decisions; 2% at 57.
**No tolerance applies to membership.** R5 rebuilds every decision with the vendor's raw bars and
our rule. Every member difference is traced to bars or listings, then settled by independent
evidence. Marginal differences that nothing settles leave the decision **UNRESOLVED at that
member**: not a vendor FAIL, not a pass. **Expect several.**

## 7. Complete rule table (R1-R16)

"Error" means a **confirmed vendor error** (independent evidence shows the vendor wrong).
"Unresolved" means no independent evidence settles the disagreement.

| Rule | Purpose | Denominator | Threshold | Confirmed vendor error | Unresolved | Automatic failure |
| --- | --- | --- | --- | --- | --- | --- |
| **R1** | delisted securities present, each date compared only with its own event | present **115**; field 1 **115**; field 2 **93** (own-class notice); field 3 **4** (stated); 3a **4**, only if the vendor has a suspension field | 100% | FAIL | blocks; not an error | confirmed ended security missing; field 1 earlier than ours, or later without confirmed explanation; field 2 differs; field 3 differs for the 4 |
| **R2** | one identity across renames | 102 | 100% | FAIL | blocks | a security split across a rename |
| **R3** | ticker reuse attributed to the right security | 36 | 100% | FAIL | blocks | two securities under one id |
| **R4** | share classes kept separate | 13 + every SEC pair (R16) | 100% | FAIL | blocks | classes merged; an SEC-confirmed class missing |
| **R5** | all 59 decisions rebuilt, every member difference traced | 59 | 100% rebuilt and traced | FAIL (via the rule whose data caused it) | that decision is UNRESOLVED at that member; blocks until resolved or you decide | a decision not rebuilt; a difference not traced |
| **R6** | membership-relevant commons typed common | 303 | 100% | FAIL. If **we** are wrong: a reported correction, not an error | blocks | a confirmed type error |
| **R7** | the 47 large non-commons not typed common | 47 | 0 errors | FAIL | blocks | a confirmed type error |
| **R8** | the 29 plausible non-commons | 29 | investigated individually | via R5 | listed; via R5 | none by itself |
| **R9** | other confirmed commons | 510 | confirmed errors ≤ 1% of **resolved** cases, rounded down (5 if all resolved) | counted | **outside the denominator; blocks acceptance** | above the threshold on confirmed errors |
| **R10** | confirmed ADRs (screen) | 36 | confirmed errors ≤ 3% of resolved, rounded down (1 if all resolved) | counted | **outside the denominator; blocks acceptance** | above the threshold on confirmed errors |
| **R11** | ETFs, preferred, partnership, our unknown types | 94 + 3 + 21 | per case | FAIL only via R7 or R5 (critical direction); otherwise recorded | listed | none by itself |
| **R12** | unadjusted daily OHLCV available | n/a | required | n/a | n/a | absent |
| **R13** | data-definition screen | 100 bars, close and volume separately | 0.5% close, 2% volume, as a screen; systematic test of section 5 | FAIL (wrong under its own definition) | **systematic and undocumented: blocks** | none by itself |
| **R14** | licence | n/a | written permission for business research, a paid product on derived data, retention | n/a | missing terms block | personal-use only, or permission refused |
| **R15** | every disagreement investigated | all | written down | per the rule concerned | per the rule concerned | an uninvestigated disagreement makes the evaluation incomplete |
| **R16** | SEC layer: every 2019-2024 registered common class, and every 2016-2024 Form 25 delisting (own class), present | everything EDGAR yields | 100% | FAIL | blocks (cannot be matched with confidence) | missing |

**Accepted** = no confirmed vendor error in R1-R7, R13 or R16; R9 and R10 within threshold; no
open UNRESOLVED case; every CONDITIONAL written down. **Every unresolved case is listed**, and each
decision you make on one is recorded with its reason.

## 8. Expected counts in the corrected test set (not yet generated)

| | Current test set (`difficult_cases.tsv`, 74543e00…) | Required by revision 4 |
| --- | --- | --- |
| Cases | 686 | 686 |
| FAIL-class | 327 | **325** (PSAC, SGAM reclassified) |
| CONDITIONAL-class | 359 | **361** |
| D FAIL-class | 117 | **115** |
| D-case text | the withdrawn filing-to-effective window (125 cases) | section 4's field rules |
| G sample | seed 20261129, 100 bars, values 12f70457… | **unchanged** (must reproduce exactly) |

## 9. Implementation plan for activation later (nothing here has been done)

**Rule:** no covered file is modified in place. Each change below is a **new, versioned file**.
The old files stay as records.

| Step | New file | Change | Check |
| --- | --- | --- | --- |
| 1 | `ended_securities_audit_v2.py` → `ended_securities_audit_v2.tsv` | count a Form 25 only when it names the security's own class (the rule in `form25_class_match.py`). PSAC and SGAM: "Form 25: another class only" | 153 securities; 115 confirmed-ended basis; QTS and TCO still confirmed by event evidence |
| 2 | `difficult_cases_v2.py` → `difficult_cases_v2.tsv` | read the v2 audit; replace the D-case `pass_if` text with section 4's field rules; same seed and sample size | 686 / 325 / 361; D 115; **G sample values reproduce 12f70457… exactly**; no case text mentions a calculated or window date |
| 3 | `provider_evaluation_plan_v2.md` | point to revision 4 instead of revision 2; H1 says 115; the D row says 115 / 38; counts 325 / 361; question 7 also asks which field, if any, records the **suspension date** (it now lists only the other four events) | the package names exactly one rationale |
| 4 | `verify_package_v2.py` | (a) expected counts 686 / 325 / 361, D 115; (b) read **one** active manifest, named in `research/plans/ACTIVE_RULES`; (c) fail if that manifest's rationale differs from the one the package names; (d) fail if any manifest other than the active one is marked ACTIVE; (e) regenerate `difficult_cases_v2.tsv` byte for byte | all checks OK |
| 5 | `acceptance_rules_r4_frozen.txt` | header "ACTIVE", the approval date and your approval reference; lists: r4 rationale, package v2, test set v2, verifier v2, generator v2 and audit v2 | `sha256sum -c` OK |
| 6 | `research/plans/rules_versions.txt` | ledger: r2 superseded, r3 superseded, r4 active. **The old manifests are left unchanged** | exactly one ACTIVE line |
| 7 | clean run | `verify_package_v2.py`, the protected-data check, the full test suite | all pass, recorded in the commit |

Steps 1-4 can be prepared and reviewed **before** your approval. Steps 5-6 are the activation and
happen **only on your explicit approval**, before any vendor data exists. The vendor report names
the version it was judged by.
