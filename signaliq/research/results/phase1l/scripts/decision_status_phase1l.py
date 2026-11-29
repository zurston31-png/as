#!/usr/bin/env python3
# ruff: noqa: E501
"""Phase 1l status of the 59 decisions: the universe-definition gap on every decision, and the
within-pool status (Phase 1k's table with 2020-08-31 corrected at full precision).

    python research/results/phase1l/scripts/decision_status_phase1l.py
"""

import re
from pathlib import Path

R = Path(__file__).resolve().parents[2]
FIX = {
    "2020-08-31": (
        "CONDITIONAL",
        "no undetected lost day above 8.978 average days in DBX's window months (Phase 1k showed 9.0 from a rounded value and called it PASS)",
    )
}


def main() -> int:
    counts = {}
    print(
        "decision    overall                              within the pool as built   within-pool condition / reason"
    )
    for line in (R / "phase1k" / "decision_status_final.txt").read_text().splitlines():
        m = re.match(r"(\d{4}-\d\d-\d\d)  (\S+)\s+.*?\s{2,}.*?\s{2,}(.*)$", line)
        if not m:
            continue
        d, st, why = m.group(1), m.group(2), m.group(3).strip()
        st, why = FIX.get(d, (st, why))
        counts[st] = counts.get(st, 0) + 1
        print(f"{d}  UNRESOLVED (universe definition)    {st:25}  {why}")
    print(
        f"\nwithin the pool: {counts}; overall: UNRESOLVED (universe definition) at all 59: dotted share classes "
        "(BRK.B among them) were never considered"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
