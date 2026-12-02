#!/usr/bin/env python3
# ruff: noqa: E501
"""Audit of the 153 ended securities, version 3 (read-only). Versions 1 and 2 are kept unchanged.

Same event classes as version 1. A Form 25 confirms a security's delisting only if
form25_evidence_v3 rates the own-class match "confirmed" (direct evidence, or a unique title
confirmed by the issuer's own 12(b) class list). A conditional match (resting on our universe), a
notice for another class, or an unresolved match never confirms the end.

    python research/results/phase1m/scripts/ended_securities_audit_v3.py OUT.tsv
"""

import csv
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ended_securities_audit import event_class

ROOT = Path(__file__).resolve().parents[4]
R = ROOT / "research/results/phase1m"


def main() -> int:
    db = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    with (R / "form25_securities_v3.tsv").open() as f:
        f25 = {int(r["security_id"]): r for r in csv.DictReader(f, delimiter="\t")}
    sources = defaultdict(set)
    for sid, src in db.execute("select security_id, source from exit_evidence"):
        sources[sid].add(src)
    rows = []
    for sid, sym, last, outcome, status, exit_type in db.execute(
        "select security_id, last_symbol, last_trade_session, outcome, outcome_status, exit_type from securities where status = 'ended' order by security_id"
    ):
        n = f25.get(sid)
        if n is None:
            form25 = "no"
        elif n["form25_result"] == "own class, confirmed":
            form25 = f"yes {n['filing_date']} (own class, confirmed: {n['match_evidence']})"
        else:
            form25 = f"not confirmed: {n['form25_result']}"
        rows.append((sid, sym, last, event_class(outcome, status), outcome, status, form25,
                     ",".join(sorted(sources[sid])) or "none", exit_type))  # fmt: skip
    with open(sys.argv[1], "w") as f:
        f.write(
            "security_id\tsymbol\tlast_trade\tevent_class\toutcome\toutcome_status\tform25_delisting\tevidence_sources\tmodel_exit_type\n"
        )
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")
    assert len(rows) == 153, len(rows)
    print(f"ended securities: {len(rows)}")
    for k, v in sorted(Counter(r[3] for r in rows).items(), key=lambda x: -x[1]):
        own = sum(r[3] == k and r[6].startswith("yes") for r in rows)
        print(f"  {k:48} {v:4}   own-class Form 25: {own}")
    print("Form 25:", dict(Counter(r[6].split(" (")[0].split(" 2")[0] for r in rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
