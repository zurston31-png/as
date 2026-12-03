# Acceptance threshold rationale (revision 4.3: preferred candidate; the freeze is NOT active)

**Status.** Research only. No vendor has been contacted, and no vendor data has been requested or
seen. Revision 4.3 is revision 4.2 with R1's outcomes made explicit (D10, section 0). No count,
denominator, test row or test-set file changes. Revisions 2, 3, 4, 4.1 and 4.2, their files and
their manifests are unchanged. **Activation needs your explicit approval** (section 9).

The files this revision governs:
- **package:** `research/plans/provider_evaluation_plan_v4.md`;
- **test set:** `research/results/phase1m/difficult_cases_v3.tsv`, generator `scripts/difficult_cases_v3.py`;
- **audits:** `ended_securities_audit_v3.tsv`; `form25_review_v2.tsv` and `form25_securities_v2.tsv`
  (class evidence levels, unchanged); `form25_notices_v3.tsv` and `form25_securities_v3.tsv`
  (match strength and every date in every notice, `scripts/form25_evidence_v3.py`);
- **D4 test:** `scripts/systematic_test.py`;
- **R1 denominators and reference states:** `r1_denominators_v3.tsv`, `scripts/r1_denominators_v3.py`;
- **verifier:** `scripts/verify_package_v4.py`; archived verification records of 4.1 and 4.2 in
  `research/results/phase1m/verification_records/`;
- **version ledger and pointer:** `research/plans/rules_versions.txt`.

## 0. Changes from revision 4.2

| # | Finding | Change |
| --- | --- | --- |
| **D10** (new) | R1 said "100%" without separating a field that does not apply, a field with no reference of ours, a confirmed mismatch and an unresolved disagreement. Field 1's text gave two outcomes for a later vendor date ("else FAIL" and "No evidence: UNRESOLVED") | Section 4, **R1 outcomes**: five outcomes, each with its effect on acceptance. Missing notice text can never produce VERIFIED. Field 1 "later" is split by whether our stored bars cover the vendor's extra sessions |
| Reconciliation (no defect) | R1's denominators fell from 114/114/92/12/8 to 106/106/84/10/7 | `r1_denominators_v3.py` derives every membership twice (test-set text, and the source audits) and requires agreement. The only securities that differ are the 8 conditional matches, each excluded from every denominator it was in (BETS 5, LK 4, the other six 3). The other 145 are identical in all five fields |
| Verification records | The 4.1 verifier could only check the ledger's current row | Each revision is verified at its own commit with its own verifier, in a separate checkout; the records and the verifier of each revision are named in the ledger |

## 0a. Changes in revision 4.2 (from revision 4.1)

Two audits of the 103 stored Form 25 notices, stored data only (`form25_evidence_v3.py`).

| # | Finding | Change |
| --- | --- | --- |
| **D9** (new) | Of the 78 securities matched by a unique title (level 2), **8** have no stored evidence that their class was the issuer's only one of its type: uniqueness rests only on our universe being complete (GOLD, SE, SNOW, FTCH, LK, BTU, TLN, BETS). In revision 4.1 each was FAIL-class through that notice alone | A level-2 match is **confirmed** only when the issuer's own stored filing, from the notice's year or earlier, lists its Section 12(b) classes and exactly one is of the security's type (70 securities). Otherwise it is **conditional**: recorded, never a confirmation, never a scored date. The 8 become CONDITIONAL |
| Dates (no defect) | Every date in all 103 notices was read, not only pattern hits | No effective or suspension date was missed. 2 stated dates (LK, BETS) and 1 suspension date (BETS) leave scoring because their class match is now conditional |

**Counts that changed, and why** (test set v2 → v3, same 686 cases in the same order):

| | v2 (revision 4.1) | **v3 (measured)** | Why |
| --- | --- | --- | --- |
| D FAIL-class | 114 | **106** | D9: the 8 conditional matches |
| FAIL-class | 371 | **363** | 371 − 8 |
| CONDITIONAL-class | 315 | **323** | 686 − 363 |
| R1 field 2 scored | 92 | **84** | 14 direct + 70 confirmed unique-title |
| R1 field 3 scored | 12 | **10** | LK, BETS conditional |
| R1 field 3a scored | 8 | **7** | BETS conditional |

No other row changes outcome. The 100 sample bars are byte-identical to versions 1 and 2.

## 0b. Changes in revision 4.1 (from revision 4)

| # | Defect or gap | Change |
| --- | --- | --- |
| **D4** (exact) | "p < 0.01" did not fix the method, sidedness, ties or multiple testing | Section 5: an exact two-sided binomial sign test with ties excluded, close and volume tested separately, no multiplicity adjustment (with the reason). One implementation, `systematic_test.py`, with worked examples at 20 and 100 bars |
| **D5** (strengthened) | Form 25 class matching relied partly on file names and type fit | Section 4: four evidence levels. A file name never decides; an ambiguous issuer-level notice stays **UNRESOLVED** |
| **D7** (new) | `form25_review.py` looked for notice documents only in the issuer's EDGAR folder. EDGAR keeps them in the **filer agent's** folder (the exchange's), so 66 notices were wrongly "index only" | `form25_review_v2.py` reads both folders: documents found for **all 103** notices. Effective dates stated in an own-class notice: **12**, not 4 |
| **D8** (new) | The 47 membership-capable non-commons were **CONDITIONAL** rows in the test set, with the old "more than 2% on established types" text, although R7 is zero-tolerance | They are **FAIL-class** rows judged by R7 |
| Package | Question 7 did not ask about a suspension date; section 2 still stated revision 1's thresholds | Package v2: question 7 asks; section 2 points to the R1-R16 table instead of repeating thresholds |
| R10 label | Revision 4 said "36 confirmed ADRs outside the 47" | **36 confirmed ADRs in all**: 14 are also in the 47 (R7 decides those first) and 6 in the 29 |

**Counts that changed, and why** (test set v1 → v2, same 686 cases in the same order):

| | v1 | Revision 4 expected | **v2 (measured)** | Why |
| --- | --- | --- | --- | --- |
| D FAIL-class | 117 | 115 | **114** | PSAC and SGAM (units notice only) and **AABA** (type unknown, so its notice cannot be matched to it without direct evidence) |
| F FAIL-class | 0 | 0 | **47** | D8: R7 |
| FAIL-class | 327 | 325 | **371** | 327 − 3 + 47 |
| CONDITIONAL-class | 359 | 361 | **315** | 686 − 371 |

**FAIL-class** means one confirmed vendor error is a FAIL. **CONDITIONAL-class** means not an
automatic failure: judged by a rate, per case, or with a documented treatment. In both, a
disagreement no independent evidence settles is UNRESOLVED. **These counts describe what each case
tests. They are not a score**: the evaluation judges the evidence in each case, not a pass rate.

**What the checks show:** the test set is reproducible and internally consistent, and the software
passes its tests. **Neither shows that the historical universe is complete or accurate.**

## 1. Principles

1. **The vendor is never the authority on whether the vendor is right.** Disagreements are settled
   only by independent evidence, in this order:
   1. SEC filings (Form 25, 8-K, cover pages);
   2. exchange records;
   3. historical data sourced independently of the vendor.

   Our Alpaca data is independent of the vendor but is **not ground truth**.
2. **Every disagreement is investigated individually** and written down.
3. **Case outcomes:**

   | Outcome | Meaning | A vendor error? |
   | --- | --- | --- |
   | **AGREED** | the vendor matches our record (and the independent evidence, where our record has it) | no |
   | **CONFIRMED VENDOR ERROR** | independent evidence shows the vendor's value is wrong | **yes** |
   | **CORRECTION** | independent evidence shows **our** value is wrong and the vendor's right | no: we report a correction |
   | **CONDITIONAL** | a documented definition difference, only where a rule allows it | no |
   | **UNRESOLVED** | we disagree, and no independent evidence settles it | **no, and never a pass** |

4. **A vendor that cannot be shown wrong has not been shown right.**
5. **Where an error can change the universe, the tolerance is zero.**
6. **A pass on a small sample is a screen, not a proof.** Each threshold states its exact
   one-sided 95% upper bound (Clopper-Pearson).
7. **Passing the test cases validates those cases only.** Completeness comes from the 59 rebuilds
   (R5) and the SEC layer (R16).

## 2. Confirmed vendor errors vs unresolved disagreements (D2)

- **Error rate** (R9, R10) = confirmed vendor errors ÷ resolved cases, where resolved = AGREED +
  CONFIRMED VENDOR ERROR + CORRECTION. Unresolved cases are outside numerator and denominator.
- **Threshold:** confirmed errors at most **1% (R9) or 3% (R10) of resolved cases, rounded down**.
  With all resolved: 5 of 510; 1 of 36.
- **Acceptance** also requires **no open UNRESOLVED case**. Each is resolved by independent
  evidence or decided by you, case by case, in writing.
- **Reports give three counts separately:** agreed (including corrections), confirmed vendor
  errors, unresolved. A sensitivity bound (as if every unresolved case were an error) may be shown,
  labelled hypothetical, **never as a finding**.

| Vendor-level result | When |
| --- | --- |
| **ACCEPTED** | no confirmed error in a zero-tolerance rule; R9 and R10 within threshold; no open UNRESOLVED case; every CONDITIONAL written down |
| **NOT ACCEPTED: FAIL** | a confirmed error in a zero-tolerance rule, or R9/R10 above threshold on confirmed errors. Unresolved cases are listed too |
| **NOT ACCEPTED: UNRESOLVED** | no FAIL, but open UNRESOLVED cases: **"not shown correct", never "failed"** |

**Worked examples (R9, 510 cases):**

| Agreed | Errors | Unresolved | Rate | 95% bound | Limit | Result |
| --- | --- | --- | --- | --- | --- | --- |
| 505 | 5 | 0 | 5/510 | 2.05% | 5 | met |
| 500 | 2 | 8 | 2/502 | 1.25% | 5 | met on errors; **blocked by the 8**. Reported "2 errors, 8 unresolved", not "10 errors" |
| 504 | 6 | 0 | 6/510 | 2.31% | 5 | **FAIL** |
| 396 | 4 | 110 | 4/400 | 2.27% | 4 | met on errors; **blocked by 110** |

## 3. Types, and the 47 membership-critical securities

**All 47 stay in R7 with zero tolerance**, and in the test set they are FAIL-class F rows. The
evidence that each could enter the top 100 is reported in three groups, always with these words:

| Group | Count | Evidence |
| --- | --- | --- |
| **Alpaca-supported candidates** | **47** | stored Alpaca SIP raw bars: median reached the actual 100th member at one or more decisions, all other eligibility conditions met, in at least one window with no known defect or repaired day. **One source, not validation** |
| **Partial independent volume support** | **1: SPY** | IEX exchange volume alone (a lower bound) reaches the 100th member at 21 of 59 decisions; a separate feed from the same distributor |
| **No conclusive independent confirmation** | **46** | QQQ (IEX volume below the line: proves nothing) and 45 with no independent evidence stored |

**The 46, with the decisions at which Alpaca's data shows them capable:**
- **ADRs (18):** ARM 9, ASML 38, AZN 2, BABA 59, BIDU 16, BILI 3, BNTX 6, FUTU 4, JD 30, LI 2,
  LK 2, NIO 34, NVO 1, PDD 46, SE 21, TSM 55, VALE 5, XPEV 3.
- **ETFs (27):** BIL 19, DIA 59, EWJ 5, GLD 59, IBIT 5, JNK 49, MDY 2, NVDL 7, QQQ 59, SDS 3, SH 9,
  SLV 16, SMH 53, SOXL 40, SOXS 25, SOXX 13, SPXL 41, SPXS 10, SPXU 5, SQQQ 57, TNA 25, TQQQ 59,
  TZA 2, UPRO 6, UVXY 23, VXX 27, XOP 34.
- **Unknown type (1):** TVIX 4.

**"Capable of entering" is never stated as independently verified** except for SPY's 21 decisions.
A type error on any of the 47 is a confirmed vendor error only with independent evidence of the
type; otherwise UNRESOLVED. Its membership consequence comes from the R5 rebuild with the vendor's
bars.

**The 29 plausible (R8):** BP, GOTU, JMIA, NTES, PBR, SHEL, TAL, TME, VIPS (ADRs); BOIL, FBTC, FNGU,
IAU, IBB, IGV, IJH, IJR, LABU, NUGT, PSQ, QLD, SDOW, SSO, TMF, UDOW, USO, GBTC (ETFs); CRH, UGAZ
(unknown). Investigated individually; any effect shows in R5.

| Category | n | Rule | 95% bound if passed |
| --- | --- | --- | --- |
| Membership-relevant common stocks | 303 | 100% (R6) | 0 in 208 members: 1.43% |
| Other confirmed common stocks | 510 | errors ≤ 1% of resolved (R9) | 0: 0.59%; 5: 2.05% |
| Confirmed ADRs, **in all** | 36 (14 also in R7, 6 also in R8) | errors ≤ 3% of resolved, a screen (R10) | 0: 7.98%; 1: 12.51% |
| ETFs, preferred, partnership, our unknown types | 94 + 3 + 21 | per case (R11) | n/a |
| Share classes | 13 + every SEC pair | 100% distinguished (R4) | 0 in 13: 20.58% |

## 4. Delisting and Form 25

### Class matching: evidence levels (`form25_review_v2.py`)

| Level | Evidence | Matches the notice to the security? |
| --- | --- | --- |
| **1 direct** | the notice text names the security's ticker, **or** a stored filing of the issuer, dated in the notice's year or earlier, links the notice's class title to the ticker **in cover-page form** (the title, then only spacing, then the ticker: "Series A Common Stock  DISCA") | **yes** |
| **2 unique title** | the class title fits the security's stored type; it is the only fitting title among the issuer's notices; and no other security of that issuer and type in our data was listed at the filing date | **yes**, recorded as title-based |
| **3 unresolved** | the title fits, but several titles or several listed securities could be meant; or our type is unknown, so only level 1 can match | **no: UNRESOLVED** |
| **4 other class** | the title names another kind of security (preferred, units, ...) | **no** |
| (clue) | the ticker appears in the exhibit **file name** | **never decides**; recorded only (30 notices) |

**Match strength (revision 4.2).** Level 1 is confirmed. Level 2 is **confirmed** only when the
issuer's own stored filing, dated in the notice's year or earlier, lists the classes registered
under Section 12(b) and exactly one of them is of the security's type; otherwise it is
**conditional** and confirms nothing. Only a confirmed match counts.

Effective and suspension dates count **only from a confirmed own-class notice**. The "notice's year or earlier" rule
for level 1 exists because a later cover page can describe a re-listed security under the same ticker (OAS).

### Result: 103 notices → 97 securities

| Per security | Count | Securities |
| --- | --- | --- |
| **Own class, level 1** | **14** | AAIC, APHA, DISCA, DISCK, MYOK, OAS, PFPT, SPWR, STI, VMW, ZNGA (issuer cover page); PPD, RSX, XL (ticker in notice) |
| **Own class, level 2, confirmed** | **70** | the issuer's stored 12(b) class list shows one class of the type: 69 under our ticker; IIVI listed as IIVIP (our type preferred) |
| **Own class, level 2, conditional** | **8** | GOLD, SE, SNOW, FTCH, LK, BTU, TLN, BETS: no 12(b) list stored; uniqueness rests on our universe. **Not a confirmation** |
| **Another class only** | **4** | QTS, TCO (preferred); PSAC, SGAM (units) |
| **UNRESOLVED** | **1** | AABA (our type unknown; no direct evidence) |

**Deduplication:** DISCA and DISCK each carry all three Discovery series notices; Discovery's 2019
cover page links Series A to DISCA and Series C to DISCK, and the sibling notices stay level 3. TCO
carries two preferred notices; TIF an original and an amendment. Every symbol maps to one security,
and no security's matched notices differ in filing date.

| Date field | Securities with an independent reference |
| --- | --- |
| **Effective date stated in a confirmed own-class notice** | **10**: BBBY 2023-07-20, OAS 2020-11-06, SIVB 2023-05-12, SPWR 2024-09-30, MMAT 2024-09-30, BBIG 2023-10-23, ALF 2022-11-07, CLVS 2023-01-09, RSX 2023-01-23, RIDE 2023-08-07 |
| Effective date stated, class match **conditional** (recorded, not scored) | 2: LK 2020-07-13, BETS 2024-05-06 |
| Effective date **calculated only** (never evidence) | 80: the stored notice states no date (43); the exhibit is listed but not stored, so a stated date cannot be ruled out (37) |
| **Suspension date stated, confirmed match** | **7**: BBBY 2023-05-03, SIVB 2023-03-28, SPWR 2024-08-16, MMAT 2024-08-21, BBIG 2023-07-28, RSX 2023-01-12, RIDE 2023-07-07 (BETS 2024-03-07: conditional, not scored) |

**Every date in every notice (revision 4.2 audit).** All 103 notices were read in full, every date
expression classified by the words before it. Each notice's XML form holds only its signature date.
Exhibits: **12** have a body stored, and every effective and suspension date in them was already
extracted (0 missed; the other dates are letter dates, "determination became final" dates, earlier
letters and hearings, none an effective date); **50** are stored but state nothing beyond their
label; **41** are listed in the index but not stored (NYSE rule-provision notices), so a stated date
cannot be ruled out without new SEC requests, which are not authorised. Each stated date comes from
a notice whose class title is the security's own class.

**Calculated dates are wrong in 6 of the 12 cases where the notice states the date** (BBIG, LK,
ALF, CLVS, RSX, BETS: the filing + 10 days fell on a weekend). That settles it: no rule, case or
outcome uses a calculated date.

**Observation, not a change:** PSAC and SGAM end on the session before FFIE and RDBX begin, under
the same CIKs. They may be SPAC renames that our data split into two ids. A vendor with one id
across either change could be right (a CORRECTION, not a vendor error). Their test rows are
CONDITIONAL, so this cannot produce a false FAIL.

### The date fields, each compared only with its own event

| # | Field | Our independent reference | Comparison |
| --- | --- | --- | --- |
| **1** | **Last exchange trading date** | last real trade in the stored SIP bars | **exact** for the 106 confirmed ended securities (vendor's stated date, or its last daily bar if it states none). Earlier: CONFIRMED MISMATCH. Later: CONFIRMED MISMATCH when our stored bars cover the extra sessions and show no trade and no confirmed exchange record explains it; UNRESOLVED when our stored bars do not cover them; a confirmed OTC record makes it a mislabelled field (the OTC period is field 4) |
| **2** | **Form 25 filing date** | EDGAR filing index (stored for all 103 notices; it does not depend on the exhibit text), **confirmed own-class notice: 84** (8 conditional: recorded, not scored) | **exact**, if the vendor states its field is the filing date |
| **3** | **Form 25 effective date** | **stated in a confirmed own-class notice: 10**; 2 stated with a conditional match; 80 calculated, never a reference | **exact for the 10 only**; otherwise recorded, not scored |
| **3a** | **Exchange suspension date** | **stated, confirmed match: 7** | exact **only** if the vendor has a suspension field; never compared with 1, 2 or 3 |
| **4** | **OTC trading period** | none stored | UNRESOLVED unless independently confirmed |
| **5** | **Vendor inactive date** | none | consistency only, never evidence of a market event |

### R1 outcomes (revision 4.3)

Each (security, field) pair gets exactly one outcome. Our side is fixed before any vendor data is
seen, in `r1_denominators_v3.tsv` (one row per ended security; `VERIFIABLE`, `UNCONFIRMED`,
`UNAVAILABLE` or `NOT APPLICABLE` per field).

| Outcome | When | Effect on acceptance |
| --- | --- | --- |
| **NOT APPLICABLE** | the event does not exist for the security (9 "not a disappearance"), or the vendor has no such field (field 3a; fields 2 and 3 when the vendor states it carries no Form 25 dates) | none; listed |
| **VERIFIED** | the vendor equals an **independent reference** (a `VERIFIABLE` field: 106 / 106 / 84 / 10 / 7) | counts as agreement |
| **UNAVAILABLE** | we hold no reference for the field: no own-class Form 25 stored (47), another class only (4), class match unresolved (1) or conditional (8), the stored notice states no date, the notice text is **not stored**, or only a calculated date exists. Also: the vendor agrees with an `UNCONFIRMED` record of ours | recorded, **never VERIFIED**, never a vendor error; **does not block**; every one listed with its reason |
| **CONFIRMED MISMATCH** | the vendor differs from an independent reference, and investigation does not show our reference wrong | a **confirmed vendor error**: R1 is zero-tolerance, so **NOT ACCEPTED: FAIL**. If the evidence shows ours wrong, the case is a CORRECTION (section 2), not an error |
| **UNRESOLVED** | the vendor differs from our record and no independent evidence settles it: a disagreement with an `UNCONFIRMED` field (38 ended securities whose end rests on one source or none); a vendor date field whose meaning is undocumented; field 1 later where our bars do not cover the extra sessions | **blocks acceptance** (NOT ACCEPTED: UNRESOLVED) **without** being counted or reported as a vendor error |

Missing notice text never counts as evidence: a field whose notice is listed but not stored is
`UNAVAILABLE`, even if the vendor's date equals our calculated date. "100%" in R1 means: no
CONFIRMED MISMATCH among the `VERIFIABLE` fields, and no open UNRESOLVED case.

**Notices and securities** (the two levels differ: some securities carry several notices):

| Notice level (103) | Count | Security level (97 with a notice) | Count |
| --- | --- | --- | --- |
| exhibit body stored (each states its effective date) | 12 | effective date stated, confirmed match | 10 |
| | | effective date stated, conditional match (LK, BETS) | 2 |
| exhibit stored, states nothing | 50 | stored notice states no date (42 confirmed + 1 conditional) | 43 |
| exhibit listed, **not stored** | 41 | exhibit not stored (32 confirmed + 5 conditional) | 37 |
| | | no matched notice (another class 4, unresolved 1) | 5 |

The same six fields, with the same numbers and names, appear in package v4 (sections 4 and 8,
question 7) and in the test set's D rows. The D rows cite fields 1, 2, 3 and 3a, the fields with a
stored reference. Fields 4 and 5 have no reference in our data, so no row can score them. A vendor
field whose meaning is undocumented is UNRESOLVED.

## 5. D4: systematic price or volume convention differences (exact test)

**Implementation:** `research/results/phase1m/scripts/systematic_test.py`. The evaluation uses this
code; nothing else may stand in for it.

| Element | Specification |
| --- | --- |
| Data | R13's 100 fixed random bars (seed 20261129): the vendor's raw, unadjusted regular-session close and volume against our stored SIP bar for the same session |
| Separate tests | **close and volume are tested separately**, each on its own |
| Difference | d = vendor − ours |
| **Ties** | close: \|d\| ≤ $0.005 (rounding); volume: d = 0. **Excluded** from n. A bar missing on either side is excluded and investigated on its own (R12, R15) |
| **(a) Direction test** | **exact binomial sign test**, H0: P(d > 0) = ½. **Two-sided**, because no direction is assumed in advance: p = min(1, 2 · P(X ≥ k)), with k the larger of the up and down counts and n = up + down. **Applied only when n ≥ 20.** Systematic when **p < 0.01** |
| **(b) Materiality** | **at least 5 bars beyond the screen tolerance in the same direction** (\|d\| / ours > 0.5% for close, > 2% for volume). A count rule, not a significance test: by chance about 0.7% if 2% of bars breach in random directions, about 21% if 5% do. A 5% breach rate is material in itself |
| Systematic | (a) **or** (b), for close or for volume |
| **Multiple testing** | Four triggers (two direction tests, two breach rules). **No adjustment is applied, deliberately.** Bonferroni bounds the chance of a false direction trigger at 2% for the pair of tests, and the breach rule's chance rate is stated above. A trigger never produces a FAIL: it only requires documentation. A missed convention could bias the universe, so sensitivity is preferred |
| Below the minimum | n < 20 and fewer than 5 same-direction breaches: "not shown systematic", **not** evidence that no convention differs. Each differing bar is investigated (R15); R5 uses every bar's exact value |

**Reproducible examples** (run `systematic_test.py`; the verifier checks them):

| Up | Down | Ties | n | Two-sided p | Result |
| --- | --- | --- | --- | --- | --- |
| 17 | 3 | 80 | 20 | 0.0026 | **systematic** (a) |
| 16 | 4 | 80 | 20 | 0.0118 | not shown systematic |
| 64 | 36 | 0 | 100 | 0.0066 | **systematic** (a) |
| 63 | 37 | 0 | 100 | 0.0120 | not shown systematic |
| 23 | 7 | 70 | 30 | 0.0052 | **systematic** (a) |
| 10 | 0 | 90 | 10 | (not tested: n < 20) | not shown systematic; the 10 bars are investigated |
| 52 (5 breaches) | 48 | 0 | 100 | 0.76 | **systematic** (b) |

**Minimum one-direction count for p < 0.01:** n = 20: 17; 25: 20; 30: 23; 40: 29; 50: 35;
60: 41; 80: 52; 100: 64.

**Documented** = a written vendor definition (documentation, or an answer to package question 8)
that names the convention and predicts the observed direction for the period tested.

| Finding | R13 outcome | Acceptance |
| --- | --- | --- |
| Not shown systematic | none | differing bars investigated individually |
| Systematic, documented, direction explained | **CONDITIONAL** | recorded; R5 uses the vendor's exact values. If the vendor's definition differs from the membership rule's, **which to use is your decision**, not a vendor error |
| Systematic, undocumented or unexplained | **UNRESOLVED** | **blocks**; not a vendor error |
| Wrong under the vendor's own stated definition, shown independently | **CONFIRMED VENDOR ERROR** | FAIL |

## 6. Price and volume: no tolerance for membership

The gap between the 100th and 101st median is minimum 0.017%, median 0.469%, maximum 2.66%. A 0.5%
shift could swap them at 32 of 59 decisions; 2% at 57. **No tolerance applies to membership.** R5
rebuilds every decision with the vendor's raw bars and our rule, and traces every member
difference. A marginal difference nothing settles leaves the decision **UNRESOLVED at that
member**. Expect several.

## 7. Complete rule table (R1-R16)

"Error" = confirmed vendor error. "Unresolved" = no independent evidence settles it. "Test-set
rows" = rows of `difficult_cases_v3.tsv` whose `rule` column names the rule.

| Rule | Purpose | Denominator | Threshold | Confirmed vendor error | Unresolved | Automatic failure | Test-set rows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **R1** | delisted securities present; each date compared with its own event | present **106**; field 1 **106**; field 2 **84**; field 3 **10**; field 3a **7** (only with a vendor suspension field). Outside these: NOT APPLICABLE or UNAVAILABLE (section 4, R1 outcomes) | 100%: no CONFIRMED MISMATCH among the denominators | CONFIRMED MISMATCH: FAIL | UNRESOLVED: blocks; not an error. UNAVAILABLE and NOT APPLICABLE: listed, never VERIFIED, do not block | confirmed ended security missing; field 1 earlier, or later without confirmed explanation; field 2 differs; field 3 differs for the 10; field 3a differs for the 7 | D: 153 (106 FAIL-class) |
| **R2** | one identity across renames | 102 (+ YNDX/NBIS) | 100% | FAIL | blocks | a security split across a rename | B 102, E 1 |
| **R3** | ticker reuse attributed correctly | 36 | 100% | FAIL | blocks | two securities under one id | C 36 |
| **R4** | share classes separate | 13 + every SEC pair | 100% | FAIL | blocks | classes merged; an SEC-confirmed class missing | A 44 (6 also R16) |
| **R5** | all 59 decisions rebuilt, every difference traced | 59 | 100% rebuilt and traced | FAIL (via the rule whose data caused it) | that member UNRESOLVED; blocks | not rebuilt; a difference not traced | H 59, I 4, G 7 defect bars |
| **R6** | membership-relevant commons typed common | 303 | 100% | FAIL; if we are wrong, a CORRECTION | blocks | a confirmed type error | none (judged on the vendor's full data) |
| **R7** | the 47 not typed common | 47 | 0 errors | FAIL | blocks | a confirmed type error | F 47 (FAIL-class) |
| **R8** | the 29 plausible | 29 | individually | via R5 | listed; via R5 | none by itself | F 29 |
| **R9** | other confirmed commons | 510 | errors ≤ 1% of resolved, rounded down | counted | outside the denominator; **blocks** | above threshold on confirmed errors | none (full data) |
| **R10** | confirmed ADRs (screen) | 36 in all | errors ≤ 3% of resolved, rounded down | counted | outside the denominator; **blocks** | above threshold on confirmed errors | F 16 (the other 20 under R7 or R8, still counted here) |
| **R11** | ETFs, preferred, partnership, our unknowns | 94 + 3 + 21 (outside R7, R8, R10) | per case | FAIL only via R7 or R5 | listed | none by itself | F 88 |
| **R12** | unadjusted daily OHLCV available | n/a | required | n/a | n/a | absent | (G rows: "no unadjusted data at all is FAIL") |
| **R13** | data-definition screen | 100 bars, close and volume separately | 0.5% / 2% screen; section 5's exact test | FAIL (wrong under its own definition) | **systematic and undocumented: blocks** | none by itself | G 100 |
| **R14** | licence | n/a | written permission: business research, paid product on derived data, retention | n/a | missing terms block | personal use only, or refused | none |
| **R15** | every disagreement investigated | all | written down | per the rule concerned | per the rule concerned | an uninvestigated disagreement makes the evaluation incomplete | all |
| **R16** | SEC layer: every 2019-2024 registered common class and every 2016-2024 own-class Form 25 present | everything EDGAR yields | 100% | FAIL | blocks (no confident match) | missing | A 6 (with R4) |

**Accepted** = no confirmed vendor error in R1-R7, R13 or R16; R9 and R10 within threshold; no
open UNRESOLVED case; every CONDITIONAL written down. Every unresolved case is listed with its
decision and reason.

## 8. Still unresolved or unverified (visible)

- The 47's capability rests on Alpaca alone, except SPY's partial support.
- 8 Form 25 matches rest on a unique title within our universe only (GOLD, SE, SNOW, FTCH, LK, BTU,
  TLN, BETS): CONDITIONAL, never scored. The other 70 unique-title matches are confirmed by the
  issuer's 12(b) list; a list can omit a class registered later in the same year.
- 41 notice exhibits are listed but not stored; a date they state cannot be ruled out.
- AABA's Form 25 class match is UNRESOLVED.
- PSAC/FFIE and SGAM/RDBX may be renames split across two ids in our data (section 4).
- 80 effective dates are calculated only, and carry no weight.
- The level-1 date rule uses the accession year, so a same-year filing after the notice still
  counts.

## 9. Activation (not done; needs your explicit approval)

The new files exist (list above). The manifest `research/plans/acceptance_rules_r4_3.sha256` lists
them. `rules_versions.txt` is the ledger and the single pointer: exactly one row is current, today
"preferred candidate (NOT ACTIVE)". `verify_package_v4.py` checks the pointer, every checksum, the
package-rationale link, the test set and generator, the rule references, and that changing any
covered file makes it fail.

**Verification records.** Each revision is verified by its own verifier against its own archived
files: `scripts/verify_archived.sh` checks out the revision's commit in a separate scratch checkout
(stored data linked read-only by path), runs that commit's verifier there, and writes the output
with the commit, the verifier's checksum and the exit code to
`research/results/phase1m/verification_records/revision_<n>.txt`. The ledger names each
revision's verifier and record. An old verifier is never run against the current files.

**To activate, on your approval only, before any vendor data exists:**
1. In `rules_versions.txt`, change revision 4.3's status from "preferred candidate (NOT ACTIVE)" to
   "ACTIVE", with the date and your approval reference. No other row and no manifest changes.
2. Run `verify_package_v4.py`: it must pass, and it then reports the rules as ACTIVE.
3. Commit. From then on, a covered file is never modified in place: a change is a new version made
   before any vendor result is seen, and the vendor report names the version it was judged by.
