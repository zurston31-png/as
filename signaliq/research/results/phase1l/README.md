# Phase 1l: audit gaps, and a structural flaw in the universe definition

Scope as instructed: stored data only.
- **No external requests and no database changes.** No credentials were accessed: the four backup
  variable names were checked, and all are unset.
- **No Stage 2, no expansion.**
- **None of the 37 symbols below was excluded or added,** and the historical universe was not
  changed.

## Summary

| | |
| --- | --- |
| **Proven** | The candidate pool admits only `^[A-Z]{1,5}$`, so no dotted ticker was ever considered (0 in daily bars, candidates and monthly bars). The pool's own stored sources name **1,391** tickers that this rule rejected, **37** of them in share-class form, including BRK.B. Stored filings name 6 of the 37 as common stock and 3 as ADRs. Dated stored evidence places at least one of the 37 in the listing period of every one of the 59 decisions |
| **Unknown** | Whether any of the 37 had a 63-session median at or above the 100th member's, at any decision: **no market data for any of them is stored**. How many share classes, and plain tickers, the pool's sources never named (they include no complete historical listing). Most of the 37's types |
| **Not demonstrated** | Any change to actual membership. **0 decisions have a demonstrated membership change** |
| **Needed next** | Monthly bars for the 37, then a survivorship-aware listing source (section 5). Nothing requested |

**The universe is not complete-proven.** The 59 decisions are **universe-definition unresolved**:
completeness cannot be proven. That does not mean their membership is wrong.

## 1. The flaw

The pool filter is `PLAIN_TICKER = ^[A-Z]{1,5}$` (`app/universe/batch.py`), applied in
`app/universe/stage.py` (`build_pool`).
- **The same rule is used in two more places:** rename linking (`pipeline.py` line 215) and
  evidence handling (`evidence.py` line 914).
- **The pool's own stored sources named these classes:** the stored Wikidata listing query
  includes BRK.A, BRK.B, BF.B, RDS.A, RDS.B, UHAL.B, FCE.A and FCE.B. The rule dropped them.
- **No plan, threshold or result file mentions the exclusion.** It sits above everything audited
  since Phase 1f: those audits checked the pool as built, not the pool's definition.

## 2. The 37 suspected share classes (item 2)

Full table, with each class's sources, every Alpaca action involving it (ticker changes, splits,
mergers), its SEC listing today, the stored SEC passages and its plain sibling's status in our
data: **`share_classes.txt`**. Dated evidence: **`listing_evidence_spans.txt`**.

**How the 37 were found** (`excluded_tickers.txt`): the pool's sources name 1,391 tickers that
the rule rejected:
- 556 preferred;
- 400 warrants;
- 95 units;
- 55 rights;
- 69 when-issued;
- 10 called;
- 102 CUSIP-style identifiers;
- 63 other or 6+ letters;
- 41 in the X.A / X.B form.

Four of the 41 are not share classes: ABVE.W, ARTE.W and GATE.W (warrants) and ALP.Q (a
bankruptcy suffix).

| Stored type evidence | Count | Tickers |
| --- | --- | --- |
| Filing names it as **Class X common stock** | 6 | AGM.A (2019 10-Q cover), GTN.A (2021 10-K, XBRL CommonClassA), JW.A, JW.B (2019 10-K cover), LEN.B (2019 8-K cover), TAP.A (2022 proxy) |
| Filing uses **ADR / depositary / preferred** wording | 3 | CIG.C (2019 20-F), PBR.A (2020 20-F), RDS.A (2017 N-CSRS: "NYSE ADR: RDS/A") |
| Filing mentions it, type not stated | 8 | BH.A, BRK.A, **BRK.B**, CBS.A, FCE.A, MKC.V, MOG.A, UHAL.B |
| Only SEC's search index lists it among the company's current tickers | 10 | AKO.A, AKO.B, BF.A, BF.B, BIO.B, GEF.B, HEI.A, HVT.A, MOG.B, WSO.B |
| Only the pool's sources name it | 10 | ATH.A, BNRE.A, BWL.A, CRD.A, CRD.B, FCE.B, OAK.A, OAK.B, OIBR.C, RDS.B |

- **These are classes of stored evidence, not a type resolution.** The project's type rules
  (`app/universe/sectypes`) never ran on any of the 37.
- **Ticker changes recorded by Alpaca:**
  - CBS.A (name change 2020-01-10);
  - JW.A and JW.B (2022-04-01);
  - BNRE.A (2024-08-30);
  - UHALB to UHAL.B (2022-12-19, same CUSIP);
  - BWL.A (cash merger 2021-08-16);
  - BF.A / BF.B, HEI.A, MKC.V and CIG.C splits;
  - OIBR.C (reverse split 2016).
- **37 is a lower bound.** The sources are SEC's list (survivors only, fetched 2026-11-24),
  Alpaca's 2016-2024 corporate actions (a ticker appears only with an action) and Wikidata (19
  dotted tickers).

## 3. The SEC-cache scans (item 1 of your list)

Both scans read **every** stored SEC-cache answer: 59,007 answers, 20.44 GB, none undecodable.
Each answer was streamed to `grep -F`. The scan outputs hold excerpts of stored responses, so they
stay out of this public repository, under `data/phase1l_scans/` (sha256 in `scan_files_sha256.txt`);
the derived tables are committed.

**CUSIP scan** (`data/phase1l_scans/cusip_scan.json`), for the 316 rename targets' 375 CUSIPs:

| Result | |
| --- | --- |
| CUSIPs searched / found anywhere | 375 / 375. Every one is in Alpaca's own corporate-action records, which is where they came from, so this is not evidence |
| Found in an independent stored source | **2** |
| 37733W105 (GSK -> GSK.WI) | two 13F holdings tables: "Glaxosmithkline Plc ADR, SPONSORED ADR". **Verified: ADR, not common** |
| 387437114 (GRP.U) | only inside an ISIN-based file name in a submissions index (`ca3874371147_…`). Not type evidence |
| Not found outside Alpaca's records | 373 |

**Share-class ticker scan** (`data/phase1l_scans/share_class_scan.json`): the 37 tickers in the spellings filings use
(X.Y, X-Y, X/Y, whole-word). All 37 occur somewhere. Once SEC's ticker lists and the pool's
source records are set aside, the evidence classes are as in section 2.

**Coverage limits:**
- **The SEC cache was built for the batch's own evidence** (issuers, cover pages, delistings), not
  for these companies. Most of these instruments' filings are not in it.
- **A CUSIP printed without its check digit, or with spaces, is not matched.**
- **EDGAR full-text search results attach a company's current tickers to old filings.** They show
  that a class exists, not its type or listing dates, and are never used for dating.
- **The first CUSIP scan** (Python regular expressions) was too slow and was stopped. The
  `grep -F` rewrite read the same 59,007 answers in 2 minutes 17 seconds.

## 4. The 59 decisions: three different statements (item 4)

| Category | Decisions | What it means |
| --- | --- | --- |
| **Universe-definition unresolved** | **59** | completeness cannot be proven: the pool definition excluded every dotted ticker, and its sources include no complete historical listing |
| **Potentially affected** (an excluded share class with dated stored evidence of being listed then) | **59** | for each decision, at least one of the 37 has stored dated evidence on both sides of it (`listing_evidence_spans.txt`). This **assumes continuous listing between the evidence dates**, which stored data does not prove. For example, BRK.B: a 2019 filing and SEC's 2026 list span all 59. Volume is unknown, so this says nothing about whether it would have been a member |
| **Membership change demonstrated** | **0** | no excluded security has stored market data, so none can be shown to reach any decision's 100th member |

**Within the pool as built** (the Phase 1j-1k audit), `decision_status_phase1l.txt`:

| Status | Decisions |
| --- | --- |
| PASS | 14 |
| CONDITIONAL | 42 |
| UNRESOLVED (membership) | 3: 2021-11-30, 2021-12-31, 2022-04-29 |

**2020-08-31 is not PASS** (section 6). The three uncertain decisions stay flagged in every report
that shows membership.

## 5. What data a survivorship-aware universe needs (item 5)

Nothing has been requested.

| # | Need | Why | Candidate source (to be chosen) |
| --- | --- | --- | --- |
| 1 | **A point-in-time listing master, 2016-2024**: every US-listed security with listing and delisting dates, share class and security type, **including delisted securities** | the pool's sources are survivors (SEC's list), action-driven (Alpaca) or sparse (Wikidata); none proves coverage | EDGAR cover-page data per filing: since 2019, 10-K / 10-Q / 20-F / 8-K covers carry each registered class's title, ticker and exchange in XBRL (`dei:TradingSymbol`, `dei:Security12bTitle`). Filings stay on EDGAR after delisting, so delisted registrants are included. Form 25 delisting notices (the project already has Form 25 cross-check code). Historical exchange symbol directories, or a provider's inactive-asset list with listing dates |
| 2 | **Monthly SIP raw bars 2016-2024 for every listing in (1) not yet in the pool**, starting with the 37 share classes (about one request of up to 100 symbols, a few pages) | to screen and bound them exactly as the existing pool was | Alpaca, as before (`asof="-"`, literal tickers) |
| 3 | **Daily SIP raw bars** for each security whose screen rank or bound reaches the cutoff | to compute its exact median and membership | Alpaca |
| 4 | **Type evidence** for each security that receives daily data | the rule admits only common stock, resolved from evidence | the existing sources (SEC cover pages, OpenFIGI, Wikidata) |
| 5 | **The pool rule changed**: admit Alpaca's share-class format (`^[A-Z]{1,5}(\.[A-Z])?$`), let type evidence decide, keep identifiers out, and change rename linking and evidence handling with it | the rule, not the data, caused the exclusion | code change, reviewed |
| 6 | **A rebuild as a new dataset version** (Stage 1.1, the hybrid and every archive unchanged), then every audit rerun: completeness, G1/G3, uncertainty, look-ahead B2/B3 | the result must be comparable and reproducible | n/a |

**Without step 1, the correction would remove the known flaw but would not prove completeness.**
Steps 2-4 for the 37 alone are survivorship-biased: today's survivors are over-represented.

## 6. Independent review of the PASS decisions

`scripts/independent_pass_review.py` uses Phase 1k's independent exact bound, with its own rename
chain, eligibility tests and allowances.
- **14 of the 15 hold.**
- **2020-08-31 fails:** DBX reaches 1.001 of the cutoff with 9 days lost in every month.
- **Cause:** the Phase 1k classifier read the breakpoint from printed text with one decimal,
  where 8.978 showed as "9.0". `precise_breakpoints.txt` recomputes every breakpoint at full
  precision. One other value rounds to 9.0 (RJF, 9.0495), and it correctly clears 9.

## 7. Ticker-change reconciliation and the rename targets

`ticker_change_reconciliation.md` keeps these apart:
- **LB to BBWI:** a rename record missing from Alpaca's pool. It matters for the method; its own
  security has daily data.
- **YNDX to NBIS:** a 665-session trading-history gap, in no member's window.

**Rename targets** (`rename_targets_evidence.txt`): 316 distinct (Phase 1k's 337 counted
duplicate records).
- **289 by symbol form only:** 83 preferred, 10 called, 155 warrant, 33 right, 8 unit. Phase 1k's
  "314" was miscounted.
- **18 CUSIP-style identifiers.**
- **9 plain-form:**
  - 6 are the same instrument as a pool ticker (3 when-issued tickers of pool companies, UHAL.B,
    HCDIPQ, CORRLQ);
  - 2 are unresolved (AT1P, and VTS.WI, which Alpaca records as a rename from BRMK.WS);
  - 1, GSK.WI, is verified as an ADR (section 3).
- **They are a subset of the same format exclusion.**

## 8. Checks (item 8)

| Check | Result |
| --- | --- |
| External requests / database changes / credentials | none / none / not accessed |
| Protected data (`protected_data_check.txt`) | **PASS**: all protected databases and the hybrid (7357aa5f…) unchanged; IEX 15,861 bars, e66890e79788fc78; Strategy A 13 of 13; Stage 1.1 21 of 21 tables |
| Tests | **994 passed** |
| Lint | clean, except the pre-existing findings in `tests/test_validation.py` |
| Report consistency | `report_consistency.txt`: every count in this report recomputed from the result files |
