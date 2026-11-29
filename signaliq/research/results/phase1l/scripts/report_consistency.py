#!/usr/bin/env python3
# ruff: noqa: E501
"""Recompute every count the Phase 1l README states from the result files; fail on a mismatch.

python research/results/phase1l/scripts/report_consistency.py
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

R = Path(__file__).resolve().parents[1]
README = (R / "README.md").read_text()
checks = []


def check(name, value, expected, phrase=None):
    in_readme = phrase is None or phrase in README
    checks.append(
        (name, value == expected and in_readme, value, expected, phrase if not in_readme else "")
    )


ex = (R / "excluded_tickers.txt").read_text()
check(
    "rejected tickers",
    int(re.search(r"rejected by \^\[A-Z\]\{1,5\}\$: (\d+)", ex).group(1)),
    1391,
    "1,391",
)
forms = eval(re.search(r"by form: (\{.*\})", ex).group(1))
check("share-class form", forms["share class (X.A / X.B ...)"], 41, "41 in the X.A / X.B form")
for k, v, p in (
    ("preferred", 556, "556 preferred"),
    ("warrant", 400, "400 warrants"),
    ("unit", 95, "95 units"),
    ("right", 55, "55 rights"),
    ("when-issued / when-distributed", 69, "69 when-issued"),
    ("called", 10, "10 called"),
    ("CUSIP-style identifier", 102, "102 CUSIP-style"),
):
    check(f"form {k}", forms[k], v, p)
check("other + 6+ letters", forms["other"] + forms["6+ letters"], 63, "63 other or 6+ letters")

sc = (R / "share_classes.txt").read_text()
cls = eval(re.search(r"by type evidence class: (\{.*\})", sc).group(1))
check("37 tickers in the table", sum(cls.values()), 37, "**37**")
for k, v in (
    ("SEC document: Class X common stock", 6),
    ("SEC document: preferred / depositary / ADR wording", 3),
    ("SEC document mentions it, type not stated", 8),
    ("SEC search index lists it among the company's tickers", 10),
    ("pool sources only", 10),
):
    check(f"class {k}", cls[k], v)

# the scan output holds excerpts of stored responses, so it is kept out of git, under data/
cu = json.loads((R.parents[2] / "data" / "phase1l_scans" / "cusip_scan.json").read_text())
check("CUSIP rows scanned", cu["summary"]["rows_scanned"], 59007, "59,007")
check("CUSIPs searched", cu["summary"]["cusips_searched"], 375, "375 / 375")
check("CUSIPs found", cu["summary"]["cusips_found"], 375)
indep = {c for c, hs in cu["hits"].items() if any(h["source"] != "alpaca_pool" for h in hs)}
check("CUSIPs found outside Alpaca's records", len(indep), 2, "**2**")
check("CUSIPs only in Alpaca's records", 375 - len(indep), 373, "| 373 |")

rt = (R / "rename_targets_evidence.txt").read_text()
check(
    "distinct renames",
    int(re.search(r"outside the pool: (\d+) distinct", rt).group(1)),
    316,
    "316 distinct",
)
rf = eval(re.search(r"by symbol form: (\{.*\})", rt).group(1))
check(
    "symbol-form only",
    sum(v for k, v in rf.items() if k not in ("plain", "CUSIP-style identifier")),
    289,
    "289 by symbol form only",
)
check("CUSIP-style rename targets", rf["CUSIP-style identifier"], 18, "18 CUSIP-style identifiers")
check("plain rename targets", rf["plain"], 9, "9 plain-form")
rc = eval(re.search(r"by evidence class: (\{.*\})", rt).group(1))
check(
    "verified non-common rename targets", rc.get("verified non-common (stored SEC document)", 0), 1
)

ds = (R / "decision_status_phase1l.txt").read_text()
counts = Counter(
    m.group(1)
    for m in re.finditer(r"^\d{4}-\d\d-\d\d  UNRESOLVED \(universe definition\)\s+(\S+)", ds, re.M)
)
check("decisions", sum(counts.values()), 59)
check("within-pool PASS", counts["PASS"], 14, "| PASS | 14 |")
check("within-pool CONDITIONAL", counts["CONDITIONAL"], 42, "| CONDITIONAL | 42 |")
check("within-pool UNRESOLVED", counts["UNRESOLVED"], 3, "UNRESOLVED (membership) | 3")

sp = (R / "listing_evidence_spans.txt").read_text()
check("decisions spanned", re.search(r"dated evidence: (\d+) of (\d+)", sp).groups(), ("59", "59"))
check("BRK.B spans all decisions", re.search(r"^BRK\.B .* (\d+)$", sp, re.M).group(1), "59")

pr = (R / "independent_pass_review.txt").read_text()
check("PASS review: holds", pr.count("-> holds"), 14, "14 of the 15 hold")
check(
    "PASS review: 2020-08-31 fails",
    "2020-08-31: largest possible median / 100th member = 1.001 (DBX" in pr,
    True,
    "1.001",
)
check("protected-data check", "RESULT: PASS" in (R / "protected_data_check.txt").read_text(), True)
check("no placeholder left", "PLACEHOLDER" in README, False)

width = max(len(c[0]) for c in checks)
for name, ok, value, expected, missing in checks:
    print(
        f"{'OK  ' if ok else 'FAIL'} {name:{width}}  {value}{'' if ok else f' (expected {expected})'}{f'; README lacks {missing!r}' if missing else ''}"
    )
bad = sum(not c[1] for c in checks)
print(f"\n{len(checks) - bad} of {len(checks)} consistent")
sys.exit(1 if bad else 0)
