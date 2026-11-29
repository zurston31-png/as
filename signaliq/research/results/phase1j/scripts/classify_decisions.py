#!/usr/bin/env python3
# ruff: noqa: E501
"""Classify the 59 decisions from completeness_recheck output and the uncertainty labels.

python research/results/phase1j/scripts/classify_decisions.py RECHECK_TXT LABELS_TSV
"""

import csv
import re
import sys

ROBUST = 9.0  # above the largest full day observed on a defect date (8.77 average days)
LINE = re.compile(
    r"^(\d{4}-\d\d-\d\d)  (\S+)\s+(\d+)\s+(.+?)\s{2,}(\S+ at [\d.]+ days|none up to 30 days)$"
)


def days(text):
    m = re.search(r"at ([\d.]+) days", text)
    return float(m.group(1)) if m else float("inf")


def main() -> int:
    with open(sys.argv[2]) as f:
        uncertain = {r["decision"] for r in csv.DictReader(f, delimiter="\t")}
    with open(sys.argv[1]) as f:
        rows = [m.groups() for line in f if (m := LINE.match(line.rstrip()))]
    assert len(rows) == 59, len(rows)
    counts = {}
    print(
        "decision    status        completeness (known defects; one undetected lost day in every month)   condition / reason"
    )
    for d, defects, reach0, known, anym in rows:
        assert reach0 == "0"
        k, a = days(known), days(anym)
        if d in uncertain:
            status, why = "UNRESOLVED", "membership uncertain (labelled; stored members kept)"
        elif k <= 15:
            status, why = "CONDITIONAL", f"a known defect day must not exceed {k:.1f} average days"
        elif a < ROBUST:
            status, why = (
                "CONDITIONAL",
                f"no undetected lost day above {a:.1f} average days in {anym.split()[0]}'s window months",
            )
        else:
            status, why = "PASS", "verified on stored data"
        counts[status] = counts.get(status, 0) + 1
        known_text = "n/a" if defects == "-" else known
        print(f"{d}  {status:12}  known: {known_text}; any month: {anym}".ljust(100) + f"  {why}")
    print(f"\ntotals: {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
