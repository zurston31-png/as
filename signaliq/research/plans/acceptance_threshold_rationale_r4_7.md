# Acceptance threshold rationale (revision 4.7: final candidate; the freeze is NOT active)

**Status.** Research only. No vendor has been contacted, and no vendor data has been requested or
seen. **Revision 4.7 is revision 4.6 with its verifier corrected** (section 0): the acceptance
criteria are word for word those of 4.6, apart from the names of the files that carry them.
Revision 4.6 was revision 4.5 with three text-only additions to section 7c (section 0a):
disclosure of rejected optional fields, no false validation claims, and core requirements that a
vendor cannot relabel. The 686 cases, the 304 / 382 classes, every threshold and every evidence
level are those of 4.5. Revision 4.5 was revision 4.4 after a final evidence-consistency audit of R1-R16 (section 0b):
**one evidence standard for every rule** (section 1, principle 8), and **core requirements
separated from optional vendor capabilities** (section 7c). **No numerical threshold changes.** One
treatment change (D17) was approved in principle by you on 2026-12-03, with the conditions added in 4.6. Revisions 2 to 4.6, their files and their
manifests are unchanged. **Activation needs your explicit approval** (section 9).

The files this revision governs:
- **package:** `research/plans/provider_evaluation_plan_v8.md`;
- **test set:** `research/results/phase1m/difficult_cases_v5.tsv`, built from `difficult_cases_v4.tsv`
  (generator `scripts/difficult_cases_v4.py`, unchanged) by `scripts/evidence_audit_v5.py`, which
  also writes the per-row **evidence audit** `evidence_audit_v5.tsv`;
- **audits:** `ended_securities_audit_v3.tsv`; `form25_review_v2.tsv` and `form25_securities_v2.tsv`
  (class evidence levels, unchanged); `form25_notices_v3.tsv` and `form25_securities_v3.tsv`
  (match strength and every date in every notice, `scripts/form25_evidence_v3.py`);
- **D4 test:** `scripts/systematic_test.py`;
- **R1 denominators:** `r1_denominators_v3.tsv`, `scripts/r1_denominators_v3.py`; **R1 outcomes per
  field:** `r1_outcomes_v4.tsv`, `scripts/r1_outcomes_v4.py` (unchanged);
- **verifier:** `scripts/verify_package_v8.py`; archived verification records of each revision in
  `research/results/phase1m/verification_records/`;
- **version ledger and pointer:** `research/plans/rules_versions.txt`.

## 0. Changes from revision 4.6 (verifier only)

Activating 4.6 (on your approval of 2026-12-03) was stopped before any commit: with 4.6 marked
ACTIVE, verifier v7 passed 71 of 72 checks. Its self-test "no current row is caught" built the
broken ledger by replacing the text `| preferred candidate (NOT ACTIVE) |`, which no longer exists
once the row is ACTIVE; the replacement did nothing and the self-test reported a miss. The same
line is in verifiers v5, v6 and v7. The verifier is covered by 4.6's manifest, so it could not be
edited in place.

| # | Finding | Change |
| --- | --- | --- |
| **V1** | A self-test assumed the current row's status was "preferred candidate (NOT ACTIVE)" | Verifier v8 sets the current row to "superseded" whatever its status is |
| **V2** (audit of every self-test) | No self-test checked that its tampering actually changed the file: a tamper that matches nothing passes silently. Only V1 depended on the status; the other self-tests do not | Every tamper in v8 asserts that it changed the file, and the whole tamper suite runs twice on the scratch copy: with the current row as "preferred candidate (NOT ACTIVE)" and as "ACTIVE" |

**Unchanged from 4.6:** the criteria text (sections 1 to 8), the test set `difficult_cases_v5.tsv`
(686 cases, 304 FAIL-class / 382 CONDITIONAL-class), `evidence_audit_v5.tsv` (every evidence
level), every threshold, and every other file of the 4.6 manifest (checked by verifier v8).

## 0a. Changes in revision 4.6 (from revision 4.5: text only)

You approved D17 in principle with conditions. Three of them were not written in 4.5; 4.6 adds
them to section 7c and to package v7, and verifier v7 checks each one.

| # | Addition | Where |
| --- | --- | --- |
| **T1** | Disclosure: every vendor evaluation report names each REJECTED optional field and states that it failed validation | section 7c, rule 1; package v7 section 1 |
| **T2** | No false validation claims: SignalIQ never calls a REJECTED field verified, reliable or validated; vendor marketing claims do not override SignalIQ's evidence | section 7c, rule 2; package v7 section 1 |
| **T3** | Core requirements cannot be relabelled: the core capabilities are set by these criteria, not by how a vendor categorises or labels its features | section 7c, rule 3; package v7 section 1 |

**Unchanged from 4.5:** the test set `difficult_cases_v5.tsv` (686 cases, 304 FAIL-class / 382
CONDITIONAL-class), `evidence_audit_v5.tsv` (every evidence level), every threshold, the five
outcomes and the core and optional lists. Errors in core capabilities follow the existing failure
rules.

## 0b. Changes in revision 4.5 (from revision 4.4: final evidence-consistency audit)

The audit asked, for every row of the test set and every rule without rows: what is our reference
resting on, and could a vendor's mere agreement with it count as a pass? Results per row are in
`evidence_audit_v5.tsv`; per rule in section 7a.

| # | Finding | Change |
| --- | --- | --- |
| **D12** | R2: 17 of the 102 rename rows rest on Alpaca's corporate-action link alone, yet were FAIL-class, so agreement counted as a pass without independent support. In 8 of them SEC shows **a different registrant under each symbol** (ECA→OVV, WRK→SW, BFT→PSFE, SPAQ→ALLG, KCAC→WBX, TKAT→MI, BSAQ→VFS, JMAC→APLM): a vendor keeping two ids would have been a **false FAIL** | The 85 with the same CIK under both symbols stay FAIL-class. The 8 new-registrant cases take the existing E001 (YNDX/NBIS) treatment: one id or two ids, both recorded, NOT APPLICABLE as pass or fail (reported). The other 9 (4 when-issued tickers, FVAC→MP, 4 funds with no SEC filings): agreement UNAVAILABLE, a split UNRESOLVED; both block |
| **D13** | R3: 8 of 36 ticker-reuse rows involve a security with no stored SEC identity (the META fund 856, and 878, 899) or one issuer's two securities whose types are not both established (II-VI common 953 / preferred 1040) | Those 8: agreement UNAVAILABLE, a merge UNRESOLVED; both block. The 28 separated by distinct CIKs stay FAIL-class |
| **D14** | R4: 2 of the 7 pairs (FOX/FOXA, NWS/NWSA) have no stored SEC record of both classes, only Alpaca bars or Wikidata | Those 2: agreement UNAVAILABLE, a merge or a missing class UNRESOLVED; both block. 5 pairs and the 6 SEC-confirmed classes stay FAIL-class. R4 gates on separation and presence; a type or listing date we hold no established reference for is recorded as UNAVAILABLE (reported) |
| **D15** | R7: 32 of the 47 rest on one type source (27 funds, mostly OpenFIGI alone; 4 ADRs; TVIX none). A FAIL already needed independent evidence, but agreement ("not typed common") counted as a pass | The 15 established (two sources, or an SEC cover page) stay FAIL-class. The 32: agreement UNAVAILABLE, "typed common" UNRESOLVED; both block (R7 is core) |
| **D16** | R5: the 7 defect bars and the 4 uncertain decisions could be "settled" by the vendor's own full-day record: the vendor used as the authority on its own data | The vendor's record alone leaves that member UNRESOLVED; it is settled only by a second independent record agreeing with it. Agreement with a known defect is UNAVAILABLE, never VERIFIED |
| **D17** | Core vs optional: a vendor offering optional field 3 got 132 UNAVAILABLE outcomes that blocked acceptance, while a vendor without the field got NOT APPLICABLE. **Offering more information made a vendor look worse** | R1 fields 2, 3, 3a and 4 are **optional**: each gets a per-field verdict (ESTABLISHED / NOT ESTABLISHED / REJECTED), reported separately, never blocking or failing the vendor. **Treatment change, flagged for your decision:** in 4.4 a confirmed mismatch in field 2, 3 or 3a was a vendor FAIL; in 4.5 it **rejects that field** (SignalIQ must not use it) and is reported. Presence and field 1 stay core: UNAVAILABLE and UNRESOLVED there still block |
| R12, R14 | R12 had no outcome for missing evidence; R14 used other labels | R12: VERIFIED only when the delivered bars match our unadjusted SIP bars in the R13 sample; a documentation claim alone is UNAVAILABLE. R14 uses the same five outcomes (section 7b) |
| Test set v5 | | `difficult_cases_v5.tsv` = v4 with the text of 219 rows rewritten (A 7, B 17, C 8, D 144, F 32, G 7, I 4). Classes 363 / 323 → **304 FAIL-class / 382 CONDITIONAL-class** (B −17, C −8, A −2, F −32). No row added or removed |

**No threshold changed.** R1-R5 and R16 100%; R7 0 errors; R9 ≤ 1% (5 of 510); R10 ≤ 3% (1 of 36);
R13 0.5% close / 2% volume screen plus the exact test; R12 and R14 as before. The rows that move to
CONDITIONAL-class are rows where our own evidence could never prove a vendor wrong; the thresholds
apply unchanged to the established rows.

**Consequence, stated plainly:** on stored evidence **no vendor can reach ACCEPTED** (as in 4.4).
Even a vendor agreeing with every row leaves **93 core cases open**: R1 38, R2 9, R3 8, R4 2, R5 4
(rows I), R7 32. The best possible result is NOT ACCEPTED: EVIDENCE INCOMPLETE. Closing them needs
independent evidence (new data requests, not authorised) or your written decision, case by case.

## 0c. Changes in revision 4.4 (from revision 4.3)

| # | Finding | Change |
| --- | --- | --- |
| **D11** (new) | UNAVAILABLE did not block: a vendor date we could not check (for example, because the notice text is not stored) left R1 passable. "No errors found" and "shown correct" were the same result | **UNAVAILABLE blocks final acceptance**, like UNRESOLVED, and is never VERIFIED or an error. New vendor-level result **NOT ACCEPTED: EVIDENCE INCOMPLETE** (no error, no conflict, but evidence missing): preliminary results may be reported under it, never as acceptance. A genuinely optional field the vendor does not offer is **NOT APPLICABLE**, never UNAVAILABLE. Agreement with a record of ours that is not independently established (38 ended securities; 8 conditional Form 25 matches) is UNAVAILABLE |
| Test set v4 | D rows said "recorded, not scored", which read as harmless | Each D row states each field's possible outcomes. Classes unchanged: 363 FAIL-class / 323 CONDITIONAL-class; only the D rows' PASS text (and the sample file's name in the G rows) changes |
| R1-R16 | The rule table referred back to earlier revisions for parts of its treatment | Section 7 is one consolidated table: every rule's denominator, threshold, and treatment of a confirmed error, of UNRESOLVED, of missing evidence and of NOT APPLICABLE |

**Consequence, stated plainly:** on the evidence stored today **no vendor can reach ACCEPTED.** The
38 ended securities whose end rests on one source or none block R1 whatever the vendor shows
(agreement UNAVAILABLE, a difference UNRESOLVED), and so does any optional date field offered
beyond our 84 / 10 / 7 independent references. The best possible result now is NOT ACCEPTED:
EVIDENCE INCOMPLETE, with its counts. Reaching ACCEPTED needs independent evidence for those
cases, which needs new data requests (not authorised) or a decision by you, case by case, in writing.

## 0d. Changes in revision 4.3 (from revision 4.2)

| # | Finding | Change |
| --- | --- | --- |
| **D10** (new) | R1 said "100%" without separating a field that does not apply, a field with no reference of ours, a confirmed mismatch and an unresolved disagreement. Field 1's text gave two outcomes for a later vendor date ("else FAIL" and "No evidence: UNRESOLVED") | Section 4, **R1 outcomes**: five outcomes, each with its effect on acceptance. Missing notice text can never produce VERIFIED. Field 1 "later" is split by whether our stored bars cover the vendor's extra sessions |
| Reconciliation (no defect) | R1's denominators fell from 114/114/92/12/8 to 106/106/84/10/7 | `r1_denominators_v3.py` derives every membership twice (test-set text, and the source audits) and requires agreement. The only securities that differ are the 8 conditional matches, each excluded from every denominator it was in (BETS 5, LK 4, the other six 3). The other 145 are identical in all five fields |
| Verification records | The 4.1 verifier could only check the ledger's current row | Each revision is verified at its own commit with its own verifier, in a separate checkout; the records and the verifier of each revision are named in the ledger |

## 0e. Changes in revision 4.2 (from revision 4.1)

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

## 0f. Changes in revision 4.1 (from revision 4)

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
8. **One evidence standard for every rule (revision 4.5).** Our reference for a case is
   **ESTABLISHED** when it rests on a primary record (an SEC filing or SEC list; the SIP consolidated
   tape outside known defect bars; the vendor's own written licence, for its own terms) or on two
   independent sources (a type stored as `confirmed`). The vendor under test is never one of them.

   | Our evidence | Vendor agrees | Vendor differs |
   | --- | --- | --- |
   | ESTABLISHED | VERIFIED | CONFIRMED MISMATCH (or CORRECTION, if it shows us wrong) |
   | one source, or none | UNAVAILABLE | UNRESOLVED |
   | our own sources conflict | UNRESOLVED | UNRESOLVED |
   | facts established, two treatments defensible (E001 and D12) | recorded: NOT APPLICABLE as pass or fail | recorded |
   | the check does not apply (no such event; an optional field not offered) | NOT APPLICABLE | NOT APPLICABLE |

   UNAVAILABLE and UNRESOLVED **block** in a core check and make an optional field NOT ESTABLISHED
   (section 7c). **Assumption, stated:** the SIP consolidated tape as relayed by Alpaca is treated
   as a primary record outside known defect bars; OpenFIGI and Wikidata count as two independent
   sources only where the stored type status says `confirmed`.

## 2. Confirmed vendor errors vs unresolved disagreements (D2)

- **Error rate** (R9, R10) = confirmed vendor errors ÷ resolved cases, where resolved = AGREED +
  CONFIRMED VENDOR ERROR + CORRECTION. Unresolved cases are outside numerator and denominator.
- **Threshold:** confirmed errors at most **1% (R9) or 3% (R10) of resolved cases, rounded down**.
  With all resolved: 5 of 510; 1 of 36.
- **Acceptance** also requires **no open UNRESOLVED case and no open UNAVAILABLE outcome in a core
  check** (revision 4.4; "core" since 4.5, section 7c). Each is resolved by independent evidence or decided by you, case by case, in
  writing.
- **Reports give four counts separately:** agreed or verified (including corrections), confirmed
  vendor errors, unresolved, unavailable. A sensitivity bound (as if every unresolved case were an error) may be shown,
  labelled hypothetical, **never as a finding**.

| Vendor-level result | When |
| --- | --- |
| **ACCEPTED** | no confirmed error in a core zero-tolerance check; R9 and R10 within threshold; no open UNRESOLVED case and **no open UNAVAILABLE outcome in a core check**; every CONDITIONAL written down: **shown correct**. Optional fields are reported with their own verdicts and never change this result (section 7c) |
| **NOT ACCEPTED: FAIL** | a confirmed error in a zero-tolerance rule, or R9/R10 above threshold on confirmed errors. Unresolved and unavailable cases are listed too |
| **NOT ACCEPTED: UNRESOLVED** | no FAIL, but open UNRESOLVED cases: **"not shown correct", never "failed"** |
| **NOT ACCEPTED: EVIDENCE INCOMPLETE** | no FAIL and no UNRESOLVED case, but open UNAVAILABLE outcomes: **"no errors found in what could be checked; not shown correct"**. A preliminary result, never acceptance |

The results are checked in this order: FAIL, then UNRESOLVED, then EVIDENCE INCOMPLETE, then ACCEPTED.

**Worked examples (R9, 510 cases):**

| Agreed | Errors | Unresolved | Rate | 95% bound | Limit | Result |
| --- | --- | --- | --- | --- | --- | --- |
| 505 | 5 | 0 | 5/510 | 2.05% | 5 | met |
| 500 | 2 | 8 | 2/502 | 1.25% | 5 | met on errors; **blocked by the 8**. Reported "2 errors, 8 unresolved", not "10 errors" |
| 504 | 6 | 0 | 6/510 | 2.31% | 5 | **FAIL** |
| 396 | 4 | 110 | 4/400 | 2.27% | 4 | met on errors; **blocked by 110** |

## 3. Types, and the 47 membership-critical securities

**All 47 stay in R7 with zero tolerance.** Since 4.5 (D15), 15 whose type is established are
FAIL-class F rows; 32 whose type rests on one source or none are CONDITIONAL-class (agreement
UNAVAILABLE, "typed common" UNRESOLVED; both block). The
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
| Effective date stated, class match **conditional** (not an independent reference) | 2: LK 2020-07-13, BETS 2024-05-06 |
| Effective date **calculated only** (never evidence) | 80: the stored notice states no date (43); the exhibit is listed but not stored, so a stated date cannot be ruled out (37) |
| **Suspension date stated, confirmed match** | **7**: BBBY 2023-05-03, SIVB 2023-03-28, SPWR 2024-08-16, MMAT 2024-08-21, BBIG 2023-07-28, RSX 2023-01-12, RIDE 2023-07-07 (BETS 2024-03-07: conditional, not an independent reference) |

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
| **2** | **Form 25 filing date** | EDGAR filing index (stored for all 103 notices; it does not depend on the exhibit text), **confirmed own-class notice: 84** (8 conditional: not an independent reference) | **exact** for the 84; any other vendor value UNAVAILABLE (or UNRESOLVED against a conditional notice); NOT APPLICABLE if the vendor has no filing-date field |
| **3** | **Form 25 effective date** | **stated in a confirmed own-class notice: 10**; 2 stated with a conditional match; 80 calculated, never a reference | **exact for the 10**; any other vendor value UNAVAILABLE (UNRESOLVED if it differs from a conditional notice's date); NOT APPLICABLE if the vendor has no effective-date field |
| **3a** | **Exchange suspension date** | **stated, confirmed match: 7** | **exact for the 7**; any other vendor value UNAVAILABLE; NOT APPLICABLE if the vendor has no suspension field; never compared with 1, 2 or 3 |
| **4** | **OTC trading period** | none stored | a vendor value is UNAVAILABLE (no reference); NOT APPLICABLE if the vendor has no OTC field |
| **5** | **Vendor inactive date** | none | NOT APPLICABLE to R1: a vendor bookkeeping date, checked for consistency only, never evidence of a market event; presented as a market-event date, it is an undocumented field: UNRESOLVED |

### R1 outcomes (revision 4.4; effect on acceptance revised in 4.5)

Each (security, field) pair gets exactly one outcome. Our side is fixed before any vendor data is
seen, in `r1_outcomes_v4.tsv` (built from `r1_denominators_v3.tsv`, and checked against every D
row's own text).

| Outcome | When | Effect on acceptance |
| --- | --- | --- |
| **NOT APPLICABLE** | the field genuinely does not apply: no such event (the 9 securities that trade again, when the vendor also shows no end); an optional field (2, 3, 3a, 4) the vendor does not offer; field 5 | none; listed |
| **VERIFIED** | independent evidence supports the vendor's value | counts as agreement |
| **CONFIRMED MISMATCH** | independent evidence proves the vendor wrong (and does not show our reference wrong; if it does, a CORRECTION) | presence or field 1 (core): a **confirmed vendor error**, R1 is zero-tolerance, so **NOT ACCEPTED: FAIL**. Field 2, 3 or 3a (optional, since 4.5): **that field is REJECTED**, reported, not a vendor FAIL |
| **UNAVAILABLE** | required independent evidence is missing: we hold no reference (no own-class Form 25 stored, another class only, the stored notice states no date, the notice text is **not stored**, only a calculated date), or the vendor agrees with a record of ours that is not independently established | never VERIFIED, never an error; presence or field 1: **blocks final acceptance** (NOT ACCEPTED: EVIDENCE INCOMPLETE); an optional field: that field NOT ESTABLISHED, never blocking; every one listed with its reason |
| **UNRESOLVED** | conflicting or ambiguous evidence: the vendor differs from a record of ours that is not independently established; a vendor field whose meaning is undocumented; field 1 later where our bars do not cover the extra sessions; a vendor end date for a security that trades again | presence or field 1: **blocks final acceptance** (NOT ACCEPTED: UNRESOLVED); an optional field: that field NOT ESTABLISHED; never counted or reported as a vendor error |

**What a vendor value can receive, per field** (153 ended securities; an optional field the vendor
does not offer is NOT APPLICABLE throughout):

| Field | VERIFIED or CONFIRMED MISMATCH | UNAVAILABLE if it agrees, UNRESOLVED if it differs | UNAVAILABLE | NOT APPLICABLE, or UNRESOLVED if the vendor shows an end |
| --- | --- | --- | --- | --- |
| present (core) | 106 | 38 | 0 | 9 |
| 1 last trading date (core) | 106 | 38 | 0 | 9 |
| 2 Form 25 filing date (optional) | 84 | 8 | 52 | 9 |
| 3 effective date (optional) | 10 | 2 | 132 | 9 |
| 3a suspension date (optional) | 7 | 1 | 136 | 9 |
| 4 OTC period (optional) | 0 | 0 | 144 | 9 |
| 5 vendor inactive date | NOT APPLICABLE for all 153 | | | |

No vendor data exists, so no VERIFIED, CONFIRMED MISMATCH or UNRESOLVED outcome has occurred: the
table gives the outcomes that are possible, not results.

Missing notice text never counts as evidence: a field whose notice is listed but not stored is
UNAVAILABLE, even if the vendor's date equals our calculated date. R1's core is met only when every
presence and field 1 pair is VERIFIED or NOT APPLICABLE; each optional field gets its own verdict
(section 7c).

**Notices and securities** (the two levels differ: some securities carry several notices):

| Notice level (103) | Count | Security level (97 with a notice) | Count |
| --- | --- | --- | --- |
| exhibit body stored (each states its effective date) | 12 | effective date stated, confirmed match | 10 |
| | | effective date stated, conditional match (LK, BETS) | 2 |
| exhibit stored, states nothing | 50 | stored notice states no date (42 confirmed + 1 conditional) | 43 |
| exhibit listed, **not stored** | 41 | exhibit not stored (32 confirmed + 5 conditional) | 37 |
| | | no matched notice (another class 4, unresolved 1) | 5 |

The same six fields, with the same numbers and names, appear in package v6 (sections 4 and 8,
question 7) and in the test set's D rows. The D rows cite fields 1, 2, 3 and 3a and state each
one's possible outcomes. Field 4 has no reference in our data, so a vendor value for it is
UNAVAILABLE. A vendor field whose meaning is undocumented is UNRESOLVED.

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

## 7. Consolidated rule table (R1-R16), complete in itself (revision 4.5)

"Test-set rows" = rows of `difficult_cases_v5.tsv` whose `rule` column names the rule; per-row
evidence in `evidence_audit_v5.tsv`. FAIL-class rows: one confirmed vendor error is a FAIL; in 4.5
every FAIL-class row rests on established evidence (checked by `evidence_audit_v5.py`).

### 7a. Evidence audit: what each rule's reference rests on

"Single source" = our reference rests on one source. "Missing evidence" = we hold no reference.
"Agreement a pass without support (4.4)" = rows where a vendor's agreement alone counted as a pass.

| Rule | Evidence sources (ours) | Cases | Established | Single source | Missing evidence | Conflict / judgment | Agreement a pass without support (4.4) | 4.5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **R1** | EDGAR Form 25 index and stored notices; last trades in SIP bars; ended-securities audit | 153 (D) | presence and field 1: 106, plus 9 with no such event | 23 ends | 15 weak ends; optional fields without a reference: field 2 52 (+8 conditional), 3 132 (+2), 3a 136 (+1), 4 144 | 0 | none (fixed in 4.3-4.4) | optional fields reported separately (D17) |
| **R2** | SEC CIK under both symbols (cover pages, filings); Alpaca corporate actions; segment links | 102 (B) + E001 | 85 | 5 (SEC under one symbol only) | 4 (funds with no SEC filings) | 8 new registrants + E001 | **17** | D12 |
| **R3** | SEC CIK of each security that used the ticker; ticker history | 36 (C) | 28 | 2 (one issuer, a type on one source) | 6 (a security with no SEC identity) | 0 | **8** | D13 |
| **R4** | SEC registrant list, cover pages and search index; Wikidata; Alpaca | 13 core + 31 reported (A) | 11 | 1 (FOX/FOXA) | 1 (NWS/NWSA); 31 classes of unknown type (reported) | 0 | **2** | D14 |
| **R5** | stored membership from SIP bars | 59 decisions (H) + 4 (I) + 7 defect bars (G) | 59 (a rebuild failure is observed on the vendor's own data) | 0 | 7 defect bars; 4 uncertain decisions | 0 | **11** (the vendor's own record could settle them) | D16 |
| **R6** | types: two or more of OpenFIGI, SEC cover page, Wikidata, declared | 303 (full data) | 303 | 0 | 0 | 0 | none | - |
| **R7** | as R6 | 47 (F) | 15 | 31 | 1 (TVIX) | 0 | **32** | D15 |
| **R8** | as R6 | 29 (F), reported | 6 | 21 | 1 | 1 | reported (effect via R5) | five outcomes, non-gating |
| **R9** | as R6 | 510 (full data) | 510 (506 confirmed, 4 by SEC cover page) | 0 | 0 | 0 | none | - |
| **R10** | as R6 | 36 (16 rows) | 36 (33 confirmed, 3 by SEC cover page) | 0 | 0 | 0 | none | - |
| **R11** | as R6 | 118 (88 rows), reported | 1 | 69 | 15 | 3 | reported | five outcomes, non-gating |
| **R12** | the vendor's delivered bars against our unadjusted SIP bars (R13 sample) | the vendor's history | by comparison only | - | a documentation claim only | documentation and data disagree | outcome for missing evidence undefined | VERIFIED only by comparison |
| **R13** | SIP consolidated tape, fixed-seed sample, no known defect bar | 100 (G) | 100 | 0 | 0 | 0 | none | - |
| **R14** | the vendor's written licence (the authority on its own terms only) | the terms | written terms | - | no written terms | unclear terms | none (written terms required) | same five outcomes |
| **R15** | process rule | all disagreements | - | - | - | - | - | every case gets one of the five outcomes |
| **R16** | EDGAR cover pages and Form 25 notices (primary) | 6 (A) + everything EDGAR yields | all | 0 | 0 | no confident match | none | - |

### 7b. The five outcomes, per rule

Thresholds are those of revision 4.4, unchanged.

| Rule | Core or optional | Denominator and threshold | VERIFIED | CONFIRMED MISMATCH | UNAVAILABLE | UNRESOLVED | NOT APPLICABLE |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **R1** presence, field 1 | core | 106 established ends; every pair VERIFIED or NOT APPLICABLE | agrees with an established end or date | **FAIL**: a confirmed ended security missing; field 1 earlier, or later where our bars cover the sessions | agrees with one of the 38 ends not established: **blocks** | differs from one of the 38; later where our bars do not cover; an undocumented field: **blocks** | the 9 that trade again, if the vendor shows no end |
| **R1** fields 2, 3, 3a, 4 | optional | references 84 / 10 / 7 / 0; a verdict per field | matches its own event's reference | **that field REJECTED** (D17) | no reference, or agrees with a conditional notice: field NOT ESTABLISHED | differs from a conditional notice: field NOT ESTABLISHED | field not offered; field 5 always |
| **R2** | core | 85 established + 9 not; 100% | one id, change dated, on the 85 | **FAIL**: split on the 85 | one id on the 9: **blocks** | split on the 9: **blocks** | the 8 new registrants and E001: either treatment recorded (reported) |
| **R3** | core | 28 established + 8 not; 100% | correct attribution on the 28 | **FAIL**: merged on the 28 | correct on the 8: **blocks** | merged on the 8: **blocks** | none |
| **R4** | core (13 rows) | 11 established + 2 not; 100% | separate and present on the 11 | **FAIL**: merged or missing on the 11 | separate on FOX/FOXA, NWS/NWSA: **blocks**; a type or date with no reference of ours: recorded | merged or missing on those 2: **blocks** | the 31 classes of unknown type (reported) |
| **R5** | core | 59 decisions; 100% rebuilt and traced | members match, or each difference traced and settled by independent evidence | **FAIL** via the rule whose data caused it; a decision that cannot be rebuilt, or a difference not traced (observed on the vendor's data) | the vendor shares a known defect (G, I): never VERIFIED | the vendor's own full-day record alone (I): that member **blocks** | none |
| **R6** | core | 303; 100% | type agrees | **FAIL** (or a CORRECTION) | none possible (all established) | our sources disagree: none today | none |
| **R7** | core | 15 established + 32 not; 0 errors | not typed common on the 15 | **FAIL**: typed common on the 15 | not typed common on the 32: **blocks** | typed common on the 32: **blocks** | none |
| **R8** | reported | 29; each investigated | recorded | only via R5 | recorded | recorded | none |
| **R9** | core (rate) | 510; errors ≤ 1% of resolved, rounded down (5) | agreement | counted in the rate | none possible (all established) | outside the rate; **blocks** | none |
| **R10** | core (rate) | 36; errors ≤ 3% of resolved, rounded down (1) | agreement | counted in the rate | none possible (all established) | outside the rate; **blocks** | none |
| **R11** | reported | 118; per case | recorded | only via R7 or R5 | recorded | recorded | none |
| **R12** | core | the vendor's history; required | delivered bars match our unadjusted SIP bars (R13 sample) | **FAIL**: absent, or shown adjusted (H5) | a documentation claim only: **blocks** | documentation and data disagree: **blocks** | none |
| **R13** | core | 100 bars; 0.5% close / 2% volume screen and section 5's exact test | within the screen and the definition | **FAIL**: wrong under the vendor's own definition | a sample bar the vendor lacks: investigated under R5 / R15 | a systematic, undocumented difference: **blocks** | none |
| **R14** | core | the written terms; required | written permission for business research, a paid product on derived data, and retention | **FAIL**: personal use only, or refused (H6) | no written terms: **blocks** | unclear or conflicting terms: **blocks** | none |
| **R15** | process | all disagreements; each written down | each case gets exactly one outcome | per the rule concerned | per the rule concerned | per the rule concerned | per the rule concerned |
| **R16** | core | everything EDGAR yields; 100% | present | **FAIL**: missing | an item our EDGAR record cannot place: **blocks** | no confident match: **blocks** | none |

### 7c. Core requirements and optional capabilities

**Core (gating):** R1 presence and field 1; R2; R3; R4's 13 FAIL-scope rows; R5; R6; R7; R9 and
R10 (rates); R12; R13; R14; R16. R15 governs the process. In a core check a confirmed vendor error
is a FAIL, and UNAVAILABLE or UNRESOLVED **blocks acceptance**.

**Optional or reported (never blocks, never fails, never lowers a vendor's result):** R1 fields 2,
3, 3a and 4; field 5 (consistency only); R8; R11; R4's 31 classes of unknown type; R2's 8
new-registrant cases and E001; a type or date the vendor offers that we hold no reference for; the
43 single-source common stocks outside every type rule. A vendor that does not offer an optional
field gets NOT APPLICABLE; one that offers it is reported with that field's verdict:

| Field verdict | When | Use |
| --- | --- | --- |
| **ESTABLISHED** | every pair with a reference of ours VERIFIED, at least one, and none UNRESOLVED | usable; each UNAVAILABLE value listed as unverified |
| **NOT ESTABLISHED** | no VERIFIED pair, or any UNRESOLVED pair | not to be relied on; reported |
| **REJECTED** | any CONFIRMED MISMATCH | SignalIQ must not use the field; reported |

**Three rules for every vendor evaluation (revision 4.6):**
1. **Disclosure.** Every vendor evaluation report identifies each REJECTED optional field by name
   and states that it failed validation, with the confirmed mismatches that rejected it.
2. **No false validation claims.** SignalIQ never describes a REJECTED field as verified, reliable
   or validated. Vendor marketing or documentation claims do not override SignalIQ's evidence: a
   vendor's statement that a field is verified is never evidence (principle 1).
3. **Core requirements cannot be relabelled.** The core capabilities are those listed above, fixed
   by these acceptance criteria before any vendor data is seen. How a vendor categorises or labels
   its own features (for example, calling a core field optional, beta or unsupported) does not
   change them: a core capability the vendor does not provide is judged as missing under its rule.

**ACCEPTED** = no confirmed vendor error in a core check; R9 and R10 within threshold; no open
UNRESOLVED and no open UNAVAILABLE outcome in a core check; every CONDITIONAL written down.
Otherwise NOT ACCEPTED: FAIL, UNRESOLVED or EVIDENCE INCOMPLETE (section 2). Optional verdicts are
reported beside the result and never change it. Every unresolved and unavailable case is listed
with its reason.

## 8. Still unresolved or unverified (visible)

- The 47's capability rests on Alpaca alone, except SPY's partial support.
- 8 Form 25 matches rest on a unique title within our universe only (GOLD, SE, SNOW, FTCH, LK, BTU,
  TLN, BETS): CONDITIONAL, never scored. The other 70 unique-title matches are confirmed by the
  issuer's 12(b) list; a list can omit a class registered later in the same year.
- 41 notice exhibits are listed but not stored; a date they state cannot be ruled out, and a vendor
  date for them is UNAVAILABLE.
- On today's stored evidence no vendor can reach ACCEPTED (section 0b): at best NOT ACCEPTED:
  EVIDENCE INCOMPLETE.
- R2-R16 were audited for single-source records in 4.5 (section 7a). 93 core cases stay open even
  if a vendor agrees with every row (section 0b).
- Two assumptions carry weight: the SIP tape relayed by Alpaca is treated as primary outside known
  defect bars, and OpenFIGI + Wikidata count as two sources where the stored status says confirmed.
- 43 common stocks whose type rests on one source are in no type rule (none is membership-relevant):
  a vendor's type for them is recorded only.
- D17 (optional field 2, 3 or 3a confirmed wrong: that field rejected, not a vendor FAIL) was
  approved in principle on 2026-12-03, with the three conditions written into section 7c in 4.6.
- AABA's Form 25 class match is UNRESOLVED.
- PSAC/FFIE and SGAM/RDBX may be renames split across two ids in our data (section 4).
- 80 effective dates are calculated only, and carry no weight.
- The level-1 date rule uses the accession year, so a same-year filing after the notice still
  counts.

## 9. Activation (not done; needs your explicit approval)

The new files exist (list above). The manifest `research/plans/acceptance_rules_r4_7.sha256` lists
them. `rules_versions.txt` is the ledger and the single pointer: exactly one row is current, today
"preferred candidate (NOT ACTIVE)". `verify_package_v8.py` checks the pointer, every checksum, the
package-rationale link, the test set and generator, the rule references, and that changing any
covered file makes it fail.

**Verification records.** Each revision is verified by its own verifier against its own archived
files: `scripts/verify_archived.sh` checks out the revision's commit in a separate scratch checkout
(stored data linked read-only by path), runs that commit's verifier there, and writes the output
with the commit, the verifier's checksum and the exit code to
`research/results/phase1m/verification_records/revision_<n>.txt`. The ledger names each
revision's verifier and record. An old verifier is never run against the current files.

**To activate, on your approval only, before any vendor data exists:**
1. In `rules_versions.txt`, change revision 4.7's status from "preferred candidate (NOT ACTIVE)" to
   "ACTIVE", with the date and your approval reference. No other row and no manifest changes.
2. Run `verify_package_v8.py`: it must pass, and it then reports the rules as ACTIVE.
3. Commit. From then on, a covered file is never modified in place: a change is a new version made
   before any vendor result is seen, and the vendor report names the version it was judged by.
