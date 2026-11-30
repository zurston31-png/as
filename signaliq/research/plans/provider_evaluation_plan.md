# Vendor evaluation package (final, for your approval)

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

Supporting files are in `research/results/phase1m/`. **Verification:** `verify_package.txt`, 22 of
22 checks passed.

## 1. Outcome classes and hard failures (fixed before any vendor data is seen)

| Class | Meaning |
| --- | --- |
| **PASS** | the vendor's record agrees with ours, and, where ours is confirmed, with the independent evidence too (a Form 25, an 8-K, an SEC cover page) |
| **CONDITIONAL** | a known limitation with a defensible, written treatment. Allowed only where the test row says `CONDITIONAL` |
| **FAIL** | a critical requirement not met. **Never** turned into CONDITIONAL by documenting it |

**Hard failures**: any one rejects the vendor, **whatever its accuracy elsewhere**:

| # | Hard failure |
| --- | --- |
| H1 | **Missing delisted securities**: any of the 117 ended securities whose end is confirmed (a confirmed event or a Form 25) absent, or with a last trading date or official delisting date outside the rules of `acceptance_threshold_rationale.md` section 3 |
| H2 | **Distinct companies merged, or one security split**: one id across two different securities (ticker reuse, C rows), or one security broken into two ids across a rename (B rows) |
| H3 | **Distinct share classes merged**: two classes of one company under one id, or a share class missing among the 7 pairs or the 6 SEC-confirmed common classes (AGM.A, GTN.A, JW.A, JW.B, LEN.B, TAP.A) |
| H4 | **No historical reconstruction**: no dated listing and delisting history; any of the 59 decisions that cannot be rebuilt; or a rebuilt decision with a difference that has no traceable cause |
| H5 | **No unadjusted daily OHLCV and volume** |
| H6 | **Unacceptable licence**: no written permission for a business's internal research **and** for a paid product built on derived data; personal use only; or no right to keep delivered data for reproducing past results. **A licence for internal research does not permit redistributing data through a paid scanner.** That use needs its own written permission |
| H7 | **A type category below its minimum** (section 2) |

**H2 and H3 override any accuracy rate.** A vendor that merges distinct share classes or distinct
companies cannot pass, even with type accuracy above 98%.

**Acceptance:** zero hard failures. Every CONDITIONAL is written down with its treatment. Then the
SEC verification (section 6) must also pass.

## 2. Security-type thresholds: denominators and weighting

> **Superseded in detail by `acceptance_threshold_rationale.md` (revision 2)**, which prevails where they differ:
> - the 303 membership-relevant commons get 100% and the other 510 get 99%;
> - 47 large ADRs, ETFs and unknown-type securities are shown capable of entering and are
>   zero-tolerance; 29 are plausible only, investigated individually;
> - the ADR rate is a screen;
> - there are five separate delisting fields, each compared only with its own event (no windows);
> - there is no price or volume tolerance where membership is at stake;
> - UNRESOLVED is never a pass;
> - the concise rules are R1-R15.

The old "more than 2% of established types" rule is replaced by these:

- **No pooled average.** Each category is judged on its own; a category below its minimum is a
  hard failure (H7), whatever the others score.
- **Errors are counted per security, unweighted, within a category.** Critical subsets have zero
  tolerance.
- **A disagreement counts as the vendor's error only where our type is independently confirmed**
  (two or more agreeing sources, or resolved by the documented rules).
- **Where our type rests on a single source, a disagreement is recorded and settled with SEC
  evidence.** If the vendor proves right, that is a finding about our data and is reported.

| Category | Denominator (from our data) | Minimum agreement | Below minimum |
| --- | --- | --- | --- |
| **Every security that was ever a member** (critical) | **208** securities, all common stock, all confirmed | **100%**. A vendor that types a member as non-common must be shown wrong by SEC evidence, or our membership is wrong and that is reported | FAIL |
| **Common stock**, confirmed or resolved | **813** | **99%** (at most 8 disagreements, each investigated) | FAIL |
| **ADR**, confirmed or resolved | **36** | **97%** (at most 1) | FAIL |
| **ETF** | 94 (2 confirmed, 92 single-source) | no percentage on a single-source base. **Critical direction: any of our ETFs that the vendor types as common stock** is investigated with SEC evidence; a confirmed vendor error is a FAIL, since it would admit a fund to the universe | FAIL in the critical direction |
| **Preferred, partnership** | 3 (single-source) | recorded; settled with SEC evidence | recorded |
| **Share classes** | the 7 pairs, the 6 SEC-confirmed common classes, and every class pair the SEC verification finds | **100% distinguished** (H3) | FAIL |
| **Unknown** (ours) | 21 | not scored; any vendor type is new evidence | n/a |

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

These are different facts and are recorded separately (`ended_securities_audit.tsv` keeps the
event class **and** the evidence sources for each security):

| Term | What it is | Evidence that establishes it |
| --- | --- | --- |
| **Trading cessation** | the last session with a real trade in our data | our daily bars |
| **Form 25 withdrawal** | the exchange's formal withdrawal of the class from listing and registration | an SEC Form 25 notice (97 of 153). It confirms the delisting, **not the economic reason** |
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

**97 have a Form 25** (in every class except the last).

## 5. The test set

`difficult_cases.tsv`: **686 cases**, generated by `scripts/difficult_cases.py`. Each row has the
symbols, dates, our security id, CIK, CUSIPs and `figi_by_ticker` where stored; what to verify;
our record; the PASS criterion; and the class a mismatch falls into.

| Category | Cases | Mismatch is |
| --- | --- | --- |
| A share classes | 44 (7 pairs + 37 rejected classes) | FAIL for the pairs and the 6 SEC-confirmed classes (13); CONDITIONAL for 31 of unknown type |
| B renames | 102 | FAIL |
| C ticker reuse | 36 | FAIL |
| D ended securities | 153 | FAIL for 117 (confirmed event or Form 25); CONDITIONAL for 36 |
| E long gap (YNDX to NBIS) | 1 | CONDITIONAL |
| F security types | 180 | per section 2 |
| G raw bars | 107 (7 defect-day + 100 fixed-seed) | CONDITIONAL per row; H5 as a whole |
| H decisions | **59, all** | FAIL |
| I uncertain decisions | 4 (DASH, SPGI, AMC, and PANW as the conservative variant's second candidate) | CONDITIONAL |
| **Total** | **686** | **327 FAIL-class, 359 CONDITIONAL-class** |

**Reproducible:**
- The 100 bars are drawn with seed 20261129 from a fixed ordering. A regeneration is
  byte-identical.
- `difficult_cases.tsv`: sha256 `74543e00…`.
- Raw sample values: sha256 `12f70457…`, kept outside git in `data/phase1m/sample_bar_values.tsv`
  (verified not tracked).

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
   - For each date field you provide, which event does it record: the last exchange trading day,
     the Form 25 filing date, the delisting effective date, the end of OTC trading, or an internal
     inactive date?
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
| **Three uncertain decisions** (2021-11-30, 2021-12-31, 2022-04-29) | labelled in every report; settled only by an independent full-day record |
| **Missing CIKs** (`missing_cik_audit.tsv`) | **88 securities (114 test rows), all unresolved from stored evidence; none invented.** 73 ETFs (issuers were never resolved for funds), 10 of unknown type, 1 ADR (BEKE), and 4 common stocks: DD (old DuPont, ended 2017 before the first decision), FRC and SBNY (failed banks, 2023; US banks often file with their bank regulator rather than the SEC, a public-knowledge explanation, not stored evidence) and SMCI (a 2016-2018 fragment). **None was ever a member.** SEC's current list has a lead for 12, recorded as a lead only |
| **Unexplained disappearances** | 19 (7 with a Form 25: delisting confirmed, reason unknown) |
| **Single-source events** | 25 mergers, 11 bankruptcies or failures, 2 redemptions |
| **Types resting on one source** | 92 ETFs, 26 ADRs, 43 common, 3 preferred or partnership; 21 unknown |
| **Defect days** | 2021-10-25 and 2022-03-08 unrepaired; K 2018-03-26 likely a defect, unconfirmed |
| **Completeness conditions within the pool** | 14 PASS, 42 CONDITIONAL, 3 UNRESOLVED (Phase 1l) |
| **Independent source** | none yet; this package is how one would be chosen |
| **External backup** | not started (waiting for your setup) |
| **Vendor facts** | your documentation check is the basis. This session could not open the vendors' pages; every price and licence term needs written confirmation |
