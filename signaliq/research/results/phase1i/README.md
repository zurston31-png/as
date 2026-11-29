# Phase 1i results: preparation only

Scope as instructed: stored data only, **no data requests, no database changes, no universe
expansion**. The K request was reviewed, not sent. The backup waits for your setup; no credential
was accessed (variable names checked only, all four unset).

The universe is **not** described as completeness-proven or survivorship-safe. The status of
each decision is below, with the assumption it rests on.

> **Phase 1j:** the strict median bound in `research/results/phase1j/` supersedes the 9-day screening below (no possible entrant at 9-15 days; DRIP cleared without any type assumption).

## 1. The completeness allowance

### Is 3 average days defensible? No.

Script: `scripts/day_size_on_defect_days.py`. Output: `day_size_on_defect_days.txt`.

On each defect date, about half the liquid securities kept an intact bar. Their volume that day,
divided by their own average daily volume that month, shows how large a full day was on that
date:

| Date | Intact bars | Median | 99th percentile | Maximum | Above 3 days |
| --- | --- | --- | --- | --- | --- |
| 2021-04-19 | 882 | 0.87 | 2.24 | **8.77** (LSCC) | 0.5% |
| 2021-10-25 | 442 | 0.81 | 3.38 | **7.67** (INPX) | 1.1% |
| 2022-03-08 | 403 | 1.19 | 3.36 | **5.33** (CEI) | 1.5% |

2022-03-08 was heavy across the board (9.2% of intact bars were above 2 days, against 1.6% on
2021-04-19). Energy issuers with daily data that day: at most 5.33 (CEI); the oil majors were
1.0-1.5. A fixed 3-day allowance is therefore exceeded by real full days on every defect date.
The Phase 1h result that depended on it is withdrawn.

### Replacement: a 9-day allowance plus strict eligibility tests

Script: `scripts/completeness_with_eligibility.py`. Output: `completeness_with_eligibility_*.txt`
(both datasets give the same result).

- **Allowance: 9 average days** for every defect month. That is above every full day observed on
  the three dates.
- **A ticker that still reaches the 100th member is then tested on two conditions** that stored
  monthly bars decide strictly:
  - **Price:** Alpaca's monthly close equals the last daily close in all 57,837 ticker-months
    checked, and every decision is the last session of its month. A monthly close below $5
    therefore means the ticker fails the $5 filter on the decision day, or had no trade that day.
  - **History:** 126 sessions with a bar need at least 126 trading sessions in the months with
    trades.
- **Result at the 12 affected decisions:**
  - 6 tickers reach with the allowance.
  - Excluded by the tests: IMPP (close $1.45), TIRX (at most 82 sessions with a bar), DATS, and
    DWACW at three decisions (too little history).
  - **One remains: DRIP on 2022-06-30**, which crosses only if its 2022-03-08 day exceeded **3.1**
    average March days.
    - Stored data says nothing about DRIP's type. It is publicly an inverse oil fund, and funds
      cannot be members, but that is outside knowledge, not stored evidence.
    - On 2022-03-08, the seven leveraged and inverse oil funds with daily data ran 1.94-2.53
      average days: GUSH 2.32, SCO 2.17, ERX 2.38, USO 2.43, UCO 2.53, XOP 1.55, OIH 1.94.
- **Sensitivity** (`completeness_allowance_sensitivity.txt`): apart from DRIP, the first ticker
  to cross is AVIR on 2021-10-29, at an allowance of **10.8** average days. The breakpoint is
  above every observed day, but only by about 2 days.

## 2. The six decisions with under one day of margin

Script: `scripts/thin_margin_decisions.py`. Output: `thin_margin_decisions.txt`. None of these
windows holds a known defect day.

| Decision | Closest ticker | Proof's ratio | Tighter strict ratio | Missing volume that would cross | Indicative mean / 100th member |
| --- | --- | --- | --- | --- | --- |
| 2020-01-31 | VRSN | 0.997 | 0.997 | **0.3 days** | 0.35 |
| 2021-05-28 | TRIP | 0.995 | 0.798 | 16.2 days | 0.34 |
| 2021-09-30 | CLVT | 0.995 | 0.414 | 90.6 days | 0.19 |
| 2022-02-28 | CFLT | 0.998 | 0.998 | **0.2 days** | 0.31 |
| 2023-08-31 | WAT | 0.992 | 0.686 | 29.3 days | 0.32 |
| 2024-05-31 | RL | 0.999 | 0.727 | 24.1 days | 0.33 |

**What risk remains:**
- **Four are no longer thin** under the tighter bound (16-91 days).
- **VRSN and CFLT stay thin**, because their windows touch all four months. Any undetected loss
  of 0.2-0.3 average days in their monthly bars breaks the strict proof for those two decisions.
- **Neither has daily data, so the data-quality detector never examined them.** Monthly bars
  cannot reveal a lost day. The detector's rate of isolated single-stock defects among liquid
  securities is about 1 in 1.8 million security-sessions (K, unconfirmed). Losses milder than
  about 90% are invisible to it.
- **Crossing the bound would not make either a member.** The bound allows a median of twice the
  mean, and their average daily traded value is about a third of the 100th member's (indicative:
  monthly vwap x volume, not a bound). They would need a median about three times their mean.
  Daily volume is right-skewed, so its median is normally below its mean.
- **Closing these strictly needs daily bars for VRSN (2019-10 to 2020-01) and CFLT (2021-11 to
  2022-02).** That is two requests, from the same provider, not proposed for sending.

## 3. K/GIS request: reviewed, not sent

`k_request_review.md`. Minute bars from Alpaca cannot independently show what traded. They can
only show whether Alpaca's own record is incomplete. The reading table now says so.

The same limit applies to all **503** existing confirmations: 499 are Alpaca's revision, 4 are
Alpaca's minute bars. The G-data proposal (`research/plans/stage2_thresholds.md`) now requires
every confirmation to name its evidence class: *provider-internal* or *independent*.

**Recommendation: do not send the K request just to close the checklist.** It cannot affect
membership.

## 4. Backup

Not started. The four variables are unset, and no credential was accessed or requested. It waits
for steps 1-6 of `research/plans/backup_configuration.md`.

## 5. Checks

| Check | Result |
| --- | --- |
| Protected data (`protected_data_check.txt`) | **PASS** (all protected databases, the hybrid 7357aa5f…, IEX 15,861 bars e66890e79788fc78, Strategy A 13 of 13, Stage 1.1 21 of 21 tables) |
| Tests | **994 passed** (implementation consistency, not market-data accuracy) |
| Lint | clean, except the pre-existing findings in `tests/test_validation.py` |
| Network | 0 data requests |

## 6. Summary: verified, assumed, unresolved

**Verified from stored data:**
- Full-day sizes on the three defect dates, up to 8.77 average days. **3 days is not
  defensible**, and the Phase 1h claim is withdrawn.
- Monthly close equals the last daily close in 57,837 of 57,837 ticker-months.
- With a 9-day allowance and the strict price and history tests, **58 of 59 decisions** have no
  ticker without daily data that could reach the 100th member (both datasets).
- VRSN 2020-01-31 and CFLT 2022-02-28 have 0.2-0.3 days of strict margin. The other four thin
  decisions have 16-91 days under the tighter bound.
- All 503 confirmations are provider-internal.

**Assumptions** (each decision's certification carries its own):

| Decisions | Certified if |
| --- | --- |
| The 12 whose windows touch a defect month | no defective day lost more than 9 average days of a security's volume (largest observed full day 8.77; breakpoint 10.8) |
| 2022-06-30 | additionally, DRIP's 2022-03-08 day was at most 3.1 average days (comparable funds 1.9-2.5), or DRIP is a fund (outside knowledge) |
| 2020-01-31, 2022-02-28 | no undetected loss of 0.3 / 0.2 average days in VRSN's / CFLT's monthly bars |
| The other 44 | the proof's own margins, with no known defect day in their spans |

**Unresolved:**
- The three uncertain membership decisions (labelled; stored membership kept).
- DRIP's type and its 2022-03-08 volume.
- The VRSN and CFLT thin margins.
- K (likely defect, not confirmed; no membership effect).
- Partial losses milder than about 90% are invisible.
- No independent data source.
- No external backup.

**Status: the 59 decisions are provisionally certified, each with the assumption above
attached. The universe is not completeness-proven.**
