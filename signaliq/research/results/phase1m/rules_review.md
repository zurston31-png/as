# Technical review of the acceptance rules (Phase 1m), for your review

Research only: no vendor contact, accounts, samples, purchases, external requests or dataset
changes. **The freeze is not active.** Revision 2 and its five candidate files are unchanged.
The fixes are a new revision 3 (`research/plans/acceptance_threshold_rationale_r3.md`) with its
own checksums (`research/plans/acceptance_rules_r3.sha256`).

## 1. Form 25 verification (`form25_review.tsv`)

**What was stored:** 103 Form 25 records for 97 securities (1 amended filing; DISCA has 3 records,
TCO and TIF 2 each). Every notice was located in the SEC cache: 66 as the filing index only, 37
with documents read. The structured Form 25 (`primary_doc.xml`) has **no effective-date field**.
Dates appear only in some exhibit texts.

| Result | Records | Meaning |
| --- | --- | --- |
| **Effective date confirmed by the notice** | **4** | BBBY 2023-07-20, SIVB 2023-05-12, SPWR 2024-09-30 (Nasdaq: "effective at the opening of the trading session on ..."); RSX 2023-01-23 (Cboe: "at the opening of business on ...") |
| Notice read, no effective date stated: **calculated only** | 33 | filing + 10 calendar days (Rule 12d2-2(d)(1)); **not verified** |
| Index only, no notice text stored: **calculated only** | 66 | the same; **not verified** |
| Notice not located: UNRESOLVED | 0 | |

**Exceptions found:**
- **RSX:** the notice says 2023-01-23, while filing + 10 calendar days gives 2023-01-22, a Sunday.
  The calculation does not even reproduce the stated date exactly.
- **Suspension dates are a different event:** the same 4 notices state them, and they fall well
  before the effective date (BBBY suspended 2023-05-03, effective 2023-07-20; SIVB suspended
  2023-03-28, effective 2023-05-12).

**Consequence (defect D1):** revision 2's R1 compared field 3 exactly, against dates that are
verified for only 4 of 97. Revision 3 gates field 3 for those 4 only.

## 2. The 47 membership-critical securities (`critical_47_review.tsv`)

**The original 47 are preserved.** They were reproduced exactly: 18 ADRs, 28 ETFs, 1 of unknown
type.

**Why defect days cut one way:** an Alpaca defect removes trades, so a stored median can only be
too low. A defect can therefore hide capability, never invent it. It can, however, understate the
100th member in a window holding an unrepaired defect day.

| Class | Count | Meaning |
| --- | --- | --- |
| **Confirmed on stored data** | **47** | capable at one or more decisions whose 63-session window holds no unrepaired defect day (2021-10-25, 2022-03-08) and no repaired day (2021-04-19). **Alpaca's data only, not independent validation;** undetected partial losses cannot be excluded |
| Conditional (defect-affected windows only) | 0 | |
| Unresolved | 0 | |

| Independent volume evidence (stored) | Result |
| --- | --- |
| **SPY**: IEX exchange volume, a strict lower bound on consolidated volume | reaches the 100th member at **21 of 59** decisions: independent support (IEX's own feed, delivered through the same distributor) |
| **QQQ**: IEX exchange volume (from 2020-07) | below the line at every decision. As a lower bound it proves nothing |
| **The other 45** | **none stored** |

**No change** to the 47's classification. Revision 3 records exactly what "capable" rests on.

## 3. R1-R16: human review (revision 3)

| Rule | Purpose | Denominator | Acceptance threshold | Automatic failure | Unresolved treatment |
| --- | --- | --- | --- | --- | --- |
| **R1** | delisted securities present with correct dates | 117 present; 117 field 1; 97 field 2; **4** field 3 | 100% | missing; field 1 differs; field 2 differs (if given); field 3 differs (4 confirmed only) | blocks acceptance; calculated dates never a reference |
| **R2** | one identity across renames | 102 | 100% | a security split across a rename | blocks |
| **R3** | ticker reuse attributed correctly | 36 | 100% | two securities under one id | blocks |
| **R4** | share classes separate | 13 + SEC pairs (R16) | 100% | classes merged, or an SEC-confirmed class missing | blocks |
| **R5** | all 59 decisions rebuilt, every difference traced | 59 | 100% rebuilt and traced | not rebuilt; a difference not traced to bars or listings | traced but unsettled = the decision is UNRESOLVED at that member; blocks until you decide |
| **R6** | membership-relevant commons typed common | 303 | 100% | a confirmed vendor error | blocks (or a reported correction if we are wrong) |
| **R7** | large non-commons not typed common | 47 | 0 errors | a confirmed vendor error | blocks |
| **R8** | plausible large non-commons | 29 | investigated individually | via R5 | via R5 |
| **R9** | other confirmed commons | 510 | at most 5 errors, **unresolved counted as errors** | above 5 | counts as an error until resolved |
| **R10** | confirmed ADRs (screen) | 36 | at most 1 error, **unresolved counted as errors** | above 1 | counts as an error until resolved; a pass is not proof |
| **R11** | ETFs, preferred, partnership, our unknowns | 94 + 3 + 21 | per case | a confirmed vendor error in the critical direction (via R7 / R5) | listed |
| **R12** | unadjusted OHLCV available | n/a | required | absent | n/a |
| **R13** | data-definition screen | 100 bars | 0.5% close, 2% volume | none by itself | **a systematic, undocumented difference: UNRESOLVED, blocks** |
| **R14** | licence | n/a | written permission: business research, a paid product on derived data, retention | missing or personal use only | blocks |
| **R15** | every disagreement investigated | all | written down | an uninvestigated disagreement means the evaluation is incomplete | n/a |
| **R16** | SEC layer: registered classes and Form 25 delistings present | everything EDGAR yields | 100% | missing | blocks |

### Overlaps (intentional, with precedence)

- **R1 and R5:** a missing delisted security usually also breaks a rebuild. R1 catches it even
  when it does not touch membership.
- **R4 and R16:** R16 supplies the extra share-class pairs that R4 then judges.
- **R7 and R11:** an ETF or ADR in the 47 is judged by R7 first.
- **R6 and R5:** a type error on a member shows in both. R6 settles the type, R5 the membership
  consequence.

### Gaps found

| # | Gap | Could an incorrect vendor pass? | Fix |
| --- | --- | --- | --- |
| **D1** | R1 field 3 relied on calculated effective dates (verified for 4 of 97) | it could pass or fail on an unverified reference | **fixed in r3:** field 3 gated for the 4 confirmed only |
| **D2** | unresolved disagreements in R9 and R10 neither blocked nor counted | **yes**: many unsettled disagreements among the 510 commons would not stop it | **fixed in r3:** they count as errors until resolved |
| **D3** | the SEC check was required but had no rule, denominator or outcome | it could be skipped or judged loosely | **fixed in r3:** R16 |
| **D4** | R13 had no outcome for a systematic definition difference | **yes**: e.g. volume systematically lower by excluding odd lots | **fixed in r3:** UNRESOLVED and blocking unless documented |
| G5 | **cutoff fragility:** R5 will probably produce many marginal UNRESOLVED members, each blocking until you decide | no (it blocks), but acceptance may need many case-by-case decisions | **not changed:** the right outcome is labelled uncertainty, not a tolerance. Expect it |
| G6 | non-registrant securities never in our data (most ETFs, some foreign listings) are checked only through R5's effect on membership | only for securities that cannot affect membership | **not changed:** they are ineligible types; their absence is checked where it could matter |
| G7 | R11 single-source types: a vendor error is caught only through independent evidence | an undetectable error would not change membership unless R5 shows it | **not changed** |

## 4. Integrity

**Revision 2, unchanged (`acceptance_rules_frozen.txt`, candidate, not active):**

| File | sha256 |
| --- | --- |
| `acceptance_threshold_rationale.md` | `ccce1ae1…` |
| `provider_evaluation_plan.md` | `a16fbe2c…` |
| `difficult_cases.tsv` | `74543e00…` |
| `verify_package.py` | `a1d93be8…` |
| `difficult_cases.py` | `d65f2c58…` |

`verify_package.py` still passes 27 of 27.

**Revision 3 (`acceptance_rules_r3.sha256`, candidate, not active):** the new rationale, and the
same four other files with unchanged checksums. The package, the test set and both scripts did not
need changes; the four defects were all in the rationale's rules.

**What these checks show:** consistency and integrity only. Neither revision is evidence that the
rules are sufficient. The rules have not yet met real vendor data.
