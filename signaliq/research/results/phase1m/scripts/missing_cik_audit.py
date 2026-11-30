#!/usr/bin/env python3
# ruff: noqa: E501
"""Audit of the test-set securities that have no issuer CIK on file (read-only, stored evidence).

A CIK counts as resolved only from dated, security-specific stored evidence:
- a Form 25 delisting notice in exit_evidence (its EDGAR folder is the issuer's CIK, and the notice
  names the class);
- an SEC cover-page record in type_evidence (it names the CIK of the filing it was read from).
SEC's current ticker list maps today's holder of a ticker, so it is shown only as a lead, never as
the answer (a ticker can belong to another company now). Nothing is inferred beyond that.
A CIK identifies the issuer (for an ETF, usually a trust that can hold many funds), never a
specific share class.

    python research/results/phase1m/scripts/missing_cik_audit.py OUT.tsv
"""

import contextlib
import csv
import json
import re
import sqlite3
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def main() -> int:
    with (ROOT / "research/results/phase1m/difficult_cases.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    missing = defaultdict(list)
    for r in rows:
        if r["our_security_id"] not in ("-", "None") and r["cik"] == "-":
            missing[int(r["our_security_id"])].append(r["case"])
    db = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    st = sqlite3.connect(f"file:{ROOT / 'data/universe_stage.db'}?mode=ro", uri=True)
    (resp,) = st.execute(
        "select response from external_responses where request_key = 'https://www.sec.gov/files/company_tickers_exchange.json'"
    ).fetchone()
    b = resp if isinstance(resp, bytes) else resp.encode()
    with contextlib.suppress(zlib.error):
        b = zlib.decompress(b)
    j = json.loads(b)
    j = json.loads(j) if isinstance(j, str) else j
    today = {row[2]: f"{row[0]:010d} {row[1]}" for row in j["data"]}
    out = []
    for sid in sorted(missing):
        sym, typ = db.execute(
            "select last_symbol, security_type from securities where security_id = ?", (sid,)
        ).fetchone()
        found = defaultdict(set)
        for detail, ref in db.execute(
            "select detail, reference from exit_evidence where security_id = ? and source = 'sec'",
            (sid,),
        ):
            m = re.search(r"/edgar/data/(\d+)/", ref or "")
            if m and detail.startswith("25-NSE"):
                found[m.group(1).zfill(10)].add("Form 25")
        for src, detail in db.execute(
            "select source, detail from type_evidence where security_id = ?", (sid,)
        ):
            m = re.search(r"CIK (\d{10})", detail or "")
            if m and src.startswith("sec"):
                found[m.group(1)].add(f"SEC {src}")
        if len(found) == 1:
            (c,) = found
            status, cik, how = "resolved from stored evidence", c, "+".join(sorted(found[c]))
        elif len(found) > 1:
            status, cik, how = (
                "conflicting stored evidence",
                ",".join(sorted(found)),
                "; ".join(f"{k}: {'+'.join(sorted(v))}" for k, v in found.items()),
            )
        else:
            status, cik, how = "unresolved (no dated, security-specific evidence)", "-", "-"
        lead = today.get(sym, "-")
        out.append(
            (
                sid,
                sym,
                typ,
                status,
                cik,
                how,
                f"lead only, not used: {lead}" if lead != "-" else "-",
                ",".join(missing[sid]),
            )
        )
    with open(sys.argv[1], "w") as f:
        f.write("security_id\tsymbol\ttype\tstatus\tcik\tevidence\tsec_current_list\ttest_cases\n")
        for r in out:
            f.write("\t".join(str(x) for x in r) + "\n")
    print(
        f"test-set rows without a CIK: {sum(len(v) for v in missing.values())}; distinct securities: {len(missing)}"
    )
    print("by status:", dict(Counter(r[3] for r in out)))
    print("by status and type:", dict(Counter((r[3].split(" (")[0], r[2]) for r in out)))
    print(
        "SEC current list has a lead for:", sum(r[6] != "-" for r in out), "(not used as identity)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
