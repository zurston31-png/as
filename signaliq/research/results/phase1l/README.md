# Phase 1l: closing audit gaps, and a structural flaw in the universe definition

Scope as instructed: stored data only. **No external requests, no database changes, no credentials
accessed** (backup variable names checked: all unset). No Stage 2, no expansion.

## The main finding: the universe definition excludes dotted share classes

The candidate pool admits only tickers matching `^[A-Z]{1,5}$` (`PLAIN_TICKER` in
`app/universe/batch.py`, applied in `app/universe/stage.py` `build_pool`). Every ticker with a dot
is therefore never considered, whatever it is. That includes common share classes such as
**BRK.B** (Berkshire Hathaway class B).
- **Not one dotted ticker exists anywhere in the data:** 0 in the daily bars, 0 candidates, 0
  monthly bars.
- **The pool's own sources did name them:** the stored Wikidata listing query includes BRK.A,
  BRK.B, BF.B, RDS.A, RDS.B, UHAL.B, FCE.A and FCE.B. The format rule dropped them.
- **The same rule** is also used in rename linking (`pipeline.py` line 215) and in evidence
  handling (`evidence.py` line 914).
- **The rule was undocumented:** no plan, threshold or result file mentions Berkshire or the
  exclusion.

This is a flaw in **how the universe was defined**, not a gap in the data. It sits above
everything audited since Phase 1f: the completeness audits checked the pool as built, not
whether the pool definition is right.

### Your five questions

**1. How many historical common-stock share classes did the ticker filter exclude?**

`excluded_tickers.txt`:
- **The pool's stored sources name 1,391 tickers that the rule rejected:**
  - 556 preferred;
  - 400 warrants;
  - 95 units;
  - 55 rights;
  - 69 when-issued;
  - 10 called;
  - 102 CUSIP-style identifiers;
  - 63 other or 6+ letters;
  - **41 with the share-class form** (X.A, X.B, ...).
- **Of the 41, four are not share classes:** three `.W` warrants (ABVE.W, ARTE.W, GATE.W) and
  ALP.Q (a bankruptcy suffix).
- **That leaves 37 possible share classes:**
  - AGM.A, AKO.A, AKO.B, ATH.A, BF.A, BF.B, BH.A, BIO.B, BNRE.A, BRK.A, **BRK.B**, BWL.A, CBS.A,
    CIG.C, CRD.A, CRD.B, FCE.A, FCE.B, GEF.B, GTN.A, HEI.A, HVT.A, JW.A, JW.B, LEN.B, MKC.V,
    MOG.A, MOG.B, OAK.A, OAK.B, OIBR.C, PBR.A, RDS.A, RDS.B, TAP.A, UHAL.B, WSO.B.
- **The form is not evidence of type.** ATH.A, OAK.A and OAK.B use the same form for preferred
  series; PBR.A, RDS.A, RDS.B, CIG.C, OIBR.C and AKO.A/B are ADR classes. Stored data holds no
  type evidence for any of the 37. From public knowledge, not stored evidence: about 27 of them
  are US common share classes.
- **37 is a lower bound.** The sources are SEC's current list (survivors only, fetched
  2026-11-24), Alpaca's 2016-2024 corporate actions (a ticker appears only if it had an action)
  and Wikidata (sparse: 19 dotted tickers). A delisted share class with none of these is not
  counted.

**2. Which excluded securities could plausibly have entered the top 100?**
- **Stored data cannot say:** no bars of any kind were ever fetched for a dotted ticker.
- **From public knowledge, to be measured, not assumed:**
  - **BRK.B:** daily dollar volume around $1 billion and more in 2020-2024, against a 100th-member
    median of $370-751M. Very likely an entrant.
  - **RDS.A and RDS.B** (Shell ADRs, until January 2022): plausibly near the cutoff, but ADRs are
    not eligible under the rule once their type resolves.
  - **PBR.A:** a preferred ADR, so ineligible.
  - **BRK.A:** few shares at a very high price; plausibly below the cutoff.
  - **The others** (BF.B, LEN.B, HEI.A, TAP.A, MOG.A ...) are far smaller.

**3. How many of the 59 decisions could be affected?**
- **BRK.B:** any decision where its 63-session median reaches the 100th member's, which is
  **potentially all 59**. Each such decision would add BRK.B and drop the 100th member, and
  could shift other ranks. Stored data cannot narrow this.
- **RDS.A / RDS.B:** the 25 decisions from 2020-01-31 to 2022-01-31, only if they were eligible.
- **The three uncertain decisions stay flagged** (2021-11-30, 2021-12-31, 2022-04-29). BRK.B could
  also change their 100th member.

**4. Can the candidate-pool design be corrected without survivorship bias?**

Partly, with the existing sources; fully only with a historical listing source.
- **Change the format rule** to admit Alpaca's share-class format (`^[A-Z]{1,5}(\.[A-Z])?$`).
  The type is then decided by evidence, as for every other security (unknown type stays
  ineligible), not by symbol form. Identifiers stay out. The rename linking and evidence code
  that use the same rule must change with it.
- **The bias risk is in the sources, not the rule.** SEC's list holds only today's survivors.
  Alpaca's corporate actions only name tickers with an action. Wikidata is sparse. A share class
  that delisted without an action and is absent from Wikidata would still be missed.
- **This is not only a dotted-ticker issue.** No stored, independent list exists to check pool
  coverage for plain tickers either; the pool's sources are the only stored lists.
- **Without bias would need** a point-in-time listing source for 2016-2024, including delisted
  and inactive securities. Examples: historical exchange symbol directories, or a provider's
  inactive-asset list with listing dates.
- **The correction is a new dataset version.** Stage 1.1, the hybrid and every archive stay as
  they are.

**5. What additional historical data would be needed?** None was requested.

| Step | Data | Approval needed |
| --- | --- | --- |
| a | Monthly SIP raw bars 2016-2024 for the 37 share-class tickers (one request of up to 100 symbols, a few pages) | yes |
| b | A point-in-time listing source covering delisted share classes, to make the list complete | yes (and a source to choose) |
| c | Daily SIP raw bars for every share class whose screen rank or bound reaches the cutoff (certainly BRK.B, if measured as expected) | yes |
| d | Type evidence for those (OpenFIGI, SEC cover pages; the existing type rules) | yes |
| e | A rebuild as a new dataset version, then every audit rerun (completeness, G1/G3, uncertainty, look-ahead B2/B3) | yes |

## 2. The 316 rename targets (item 2)

`rename_targets_evidence.txt`, `ticker_change_reconciliation.md`.

- **Correction of Phase 1k:** 316 distinct renames, not 337 (21 renames are recorded twice).
  Phase 1k's "314 by symbol convention" was miscounted, because five when-issued `.WI` tickers
  were counted as warrants. The correct split:
  - 289 by symbol form only (83 preferred, 10 called, 155 warrant, 33 right, 8 unit);
  - 18 CUSIP-style identifiers;
  - 9 plain-form (5 `.WI`, UHAL.B, HCDIPQ, CORRLQ, AT1P).
- **Stored type evidence:**
  - CUSIP mentions in stored SEC documents: CUSIP_SCAN_PLACEHOLDER;
  - SEC's current list: names companies, not security types;
  - Alpaca's other actions on the same CUSIPs (36 targets): mergers, splits, worthless removals,
    which do not establish type.
- **Result: verified security types: CUSIP_VERIFIED_PLACEHOLDER.** Every other target remains an
  assumption by symbol form, or unresolved.
- **Whether they can change membership:**
  - 258 of the 316 instruments have no stored bars of any kind, before or after the rename.
  - 57 have monthly bars under their old ticker, the same CUSIP: scale before the rename only.
  - 1 (GSK, when-issued) has daily data.
  - They are all excluded by the same format rule as BRK.B. The correction in question 4 would
    bring them into the pool, where type evidence, not symbol form, decides.

## 3. UHAL.B and other missing ticker histories (item 3)

- **UHAL.B is not a separate instrument.** UHALB and UHAL.B share CUSIP 023586506: it was a
  symbol-format change on 2022-12-19.
  - **Stored data:** UHALB's monthly bars for November-December 2022 (largest month: $728M of
    high x volume) and nothing after.
  - **Can it change membership?** Not measurable. Indicatively, its first two months were about
    1/20 of what a member needs.
  - **It is now one case of the general dotted-ticker exclusion,** and is listed with the 37.
- **Other missing histories:**
  - **Rename records missing from Alpaca's pool** (LB to BBWI; 1 in 102 measured): this affects
    only the bound for tickers without daily data. LB/BBWI itself has daily data.
  - **Trading-history gaps:** one (YNDX to NBIS), in no member's window.
  - **Tickers with daily data** linked by renames (87; GOTU = GSX, HYLN = SHLL): handled since
    Phase 1k.

## 4. The 59 decisions recalculated (item 4)

`decision_status_phase1l.txt`.

| Status | Decisions | Meaning |
| --- | --- | --- |
| **UNRESOLVED (universe definition)** | **59** | every decision: dotted share classes were never considered, and BRK.B may belong in any of them. Nothing is excluded to make this pass |
| within the pool as built: PASS | 14 | was 15. **2020-08-31 is not PASS**: DBX's breakpoint is 8.978 days, which Phase 1k read from a value rounded to "9.0" (see section 5) |
| within the pool as built: CONDITIONAL | 42 | the named conditions of Phase 1k, plus 2020-08-31 |
| within the pool as built: UNRESOLVED (membership) | 3 | 2021-11-30, 2021-12-31, 2022-04-29, still flagged in every report |

## 5. Independent review of the PASS decisions (item 5)

`scripts/independent_pass_review.py` uses the independent exact bound of Phase 1k
(enumeration), with its own rename chain, eligibility tests and allowances. Output:
`independent_pass_review.txt`.
- **14 of the 15 hold**, with the largest possible median at most 0.977 of the cutoff.
- **2020-08-31 fails:** 1.001 (DBX, 9 days in every month).
- **Cause:** the Phase 1k classifier parsed the breakpoint from printed text with one decimal.
  `precise_breakpoints.txt` recomputes every breakpoint at full precision. Only one other value
  rounds to 9.0 (RJF, 9.0495), and it correctly clears 9.
- **Within the pool, the 14 remain PASS** with the assumptions listed in Phase 1k. All of them
  now also carry the universe-definition gap above.

## 6. Unresolved decisions in reports (item 6)

Unchanged since Phase 1k: the stage report and the five diagnostic tools print the three
uncertain decisions from `app/universe/uncertainty.py`, and refuse a stale label. Tests pass.

## 7. Checks (items 7-8)

| Check | Result |
| --- | --- |
| External requests / database changes / credentials | none / none / not accessed |
| CUSIP scan of the SEC cache | CUSIP_SCAN_SUMMARY_PLACEHOLDER |
| Protected data (`protected_data_check.txt`) | **PASS** |
| Tests | **994 passed** |
| Lint | clean, except the pre-existing findings in `tests/test_validation.py` |

## 8. Which gaps can change membership

| Gap | Can it change membership? |
| --- | --- |
| **Dotted share classes never considered (BRK.B)** | **Yes, probably at most or all decisions.** Needs data (question 5) |
| Pool coverage of delisted tickers without any corporate action or Wikidata entry | possibly; **not measurable** from stored data |
| UHAL.B | not measurable; indicatively no; now part of the dotted-ticker gap |
| 289 rename targets typed by symbol form | not measurable; indicatively no (preferred, warrant, right, unit forms); part of the dotted-ticker gap |
| Missing rename records (LB to BBWI) for tickers without daily data | only through the completeness bound; at least 1 in 102 |
| Hidden partial losses (the 42 CONDITIONAL decisions) | only beyond the named sizes; 2 decisions are vulnerable to a single lost day below 9 average days (SMR, BLDP) |
| Three uncertain decisions | yes, one member each at most; labelled |
| YNDX to NBIS history gap; LB to BBWI for its own security | no (documentation) |
| Rename count (316 vs 337) and the 289 split | no (documentation correction) |

**Recommendation:** stop certifying the current 100-stock universe. Approve the measurement in
question 5 (steps a-b first) to decide whether the pool definition must be rebuilt as a new
dataset version.
