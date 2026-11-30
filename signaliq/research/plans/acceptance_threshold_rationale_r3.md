# Acceptance threshold rationale (revision 3: for review; the freeze is NOT active)

**Changes from revision 2.** Revision 2 (`acceptance_threshold_rationale.md`) is kept unchanged.
Four defects were found by the Phase 1m technical review (`research/results/phase1m/rules_review.md`):

- **D1 (R1):** the effective date (field 3) was a gating comparison, but the stored notices confirm
  it for only **4 of 97** delisted securities. The other 93 dates are calculated, and one notice
  (RSX) shows the calculation can be a day off. R1 now gates only on fields 1 and 2, plus field 3
  where the notice states it.
- **D2 (R9, R10):** unresolved disagreements neither blocked acceptance nor counted, so a vendor
  could pass with many unsettled disagreements. They now count as errors until resolved.
- **D3:** the SEC verification was required for acceptance but had no rule. It is now **R16**.
- **D4 (R13):** a systematic price or volume definition difference had no outcome. If the vendor
  cannot document it, it is now UNRESOLVED and blocks acceptance.

Every number is measured from stored data:
- `research/results/phase1m/threshold_evidence.txt` (bounds, Form 25 gaps, the 303 set);
- `research/results/phase1m/threshold_evidence_v2.txt` (the 76 split, cutoff sensitivity).

**The freeze stays a candidate until you approve it explicitly** (section 7).

**What the checks so far show:** the package's checks show the test set is reproducible and
internally consistent, and the 994 tests show the software passes its current tests. **Neither
shows the historical universe is complete or accurate.** Only independent data can, and these
rules decide whether a source qualifies.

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
3. **Four outcomes:**
   - **PASS:** agrees, and is confirmed by independent evidence where our record is confirmed.
   - **CONDITIONAL:** a known limitation with a written, defensible treatment, only where the
     rules allow it.
   - **FAIL:** a critical requirement not met.
   - **UNRESOLVED:** no independent evidence settles it. **UNRESOLVED is never a pass.**
4. **Thresholds apply only to independently confirmed cases.** A single-source case is never
   scored for or against the vendor: it is investigated, and is PASS, FAIL (if independent
   evidence shows the vendor wrong) or UNRESOLVED.
5. **Where an error can change the universe, the tolerance is zero.**
6. **A pass on a small sample is a screen, not a proof.** Each threshold states what a pass proves
   (exact 95% upper bound on the true error rate).
7. **Passing the test cases validates those cases only,** not the completeness of the whole
   historical universe. Completeness comes from the 59 rebuilds plus the SEC layer, and is reported
   as such.

## 2. Types

### The 76 large non-common securities, split by evidence

The test: their own 63-session median (stored Alpaca SIP raw bars) against each decision's
cutoffs.

| Group | Count | Evidence | Rule |
| --- | --- | --- | --- |
| **Shown capable of entering the top 100** | **47**: 18 ADRs (BABA 59 decisions, TSM 55, PDD 46, ASML 38, NIO 34, JD 30, SE 21, BIDU 16, ARM 9, BNTX 6, VALE 5, FUTU 4, BILI 3, XPEV 3, AZN 2, LK 2, LI 2, NVO 1); 28 ETFs (DIA, GLD, QQQ, SPY, TQQQ 59 each; SQQQ 57; SMH 53; JNK 49; SPXL 41; SOXL 40; XOP 34; VXX 27; SOXS 25; TNA 25; UVXY 23; BIL 19; SLV 16; SOXX 13; SPXS 10; SH 9; NVDL 7; UPRO 6; EWJ 5; SPXU 5; IBIT 5; SDS 3; MDY 2; TZA 2); 1 of unknown type (TVIX, 4) | stored volume reached the actual 100th member's median at those decisions, **and** every other eligibility condition held (a trade and a raw close of at least $5 on the decision day, 126 sessions of history, 50 active sessions in the window). Only the type keeps them out | **Zero tolerance.** If the vendor types one as common stock: FAIL if independent evidence shows the vendor is wrong; UNRESOLVED if no independent evidence exists. **Never accepted on the vendor's word** |
| **Plausible candidates only** | **29**: 9 ADRs (BP, GOTU, JMIA, NTES, PBR, SHEL, TAL, TME, VIPS), 18 ETFs (BOIL, FBTC, FNGU, IAU, IBB, IGV, IJH, IJR, LABU, NUGT, PSQ, QLD, SDOW, SSO, TMF, UDOW, USO; plus GBTC, whose volume reached the 100th member but which failed another eligibility condition), 2 of unknown type (CRH, UGAZ) | reached the 150th eligible rank, never the 100th member (best 0.71-0.98x), or failed another condition | **Investigated individually.** A type disagreement is settled by independent evidence. It is **not described as a membership threat**; its effect, if any, appears in the rebuild of the decisions (section 4) |

**Review of the 47** (`research/results/phase1m/critical_47_review.tsv`; the original list is kept
unchanged):
- **All 47 are capable at one or more decisions whose window holds no defect day and no repaired
  day,** so none depends only on a defect-affected window: 0 conditional, 0 unresolved.
- **This is Alpaca's data, not independent validation.** A known defect only lowers a median, so
  it cannot invent capability, but undetected partial losses cannot be excluded.
- **Independent volume evidence exists for SPY only:** IEX's own exchange volume alone, a strict
  lower bound on consolidated volume, reaches the 100th member at 21 of 59 decisions. For QQQ,
  IEX volume stays below the line, which as a lower bound proves nothing. **For the other 45, no
  independent volume evidence is stored.**

### The other type rules

| Category | n (confirmed) | Rule | What a pass proves (95% upper bound on error) |
| --- | --- | --- | --- |
| **Membership-relevant common stocks** (208 ever members + 95 ranked 101-150) | **303** | **100%**. Each disagreement settled independently: vendor wrong = FAIL; we are wrong = a reported membership correction; no evidence = UNRESOLVED | 0 errors in 208 members: 1.43% |
| **Other confirmed common stocks** | **510** | **99%**: at most 5 confirmed vendor errors (each investigated) | 0 errors: 0.59%; 5 errors: 2.05% |
| **Confirmed ADRs** (outside the 47) | 36 confirmed in all | **97%: a screen only.** Not reported as evidence of accurate ADR typing | 0 errors: 7.98%; 1 error: 12.51% |
| **ETFs** (outside the 47) | 2 confirmed, 92 single-source | no rate; each disagreement settled individually | n/a |
| **Share classes** | 13, extended by every pair the SEC layer finds | **100% distinguished**. A merged class is a FAIL (identity) | 0 errors in 13: 20.58%. Too small to prove anything alone, hence an identity rule plus the SEC extension |
| **Our unknown types** | 21 (18 outside the 47) | not scored; the vendor's type is recorded, then settled independently | n/a |

**Identity errors (merged companies or share classes, or a security split across a rename) are a
FAIL at any accuracy.** They are never part of a type rate.

## 3. Delisting: five separate fields, each compared only with its own event

**No broad window may excuse a mismatch on a different event.** The vendor must state which event
each of its date fields means. A field whose meaning is not documented is **UNRESOLVED**, never
matched to whichever date is closest.

| Field | Definition | Our independent reference | How it is verified | Comparison |
| --- | --- | --- | --- | --- |
| **1. Last exchange trading date** | the last session with a regular-way trade on a US exchange | our last session with a real trade in the consolidated SIP bars (stored) | the SIP record is independent of the vendor. Where the vendor's date differs, the exchange's suspension or delisting notice (SEC filing, Form 25 text) is checked | **exact** (0 sessions). Earlier than ours: FAIL for the 117 confirmed ended securities (it would drop real trading from a window). Later than ours: must be explained by field 4, else FAIL. No independent evidence either way: UNRESOLVED |
| **2. Form 25 filing date** | the date the exchange filed Form 25 with the SEC | the Form 25 filing in EDGAR (stored for 97 of 153: `exit_evidence`) | EDGAR's filing record | **exact**, if the vendor states its date is the filing date |
| **3. Form 25 effective date** | the date the removal from listing takes effect | **only where the notice states it: 4 of 97** (BBBY 2023-07-20, SIVB 2023-05-12, SPWR 2024-09-30, RSX 2023-01-23). For the other 93 it is **calculated** (filing + 10 days, Rule 12d2-2(d)(1)) and **never treated as verified**. RSX shows the calculation can be off by a weekend roll | the notice text (`form25_review.tsv`) | **exact, for the 4 confirmed only.** For the 93 calculated cases the vendor's effective date is recorded, not scored, and never used for a FAIL |
| **4. OTC trading period** | trading after exchange delisting, on OTC markets | **none stored**: the consolidated SIP covers exchange-listed trading, not OTC | only independent OTC data | a vendor's OTC period is **UNRESOLVED** unless independently confirmed. It can explain a later field 1 only once confirmed |
| **5. Vendor inactive date** | when the vendor marked the security inactive | none: an administrative date | consistency only: not before the vendor's own last price date | never compared with our data, never used as evidence of a market event |

**Changes from revision 1:**
- **Withdrawn:** the "within the filing-to-effective window" rule (it let a date for one event pass
  for another) and the 10-session rule for cases without a Form 25.
- **Without a Form 25:** field 1 is compared exactly, and the official delisting date is
  UNRESOLVED unless independent official evidence exists.

**Measured context:** the gap from our last trade to the Form 25 filing, for the 97 with a notice,
is median 1 session, 90th percentile 15, maximum 54. These are different events. That is why each
is compared only with itself.

## 4. Price and volume tolerances, and the cutoff

**Measured:** at the 59 decisions, the gap between the 100th and 101st median is:
- minimum 0.017% (2020-11-30, 2022-09-30), 10th percentile 0.057%, median 0.469%, maximum 2.66%.

| Shift in one security's median | Decisions where it could swap ranks 100 and 101 |
| --- | --- |
| 0.5% | 32 of 59 |
| 2% | 57 of 59 |
| 2.5% (both tolerances together) | 58 of 59 |

**So no tolerance is acceptable where membership is at stake.**

| Use | Rule | Why |
| --- | --- | --- |
| **Membership decisions** (all 59, H4) | **no tolerance.** The decision is rebuilt from the vendor's listings and raw bars with our rule. **Every member difference is traced to the exact bars or listings that cause it.** Then the right value is settled by independent evidence: vendor wrong = FAIL; we are wrong = a reported correction; no evidence = the decision is **UNRESOLVED** for that member | a 0.02% data difference can change a member. A tolerance would hide exactly the errors that matter |
| **The 100 random bars** (G; a data-definition screen, not a membership test) | close within **0.5%**, volume within **2%**. Any mismatch beyond that is investigated as a possible definition difference: official closing auction price vs last sale; whether odd lots, late or corrected trades count; consolidated vs primary-venue volume. **The bars inside the tolerance still enter the rebuilds with their exact values** | the screen only flags systematic definition differences, so we know what the vendor's numbers mean before the rebuilds. These are **not measured** vendor norms: no second source is stored to measure them. If the vendor's definitions differ, they are documented, and the rebuild shows whether membership changes |
| **Comparison conditions** | identical sessions (the exchange calendar used by the membership rule), the same session definition (regular-hours daily bars), consolidated volume, **unadjusted** prices on both sides | the vendor must state its session, venue and adjustment conventions. Undocumented conventions mean UNRESOLVED |

**Expectation to state plainly:** because the cutoff is this fragile, an honest rebuild will
probably show marginal member differences at some decisions that no independent source can
settle. Those decisions are reported **UNRESOLVED at the margin**. They do not count as a vendor
FAIL, and they do not pass.

## 5. Concise acceptance rules

| # | Rule | Denominator | Threshold | Result if not met |
| --- | --- | --- | --- | --- |
| R1 | Confirmed ended securities present; field 1 (last exchange trading date) exact against our SIP record; field 2 (Form 25 filing date) exact against EDGAR, where the vendor gives it; field 3 exact **only for the 4 notices that state it** | 117 present / 117 field 1 / 97 field 2 / **4** field 3 | 100% | FAIL. UNRESOLVED where no independent evidence. Calculated effective dates are never a reference |
| R2 | Renames: one id across each change | 102 | 100% | FAIL |
| R3 | Ticker reuse: each ticker-date attributed to the right security | 36 | 100% | FAIL |
| R4 | Share classes kept separate, SEC-confirmed classes present | 13 + every pair the SEC layer finds | 100% | FAIL |
| R5 | All 59 decisions rebuilt, every member difference traced to bars or listings | 59 | 100% rebuilt and traced | FAIL if not rebuilt or not traced; a traced difference with no independent evidence = UNRESOLVED |
| R6 | Membership-relevant common stocks typed common | 303 | 100% | FAIL (vendor wrong) / correction (we are wrong) / UNRESOLVED |
| R7 | Large non-common securities not typed common | 47 shown capable | 0 vendor errors | FAIL / UNRESOLVED |
| R8 | Plausible large non-common securities | 29 | investigated individually | effect via R5 |
| R9 | Other confirmed common stocks | 510 | 99%: at most 5 errors, **counting unresolved disagreements as errors until resolved** | FAIL |
| R10 | Confirmed ADRs (screen) | 36 | 97%: at most 1 error, **counting unresolved disagreements as errors until resolved** | FAIL; a pass is not proof |
| R11 | ETFs, preferred, partnership, our unknown types | 94 + 3 + 21 | no rate; each settled independently | PASS / FAIL / UNRESOLVED per case |
| R12 | Unadjusted daily OHLCV and volume available | n/a | required | FAIL |
| R13 | Random-bar screen | 100 | 0.5% close, 2% volume | investigated; never a membership tolerance. **A systematic difference (the same direction across the sample) that the vendor cannot document is UNRESOLVED and blocks acceptance** |
| R14 | Licence: business research, a paid product on derived data, retention | n/a | written permission | FAIL |
| R15 | Every disagreement | all | investigated individually, written down | an uninvestigated disagreement makes the evaluation incomplete |
| R16 | SEC verification (built only from EDGAR, compared afterwards): every common class on 2019-2024 SEC cover pages present as a separate security; every 2016-2024 Form 25 delisting present | every registered class and notice EDGAR yields | 100% | FAIL (missing); UNRESOLVED where the class or notice cannot be matched with confidence |

**Accepted** = zero FAIL, every CONDITIONAL written down, and the SEC layer passed. **Every
UNRESOLVED case is listed.** An UNRESOLVED case in R1-R7, R13 (systematic) or R16 blocks
acceptance until it is resolved or you decide that case explicitly, in writing.

## 6. Unresolved-case treatment

- UNRESOLVED is a result of its own, **never counted as a pass**.
- An UNRESOLVED case in a zero-tolerance rule (R1-R7) blocks acceptance until resolved or until
  you decide it case by case. Each such decision is recorded with its reason.
- Decisions with UNRESOLVED marginal members are labelled in every report, like the three
  uncertain decisions today.

## 7. Freeze: candidate, not active

`acceptance_rules_frozen.txt` lists the files the freeze covers and their sha256:
- this rationale;
- the evaluation package;
- the test set;
- the verification script;
- the test-set generator.

`verify_package.py` checks them on every run.

**The freeze becomes active only on your explicit approval.** After that, a frozen file is never
modified in place. A change is a new, dated version with its reason, made before any vendor result
is seen, and the vendor report names the version it was judged by.
