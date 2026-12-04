# Vendor evaluation package, version 8 (for review; the freeze is NOT active)

**Rules:** `acceptance_threshold_rationale_r4_7.md` (revision 4.7) is the only rationale this
package uses. Where anything here differs from it, the rationale prevails. Versions 1 to 7 of this
package are kept unchanged. Version 8 is version 7 for revision 4.7 (verifier corrected; criteria
unchanged). Version 7 added three rules (disclosure of rejected optional fields, no
false validation claims, core requirements that a vendor cannot relabel; rationale r4.7 section
7c) and is otherwise version 6. Version 6: one evidence standard for every rule (a vendor's agreement
with a reference of ours that rests on one source is UNAVAILABLE, never VERIFIED), and core
requirements separated from optional capabilities (rationale r4.7 sections 0b and 7).

Status: **research only. No vendor contacted, no account, no API call, no sample requested,
nothing purchased, no protected dataset changed.**

The order: evaluate Sharadar first, get a CRSP quote second, keep Massive as the fallback. The
acceptance tests decide, not the brand.

**Contents:**
1. Outcome classes and hard failures
2. Security-type thresholds: denominators and weighting
3. Identity rules
4. Event definitions for ended securities
5. The test set
6. The SEC verification layer
7. Order of work
8. Questions for Sharadar
9. Everything still unresolved

Supporting files are in `research/results/phase1m/`. **Verification:** `scripts/verify_package_v8.py`
(results in `verify_package_v8.txt`).

## 1. Outcome classes and hard failures (fixed before any vendor data is seen)

| Class | Meaning |
| --- | --- |
| **PASS** | the vendor's record agrees with ours, and, where ours is confirmed, with the independent evidence too (a Form 25, an 8-K, an SEC cover page) |
| **CONDITIONAL** | a known limitation with a defensible, written treatment. Allowed only where the test row says `CONDITIONAL` |
| **FAIL** | a critical requirement not met. **Never** turned into CONDITIONAL by documenting it |

**Hard failures**: any one rejects the vendor, **whatever its accuracy elsewhere**:

| # | Hard failure | Rule (rationale r4.7, section 7) |
| --- | --- | --- |
| H1 | **Missing delisted securities**: any of the 106 confirmed ended securities absent, or field 1 differing from its own event's reference (a confirmed difference in optional field 2, 3 or 3a rejects that field only) | R1 |
| H2 | **Distinct companies merged, or one security split**: one id across two securities (C rows), or one security broken into two ids across a rename (B rows); only where our evidence is established (85 B rows, 28 C rows) | R2, R3 |
| H3 | **Distinct share classes merged**, or one of the 5 SEC-established pairs (FOX/FOXA and NWS/NWSA block, not FAIL) or the 6 SEC-confirmed common classes (AGM.A, GTN.A, JW.A, JW.B, LEN.B, TAP.A) missing | R4, R16 |
| H4 | **No historical reconstruction**: any of the 59 decisions that cannot be rebuilt, or a member difference not traced | R5 |
| H5 | **No unadjusted daily OHLCV and volume** | R12 |
| H6 | **Unacceptable licence**: no written permission for internal research **and** a paid product built on derived data, or no right to keep delivered data | R14 |
| H7 | **A confirmed type error on a membership-capable non-common (the 15 of the 47 whose type is established; the other 32 block), or R9 / R10 above threshold on confirmed errors** | R7, R9, R10 |

**H2 and H3 override any accuracy rate.** A vendor that merges distinct share classes or distinct
companies cannot pass, even with type accuracy above 98%.

**Acceptance:** as defined in rationale r4.7 section 2: ACCEPTED, NOT ACCEPTED: FAIL, NOT
ACCEPTED: UNRESOLVED, or NOT ACCEPTED: EVIDENCE INCOMPLETE. An unresolved disagreement, and a value
we lack the evidence to check, each block acceptance but are **never** counted or reported as a
vendor error. "No errors found" is not "shown correct": only the second is ACCEPTED. On today's
stored evidence the best possible result is EVIDENCE INCOMPLETE (rationale r4.7 section 0b): 93
core cases stay open even if a vendor agrees with every row.

**Core requirements and optional capabilities** (rationale r4.7 section 7c). Core checks gate
acceptance: R1 presence and field 1, R2, R3, R4's 13 rows, R5, R6, R7, R9 and R10, R12, R13, R14,
R16. Optional capabilities are reported separately and **never block, fail or lower a vendor's
result**: R1 fields 2, 3, 3a and 4 (each with a verdict ESTABLISHED, NOT ESTABLISHED or REJECTED),
field 5, R8, R11, R4's 31 classes of unknown type, the 8 new-registrant renames and E001, and any
type or date we hold no reference for. A vendor without an optional field gets NOT APPLICABLE.

**Three rules for every vendor evaluation (revision 4.6):**
1. **Disclosure.** Every vendor evaluation report identifies each REJECTED optional field by name
   and states that it failed validation, with the confirmed mismatches that rejected it.
2. **No false validation claims.** SignalIQ never describes a REJECTED field as verified, reliable
   or validated. Vendor marketing or documentation claims do not override SignalIQ's evidence: a
   vendor's statement that a field is verified is never evidence (principle 1).
3. **Core requirements cannot be relabelled.** The core capabilities are those listed in rationale r4.7 section 7c (and above), fixed
   by these acceptance criteria before any vendor data is seen. How a vendor categorises or labels
   its own features (for example, calling a core field optional, beta or unsupported) does not
   change them: a core capability the vendor does not provide is judged as missing under its rule.


## 2. Security-type thresholds

**This package states no thresholds of its own.** Denominators, thresholds, confirmed-error and
unresolved treatment are in rationale r4.7: section 2 (error rates over resolved cases only),
section 3 (the 47, the 29, the type categories) and section 7 (R1-R16). The rules of version 1 of
this package (813 commons at 99%, "more than 2% of established types") are withdrawn.

## 3. Identity rules

A historical security's identity is decided by this order of evidence, never by a current ticker
or a current FIGI alone:

1. **A permanent security id with documented continuity** (the vendor's: Sharadar `permaticker`,
   CRSP PERMNO), checked against our renames (B) and ticker reuse (C).
2. **A historical CUSIP with effective dates** (from corporate actions or the vendor).
3. **The historical ticker and exchange, with dates.**
4. **The CIK, as issuer-level supporting evidence only.** It never identifies a share class, and
   for an ETF it usually identifies a trust holding many funds.

**Never used as proof of identity:**
- **Today's ticker:** SEC's current list, or any current lookup.
- **The FIGIs in the test set:** they were looked up by ticker in 2026 and may belong to today's
  holder of a reused ticker. They are labelled `figi_by_ticker`, as a cross-check only.
- **Massive's identifiers:** its documentation says none survives every change.

## 4. Event definitions for ended securities

These are different facts and are recorded separately (`ended_securities_audit_v3.tsv` keeps the
event class **and** the evidence sources for each security):

| Term | What it is | Evidence that establishes it |
| --- | --- | --- |
| **Trading cessation** | the last session with a real trade in our data | our daily bars |
| **Form 25 withdrawal** | the exchange's formal withdrawal of the class from listing and registration | an SEC Form 25 notice **for the security's own class, with a confirmed class match** (84 of 153; `form25_securities_v3.tsv`). It confirms the delisting, **not the economic reason**. A notice whose match rests only on our universe (8), for another class (4) or with an unresolved class match (1) confirms nothing |
| **Merger or acquisition** | the security was exchanged for cash and/or shares | an 8-K, Alpaca corporate action, deal terms; "confirmed" needs at least two sources |
| **Bankruptcy or failure** | the issuer entered bankruptcy, liquidation or receivership | SEC filings, Alpaca, Wikidata; "confirmed" needs at least two sources |
| **Economic disappearance** | the holders' position ended, with or without value; the economic outcome | the event above **plus** its terms (cash per share, exchange ratio, recovery) |
| **Not a disappearance** | the ticker trades again later, or the run is a fragment | later bars |
| **Unexplained disappearance** | trading stopped and no source explains it | absence of evidence. **Never treated as a confirmed delisting** unless a Form 25 exists, and even then the reason stays unknown |

**Audited (153):**

| Event class | Count |
| --- | --- |
| Confirmed merger or acquisition | 79 |
| Merger or acquisition, single source | 25 |
| Confirmed bankruptcy or failure | 8 |
| Bankruptcy or failure, single source | 11 |
| Redemption, single source | 2 |
| **Unexplained** | **19** |
| Not a disappearance | 9 |

**84 have a confirmed own-class Form 25**; 8 an own-class notice whose match rests only on our
universe (conditional); 4 only another class's notice; 1 an unresolved match.

**Date fields, each compared only with its own event** (rationale r4.7 section 4):

| # | Field | Independent reference stored |
| --- | --- | --- |
| 1 | last exchange trading date | our last SIP trade (106 confirmed ended securities) |
| 2 | Form 25 filing date | EDGAR, confirmed own-class notice (84); others UNAVAILABLE |
| 3 | Form 25 effective date | stated in a confirmed own-class notice (10); others UNAVAILABLE (80 have only a date computed from the filing, **never a reference**) |
| 3a | exchange suspension date | stated in a confirmed notice (7); others UNAVAILABLE |
| 4 | OTC trading period | none: a vendor value is UNAVAILABLE |
| 5 | vendor inactive date | none (consistency only) |

**R1 outcomes** (rationale r4.7 section 4; our side per field in `r1_outcomes_v4.tsv`):
NOT APPLICABLE (no such event, or an optional field the vendor does not offer: listed); VERIFIED
(independent evidence supports the vendor); CONFIRMED MISMATCH (independent evidence proves the
vendor wrong: for presence or field 1 a vendor error, FAIL; for optional field 2, 3 or 3a that
field REJECTED); UNAVAILABLE (evidence missing, including notice text not stored: never VERIFIED;
**blocks final acceptance** for presence and field 1, makes an optional field NOT ESTABLISHED);
UNRESOLVED (conflicting or ambiguous evidence: the same effect, never reported as an error).

Form 25 notices: 103; exhibit body stored 12, stored but stating nothing 50, listed but **not
stored 41** (their dates cannot be checked). Per security: stated date with a confirmed match 10,
with a conditional match 2, stored notice states no date 43, notice text not stored 37, no matched
notice 5.

## 5. The test set

`difficult_cases_v5.tsv`: **686 cases**, built from `difficult_cases_v4.tsv` (generator
`scripts/difficult_cases_v4.py`) by `scripts/evidence_audit_v5.py`, which rewrites only the rows
whose treatment changed in 4.5 and records each row's evidence in `evidence_audit_v5.tsv`. Each row has
the symbols, dates, our security id, CIK, CUSIPs and `figi_by_ticker` where stored; what to verify;
our record; the PASS criterion; the class a mismatch falls into; and the **rule** that judges it.
FAIL-class: one confirmed vendor error is a FAIL. CONDITIONAL-class: judged by a rate, per case or
with a documented treatment. **These counts describe what each case tests; they are not a score.**

| Category | Cases | Mismatch is |
| --- | --- | --- |
| A share classes | 44 (7 pairs + 37 rejected classes) | FAIL for 5 SEC-established pairs and the 6 SEC-confirmed classes (11); CONDITIONAL for FOX/FOXA, NWS/NWSA and 31 of unknown type |
| B renames | 102 | FAIL for 85 (same CIK under both symbols); CONDITIONAL for 9 resting on one source and 8 new registrants |
| C ticker reuse | 36 | FAIL for 28 (distinct CIKs); CONDITIONAL for 8 |
| D ended securities | 153 | FAIL for 106 (confirmed event or confirmed own-class Form 25); CONDITIONAL for 47 |
| E long gap (YNDX to NBIS) | 1 | CONDITIONAL |
| F security types | 180 | FAIL for 15 of the 47 (R7, type established); CONDITIONAL for 32 of the 47, 29 (R8), 16 (R10), 88 (R11) |
| G raw bars | 107 (7 defect-day + 100 fixed-seed) | CONDITIONAL per row; the 100 bars get the systematic test (R13); H5 as a whole |
| H decisions | **59, all** | FAIL |
| I uncertain decisions | 4 (DASH, SPGI, AMC, and PANW as the conservative variant's second candidate) | CONDITIONAL |
| **Total** | **686** | **304 FAIL-class, 382 CONDITIONAL-class** |

**Reproducible:**
- The 100 bars are drawn with seed 20261129 from a fixed ordering. A regeneration is
  byte-identical.
- `difficult_cases_v5.tsv`: its sha256 is in `research/plans/acceptance_rules_r4_7.sha256`.
- Raw sample values: sha256 `12f70457…`, identical to version 1, kept outside git in
  `data/phase1m/sample_bar_values_v4.tsv` (verified not tracked).

**Identifier coverage** (579 rows with our security id): CIK 465, CUSIP 360, figi_by_ticker 537.
The missing CIKs are audited in section 9.

## 6. The SEC verification layer (separate from the vendor)

- **Built only from EDGAR:** cover-page XBRL for 10-K / 10-Q / 20-F / 40-F / 8-K (2019-2024) and
  Form 25 notices (2016-2024). It never uses vendor records.
- **Compared with the vendor afterwards:** every registered common class and every delisting must
  appear in the vendor's master, and each miss is classified by section 1.
- **It catches securities neither we nor the vendor flagged.** It needs your approval for the SEC
  requests.

## 7. Order of work (each step needs your approval)

| Step | What | From you |
| --- | --- | --- |
| 1 | Send the Sharadar questions (section 8); get written answers | approval; you send them |
| 2 | If no hard failure is already evident: a Sharadar evaluation sample under its evaluation terms, covering the 686 cases and all 59 decisions | approval; an account in your name; any key added by you as a credential |
| 3 | A CRSP quote and licence terms for the same use | approval; you contact CRSP |
| 4 | Massive, only if Sharadar has a hard failure or unworkable terms ($2,499/month listed for Stocks Business) | approval |
| 5 | The decision: hard failures, the CONDITIONAL list, licence and cost | your decision |
| 6 | The acquisition: listing master plus raw daily OHLCV, 2019-07 to 2024-12 | approval |
| 7 | The rebuild as a new dataset version, every audit rerun, decision-by-decision comparison with Stage 1.1 (protected datasets unchanged) | approval |

## 8. Questions for Sharadar (to send only after your approval)

1. **Permanent identifiers.**
   - Does each security keep one `permaticker` for its whole life, across every ticker change,
     name change, exchange move and share-class change?
   - Is a `permaticker` ever reused, or ever assigned to two securities?
2. **Historical ticker mapping.**
   - For each `permaticker`, can we get every ticker it used with start and end dates, so we can
     resolve which security a ticker meant on any date from 2016 to 2024?
   - How is a ticker that another company used earlier represented (e.g. META before 2022, CTRA,
     FI, DOC)?
3. **Historical CUSIPs.** Are CUSIPs provided per security with effective dates?
4. **Delisted coverage.**
   - Are all US-listed securities that delisted, went bankrupt or were acquired between 2016 and
     2024 included, with delisting date and reason?
   - Is coverage incomplete for any period, exchange or security type?
5. **Point-in-time listings.**
   - Which fields give listing and delisting dates?
   - Can we reconstruct exactly which securities were listed on NYSE, Nasdaq and NYSE American at
     any month-end since 2016?
6. **Share classes and types.**
   - Are secondary share classes (e.g. BRK.B, BF.B, LEN.B, UHAL.B) separate securities with their
     own `permaticker`?
   - What are all values of `category`, and how are ADRs, preferred shares, ETFs, warrants, units
     and rights identified?
7. **Date fields.**
   - For each date field you provide, which event does it record: (1) the last exchange trading
     day, (2) the Form 25 filing date, (3) the delisting effective date, (3a) the exchange
     suspension date, (4) the end of OTC trading, or (5) an internal inactive date?
   - Is the date on which an exchange suspended trading recorded in its own field, separately from
     the delisting effective date?
   - Is OTC trading after delisting included in your prices, and is it marked as such?
8. **Prices.**
   - Are unadjusted daily open, high, low, close and volume available for 2016-2024, for active
     and delisted securities, alongside adjusted prices?
   - Is the volume consolidated across all US venues?
   - Which session definition, closing price (official closing auction or last sale), and odd-lot
     treatment apply?
9. **Licensing.**
   - Under which licence may a business use the data for internal research and backtesting?
   - May we offer a **paid product** whose outputs derive from the data (rankings, signals,
     universe membership, performance statistics) without redistributing raw data? What
     attribution is required?
   - Is any display or redistribution of raw data in that product permitted, and on what terms?
10. **Retention.** After a subscription ends, may we keep and use delivered data to reproduce past
   results?
11. **Evaluation and price.**
    - Is there an evaluation licence or sample, and what may we do with its results?
    - The price for (a) internal research only and (b) research plus a paid product built on
      derived data.
    - Is a one-off historical purchase (2016-2024) possible?

## 9. Everything still unresolved (kept visible)

| Item | Status |
| --- | --- |
| **Universe definition** | all 59 decisions unresolved: dotted share classes were never considered; 37 known, the full set unknown. **0 membership changes demonstrated** |
| **Three uncertain decisions** (2021-11-30, 2021-12-31, 2022-04-29) | labelled in every report; settled only by a full-day record independent of the vendor under test |
| **Missing CIKs** (`missing_cik_audit.tsv`) | **88 securities (114 test rows), all unresolved from stored evidence; none invented.** 73 ETFs (issuers were never resolved for funds), 10 of unknown type, 1 ADR (BEKE), and 4 common stocks: DD (old DuPont, ended 2017 before the first decision), FRC and SBNY (failed banks, 2023; US banks often file with their bank regulator rather than the SEC, a public-knowledge explanation, not stored evidence) and SMCI (a 2016-2018 fragment). **None was ever a member.** SEC's current list has a lead for 12, recorded as a lead only |
| **Unexplained disappearances** | 19 (7 with an own-class Form 25: delisting confirmed, reason unknown) |
| **Form 25 class matching** | 78 matches rest on a unique title, not direct evidence; AABA unresolved; PSAC/FFIE and SGAM/RDBX may be renames split across two ids in our data |
| **The 47** | capability rests on Alpaca alone; SPY has partial independent support (21 of 59 decisions) |
| **Single-source events** | 25 mergers, 11 bankruptcies or failures, 2 redemptions |
| **Types resting on one source** | 92 ETFs, 26 ADRs, 43 common, 3 preferred or partnership; 21 unknown |
| **Defect days** | 2021-10-25 and 2022-03-08 unrepaired; K 2018-03-26 likely a defect, unconfirmed |
| **Completeness conditions within the pool** | 14 PASS, 42 CONDITIONAL, 3 UNRESOLVED (Phase 1l) |
| **Independent source** | none yet; this package is how one would be chosen |
| **External backup** | not started (waiting for your setup) |
| **Vendor facts** | your documentation check is the basis. This session could not open the vendors' pages; every price and licence term needs written confirmation |
