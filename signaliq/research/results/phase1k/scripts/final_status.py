#!/usr/bin/env python3
# ruff: noqa: E501
"""Phase 1k status table: phase1j's classification rules applied to the corrected recheck, the
UHAL.B gap, and each decision's smallest hidden-volume scenario.

    python research/results/phase1k/scripts/final_status.py
"""

import re
from pathlib import Path

R = Path(__file__).resolve().parents[1]
UHALB = "2022-12-19"  # UHALB -> UHAL.B: a common share class with no stored data, never bounded


def main() -> int:
    status = {}
    for line in (R / "decision_status_v2.txt").read_text().splitlines():
        m = re.match(r"(\d{4}-\d\d-\d\d)  (\S+)\s+known: (.*?); any month: (.*?)\s{2,}(.*)$", line)
        if m:
            status[m.group(1)] = list(m.groups()[1:])
    scen = {}
    for line in (R / "minimum_scenarios_summary.txt").read_text().splitlines():
        m = re.match(r"(\d{4}-\d\d-\d\d)  (.+?)  {2,}(.+?)  {2,}(.+)$", line)
        if m:
            scen[m.group(1)] = (m.group(2).strip(), m.group(4).strip())
    assert len(status) == len(scen) == 59
    counts = {}
    print(
        "decision    status        one lost day in one month   cheapest total hidden volume   condition / reason"
    )
    for d in sorted(status):
        st, _known, _anym, why = status[d]
        if d > UHALB and st == "PASS":
            st, why = (
                "CONDITIONAL",
                "UHAL.B (renamed from UHALB 2022-12-19) has no stored data: assumed not a possible entrant",
            )
        elif d > UHALB and st == "CONDITIONAL":
            why += "; and UHAL.B not a possible entrant (no stored data)"
        counts[st] = counts.get(st, 0) + 1
        one, total = scen[d]
        print(f"{d}  {st:12}  {one:26}  {total:29}  {why}")
    print(f"\ntotals: {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
