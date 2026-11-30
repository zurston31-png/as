# Provider evaluation plan: Sharadar first, CRSP quote second, Massive as fallback (revised)

Status: **for your approval. Nothing purchased, no account, no vendor contacted, no sample
requested, no dataset changed.** Every step that touches a vendor needs your approval, and any
account or contact is made by you.

The acceptance tests decide, not the brand. A vendor is chosen only after its **actual records**
pass our difficult cases.

**Changes in this revision (your review):**
1. All **59** decisions are rebuilt, not 3. The three uncertain decisions get extra focused
   analysis.
2. Every outcome is **PASS, CONDITIONAL or FAIL**. The hard failures are defined below, in
   advance, and cannot be waived by documenting them.
3. The 153 ended securities are **audited**. Unexplained disappearances are not treated as
   confirmed delistings.

## 1. Outcome classes (fixed before any vendor data is seen)

| Class | Meaning |
| --- | --- |
| **PASS** | the vendor's record agrees with ours, and where our record is confirmed, with the independent evidence too (a Form 25 date, an 8-K, an SEC cover page) |
| **CONDITIONAL** | a known limitation with a defensible, written treatment. Only allowed where the test row says `CONDITIONAL` |
| **FAIL** | a critical requirement not met. A FAIL is **never** turned into CONDITIONAL by documenting it |

**Hard failures**: any one of these rejects the vendor:

| # | Hard failure | Measured by |
| --- | --- | --- |
| H1 | **Missing delisted securities**: any ended security whose end is confirmed (a confirmed merger, bankruptcy or failure, or a Form 25 on file) absent from the vendor, or with a wrong delisting date (more than 3 sessions off) | D rows marked `FAIL`: 117 in all (97 have a Form 25, 87 have a confirmed event; most have both) |
| H2 | **Incorrect security identity**: one permanent id split across a rename, or two different securities merged under one id (ticker reuse) | all B (102) and C (36) rows |
| H3 | **Share classes not distinguished**: two classes of one company under one id, or an SEC-confirmed common class missing (AGM.A, GTN.A, JW.A, JW.B, LEN.B, TAP.A) | A rows marked `FAIL` |
| H4 | **Cannot reconstruct historical listings**: no dated listing and delisting history, or a month-end decision that cannot be rebuilt, or a rebuilt decision with a difference that has no traceable cause | all H rows (59) |
| H5 | **No unadjusted OHLCV and volume** | G category as a whole |
| H6 | **Unacceptable commercial licence**: no written permission for internal research by a business **and** for a paid product built on derived data (rankings, signals, membership), or personal-use only, or no right to keep delivered data for reproducing past results | the licence answers (section 5) |
| H7 | **Systematic type errors**: more than 2% of established types (ETF, ADR, partnership, preferred) disagree, since types decide eligibility | F category as a whole |

**A licence that permits internal research does not permit redistributing data through a paid
scanner.** H6 needs written permission for the paid-product use specifically. Display of raw data
in the product (a price on a chart) is a separate question.

**Acceptance:** zero hard failures. Every CONDITIONAL is written down with its treatment. Then
the SEC verification (section 4) must also pass.

## 2. The test set

`research/results/phase1m/difficult_cases.tsv`, **686 cases**, generated from stored data by
`scripts/difficult_cases.py`. Each row has:
- the symbols and dates;
- our permanent security id;
- the issuer **CIK**, **CUSIPs** and **FIGIs** where stored;
- what to verify, our record, the PASS criterion, and the class a mismatch falls into.

| Category | Cases | Mismatch is |
| --- | --- | --- |
| A share classes | 44 (7 pairs + the 37 rejected classes) | FAIL for the pairs and the 6 SEC-confirmed common classes; CONDITIONAL for the 31 of unknown type |
| B renames | 102 | FAIL |
| C ticker reuse | 36 | FAIL |
| D ended securities | 153 | FAIL where confirmed (see 3); CONDITIONAL where our own record is single-source or unexplained |
| E long gap (YNDX to NBIS) | 1 | CONDITIONAL (two ids are defensible) |
| F security types | 180 | CONDITIONAL per row; H7 as a whole |
| G raw bars | 107 (7 defect-day + 100 fixed-seed) | CONDITIONAL per row; H5 as a whole |
| H decisions | **59** (all) | FAIL |
| I uncertain decisions | 4 (focused: see 6) | CONDITIONAL |
| **Total** | **686** | 327 FAIL-class, 359 CONDITIONAL-class |

**Identifier caveats:**
- **Our security id** is our own permanent registry id.
- **CIKs** are the dated issuer on file (465 of the 579 rows with a security id).
- **CUSIPs** come from stored corporate actions (360).
- **FIGIs** come from stored OpenFIGI lookups made **by ticker in 2026** (537). For a renamed or
  reused ticker they may belong to the ticker's current holder, so they are a cross-check, not
  ground truth.

**Reproducibility** (`research/results/phase1m/reproducibility.txt`): the 100 bars are drawn with
seed 20261129 from a fixed ordering. Two runs gave byte-identical files:
- `difficult_cases.tsv`: sha256 2b854166…
- the raw sample values: sha256 12f70457…, kept **outside git** in `data/phase1m/sample_bar_values.tsv`.

## 3. The 153 ended securities, audited

`research/results/phase1m/ended_securities_audit.tsv` (script `scripts/ended_securities_audit.py`).
The earlier "83 mergers / 6 bankruptcies / 64 unexplained" was the modelling field `exit_type`,
not the evidence. Audited from the stored outcome, its confirmation status and the evidence rows:

| Event class | Count | With a Form 25 delisting notice | Mismatch is |
| --- | --- | --- | --- |
| Confirmed merger or acquisition (at least two sources) | 79 | 60 | FAIL |
| Merger or acquisition, single source | 25 | 16 | FAIL if a Form 25 is on file, else CONDITIONAL |
| Confirmed bankruptcy or failure | 8 | 7 | FAIL |
| Bankruptcy or failure, single source | 11 | 5 | FAIL if a Form 25 is on file, else CONDITIONAL |
| Redemption, single source | 2 | 2 | FAIL (Form 25 on file) |
| **Unexplained disappearance** | **19** | 7 | FAIL if a Form 25 is on file (the delisting is confirmed even though the reason is not), else CONDITIONAL. **Never treated as a confirmed delisting otherwise**; the vendor's reason is recorded as new evidence |
| Not a disappearance (trades again later, or a fragment) | 9 | 0 | CONDITIONAL: investigate if the vendor shows a permanent delisting |

**A confirmed delisting** means a Form 25 notice: 97 of 153. A merger confirmed by an 8-K and
Alpaca without a Form 25 is a confirmed event, not a confirmed delisting record.

## 4. The SEC verification stays separate

- **Built only from EDGAR:** cover-page XBRL for 10-K / 10-Q / 20-F / 40-F / 8-K (2019-2024),
  and Form 25 notices (2016-2024). It never uses the vendor's records.
- **Compared with the vendor only afterwards:** every registered common class and every delisting
  must appear in the vendor's master. Each miss is classified with the rules in section 1.
- **It catches securities neither we nor the vendor flagged.** It needs your approval for the SEC
  requests (fair-access rates).

## 5. Order of work

| Step | What | Needs from you | Cost |
| --- | --- | --- | --- |
| 1 | **Send Sharadar the questions below**, and get written answers | approval; you send them | none |
| 2 | If the answers do not already trigger H1-H7: **a Sharadar evaluation sample**, only if its terms allow evaluation, covering the 686 cases and all 59 decisions | approval; an account in your name; any key added by you as a credential (never in chat or git) | sample / trial terms |
| 3 | **A CRSP quote and licence terms** for the same use | approval; you contact CRSP | none |
| 4 | **Massive**, only if Sharadar has a hard failure or unworkable terms. Its own documented caveats (no permanent id that survives every change, experimental ticker events, older records without type) are tested against H2 and H7 | approval | per terms ($2,499/month listed for Stocks Business) |
| 5 | **The decision**: hard failures, CONDITIONAL list, licence and cost compared, and one source recommended | your decision | n/a |
| 6 | **The acquisition** (only after your approval): the listing master plus raw daily OHLCV, 2019-07 to 2024-12 | approval | per quote |
| 7 | **The rebuild** as a new dataset version, every audit rerun, and a decision-by-decision comparison with Stage 1.1 (protected datasets unchanged) | approval | none |

## 6. The three uncertain decisions (focused analysis)

| Decision | Stored member kept | Possible entrant | Day to check | What settles it |
| --- | --- | --- | --- | --- |
| 2021-11-30 | FDX | DASH | 2021-10-25 | DASH's full-day volume from a record independent of Alpaca's defect, then the decision recomputed |
| 2021-12-31 | TMUS | SPGI (and PANW in the conservative variant) | 2021-10-25 | the same for SPGI and PANW |
| 2022-04-29 | ATVI | AMC | 2022-03-08 | the same for AMC |

If the vendor shows the same defect on those days, the decisions stay uncertain and labelled. A
vendor's volume is evidence only if it is a full-day record, which the test checks against the
day's trade count and its neighbouring days.

## 7. Questions for Sharadar (exact wording, to send only after your approval)

1. **Permanent identifiers.**
   - Does each security keep one `permaticker` for its whole life, across every ticker change,
     name change, exchange move and share-class change?
   - Is a `permaticker` ever reused, or ever assigned to two securities?
2. **Historical ticker mapping.**
   - Can we get, for each `permaticker`, every ticker it used with start and end dates, so we can
     resolve which security a ticker meant on any date from 2016 to 2024?
   - How do you represent a ticker that a different company used earlier (for example META before
     2022, CTRA, FI, DOC)?
3. **Delisted coverage.**
   - Are all US-listed securities that delisted, went bankrupt or were acquired between 2016 and
     2024 in the tickers table, with their delisting date and reason?
   - Is there any period, exchange or security type where delisted coverage is incomplete?
4. **Point-in-time listings.**
   - Do `firstpricedate` and `lastpricedate` (or other fields) give listing and delisting dates?
   - Can we reconstruct exactly which securities were listed on NYSE, Nasdaq and NYSE American on
     any month-end since 2016?
5. **Share classes and types.**
   - Are secondary share classes (e.g. BRK.B, BF.B, LEN.B, UHAL.B) separate securities with
     their own `permaticker`?
   - What are all values of `category`, and how are ADRs, preferred shares, ETFs, warrants, units
     and rights identified?
6. **Prices.**
   - Are unadjusted (raw) daily open, high, low, close and volume available for 2016-2024, for
     active and delisted securities, in addition to adjusted prices?
   - Is the volume consolidated across all US venues?
7. **Licensing.**
   - Under which licence may a business (not an individual) use the data for internal research
     and backtesting?
   - May we offer a **paid product** whose outputs are derived from the data (rankings, signals,
     universe membership, performance statistics) without redistributing the raw data? What
     attribution is required?
   - **Is redistribution or display of any raw data in that product permitted**, and under which
     terms?
8. **Retention.** After a subscription ends, may we keep and use the data already delivered, to
   reproduce past results?
9. **Evaluation.** Is there an evaluation licence or sample for testing before purchase, and what
   may we do with results obtained under it?
10. **Price.** For (a) internal research only and (b) research plus a paid product built on
    derived data. Is a one-off historical purchase (2016-2024) possible?
