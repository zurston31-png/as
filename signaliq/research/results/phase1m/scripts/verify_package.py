#!/usr/bin/env python3
# ruff: noqa: E501
"""Verify the vendor evaluation package's test set and its claims (read-only).

Regenerates the test set into a scratch file and compares it byte for byte; checks the recorded
checksums; recomputes every count the package states; and checks that the 59 rebuild cases are
exactly the 59 stored decisions.

    python research/results/phase1m/scripts/verify_package.py SCRATCH_DIR
"""

import csv
import hashlib
import sqlite3
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
R = ROOT / "research/results/phase1m"
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    tsv, sample = R / "difficult_cases.tsv", ROOT / "data/phase1m/sample_bar_values.tsv"
    recorded = {
        line.split()[1]: line.split()[0]
        for line in (R / "reproducibility.txt").read_text().splitlines()
        if len(line.split()) == 2 and len(line.split()[0]) == 64
    }
    check(
        "test set checksum = recorded",
        sha(tsv) == recorded["research/results/phase1m/difficult_cases.tsv"],
        sha(tsv)[:16],
    )
    check(
        "sample values checksum = recorded",
        sha(sample) == recorded["data/phase1m/sample_bar_values.tsv"],
        sha(sample)[:16],
    )
    check(
        "sample values not tracked by git",
        subprocess.run(
            ["git", "ls-files", "--error-unmatch", str(sample)], cwd=ROOT, capture_output=True
        ).returncode
        != 0,
    )
    scratch = Path(sys.argv[1]) / "difficult_cases_regenerated.tsv"
    before = sha(sample)
    subprocess.run(
        [sys.executable, str(R / "scripts/difficult_cases.py"), str(scratch)],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    check("regenerated test set is byte-identical", sha(scratch) == sha(tsv))
    check("regenerated sample values are byte-identical", sha(sample) == before)

    with tsv.open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    cats = Counter(r["case"][0] for r in rows)
    check("686 cases", len(rows) == 686, len(rows))
    check(
        "by category A44 B102 C36 D153 E1 F180 G107 H59 I4",
        dict(cats)
        == {"A": 44, "B": 102, "C": 36, "D": 153, "E": 1, "F": 180, "G": 107, "H": 59, "I": 4},
        dict(cats),
    )
    fails = sum(r["if_failed"].startswith("FAIL") for r in rows)
    conds = sum(r["if_failed"].startswith("CONDITIONAL") for r in rows)
    check(
        "327 FAIL-class / 359 CONDITIONAL-class, nothing else",
        (fails, conds, fails + conds) == (327, 359, 686),
        (fails, conds),
    )
    check(
        "D: 117 FAIL-class",
        sum(r["case"][0] == "D" and r["if_failed"].startswith("FAIL") for r in rows) == 117,
    )
    check(
        "A: 13 FAIL-class (7 pairs + 6 SEC-confirmed common)",
        sum(r["case"][0] == "A" and r["if_failed"].startswith("FAIL") for r in rows) == 13,
    )
    check(
        "every B and C row is FAIL-class (identity)",
        all(r["if_failed"].startswith("FAIL") for r in rows if r["case"][0] in "BC"),
    )
    check(
        "every H row is FAIL-class",
        all(r["if_failed"].startswith("FAIL") for r in rows if r["case"][0] == "H"),
    )
    db = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    decisions = {
        str(d)[:10] for (d,) in db.execute("select distinct decision_session from membership")
    }
    h_dates = {r["dates"] for r in rows if r["case"][0] == "H"}
    check(
        "H rows are exactly the 59 stored decisions",
        h_dates == decisions and len(h_dates) == 59,
        len(h_dates),
    )
    check("the 3 uncertain decisions are flagged in H and analysed in I",
          {d for d in h_dates if "uncertain" in next(r["our_record"] for r in rows if r["case"][0] == "H" and r["dates"] == d)} == {"2021-11-30", "2021-12-31", "2022-04-29"}
          and sum(r["case"][0] == "I" for r in rows) == 4)  # fmt: skip
    check("FIGIs labelled as ticker lookups (column name)", "figi_by_ticker" in rows[0])

    with (R / "ended_securities_audit.tsv").open() as f:
        audit = list(csv.DictReader(f, delimiter="\t"))
    classes = Counter(r["event_class"] for r in audit)
    check("ended audit: 153 securities", len(audit) == 153)
    check("ended audit classes 79/25/8/11/2/19/9",
          [classes[k] for k in ("confirmed merger or acquisition", "merger or acquisition, single source", "confirmed bankruptcy or failure",
                                "bankruptcy or failure, single source", "redemption, single source", "unexplained disappearance",
                                "not a disappearance (trades again / fragment)")] == [79, 25, 8, 11, 2, 19, 9], dict(classes))  # fmt: skip
    check(
        "ended audit: 97 with a Form 25",
        sum(r["form25_delisting"].startswith("yes") for r in audit) == 97,
    )
    check(
        "ended audit keeps event class and evidence sources",
        all(r["event_class"] and r["evidence_sources"] for r in audit),
    )

    with (R / "missing_cik_audit.tsv").open() as f:
        cik = list(csv.DictReader(f, delimiter="\t"))
    check(
        "missing-CIK audit: 88 securities, all unresolved, none invented",
        len(cik) == 88 and all(r["cik"] == "-" for r in cik),
    )
    check(
        "missing-CIK audit covers the 114 rows",
        sum(len(r["test_cases"].split(",")) for r in cik) == 114,
    )
    check("no missing-CIK security was ever a member",
          all(db.execute("select count(*) from membership where member = 1 and security_id = ?", (int(r["security_id"]),)).fetchone()[0] == 0 for r in cik))  # fmt: skip

    frozen = ROOT / "research/plans/acceptance_rules_frozen.txt"
    for line in frozen.read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and len(parts[0]) == 64:
            check(
                f"frozen rules unchanged: {Path(parts[1]).name}", sha(ROOT / parts[1]) == parts[0]
            )

    width = max(len(n) for n, *_ in results)
    for name, ok, detail in results:
        print(f"{'OK  ' if ok else 'FAIL'} {name:{width}}  {detail}")
    bad = sum(not ok for _, ok, _ in results)
    print(f"\n{len(results) - bad} of {len(results)} checks passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
