#!/usr/bin/env python3
# ruff: noqa: E501
"""Does each stored Form 25 notice name the security's own class? (read-only)

The stored Form 25 rows are attached by issuer (CIK), so one security can carry the notice of a
sibling class. Per security: the classes the notices name, whether one names the security's own
class, and what that does to R1 (field 2 reference) and to the FAIL-class basis of the test set.

A notice matches when its exhibit file name contains the security's ticker (e.g. disck-form25.txt),
or, failing that, when its class title fits the security's stored type (common: common, ordinary or
beneficial-interest shares; adr: depositary shares; etf: ETF; preferred: preferred).

    python research/results/phase1m/scripts/form25_class_match.py OUT.tsv
"""

import csv
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
FITS = {
    "common": r"(?i)common|ordinary|beneficial interest",
    "adr": r"(?i)depositary",
    "etf": r"ETF",
    "preferred": r"(?i)preferred",
}


def main() -> int:
    db = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    rows = db.execute(
        "select e.security_id, s.last_symbol, s.security_type, e.detail from exit_evidence e join securities s using (security_id) where e.source = 'sec' and e.detail like '25-NSE%' order by e.security_id, e.event_date, e.reference"
    ).fetchall()
    with open(ROOT / "research/results/phase1m/ended_securities_audit.tsv") as f:
        audit = {r["security_id"]: r for r in csv.DictReader(f, delimiter="\t")}
    by = defaultdict(list)
    for sid, sym, typ, detail in rows:
        by[(sid, sym, typ)].append(detail)
    out = []
    for (sid, sym, typ), details in by.items():
        classes = [re.search(r"class '([^']*)'", d).group(1) for d in details]
        by_file = [
            c for d, c in zip(details, classes, strict=True) if f"{sym.lower()}-form25" in d.lower()
        ]
        by_type = [c for c in classes if re.search(FITS.get(typ, r"$^"), c)]
        own = by_file or by_type
        a = audit[str(sid)]
        confirmed = a["outcome_status"] == "confirmed"
        if own:
            basis, field2 = "own class", "scored"
        else:
            basis, field2 = "another class only", "not scored: own-class notice not stored"
        fail_basis = (
            "confirmed event"
            if confirmed
            else (
                "Form 25 (own class)"
                if own
                else "Form 25 of another class only: NOT a confirmed end"
            )
        )
        out.append(
            (
                sid,
                sym,
                typ,
                len(details),
                basis,
                "; ".join(own) or "-",
                " | ".join(sorted(set(classes))),
                field2,
                fail_basis,
            )
        )
    with open(sys.argv[1], "w") as f:
        f.write(
            "security_id\tsymbol\tour_type\trecords\tnotice_class\tmatched_class\tclasses_named\tr1_field2\tfail_class_basis\n"
        )
        for r in out:
            f.write("\t".join(map(str, r)) + "\n")
    assert len(rows) == 103, len(rows)
    assert len(out) == 97, len(out)
    other = [r[1] for r in out if r[4] != "own class"]
    lost = [r[1] for r in out if r[8].startswith("Form 25 of another")]
    print(f"records {len(rows)}, securities {len(out)}")
    print(
        f"own-class notice stored: {len(out) - len(other)}; another class only: {len(other)} {other}"
    )
    print(f"FAIL-class only through another class's notice: {len(lost)} {lost}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
