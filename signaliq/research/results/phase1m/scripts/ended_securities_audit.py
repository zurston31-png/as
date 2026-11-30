#!/usr/bin/env python3
# ruff: noqa: E501
"""Audit of the 153 securities that stopped trading in our data (read-only, stored evidence only).

Two separate questions per security:
1. What happened, and how well is it confirmed? From the stored outcome and its status
   (``securities.outcome`` / ``outcome_status``, built from ``exit_evidence``):
   - confirmed merger or acquisition: an acquisition outcome confirmed by at least two sources;
   - merger or acquisition, single source;
   - confirmed bankruptcy or failure;
   - bankruptcy or failure, single source;
   - redemption, single source;
   - not a disappearance: the ticker trades again later, or the run is a fragment;
   - unexplained disappearance: no source explains the end.
2. Is the delisting itself confirmed? Only by an exchange's Form 25 delisting notice filed with the
   SEC (``exit_evidence`` rows "25-NSE"). A merger confirmed by 8-K and Alpaca, without a Form 25,
   is a confirmed event, not a confirmed delisting record.
An unexplained disappearance is never treated as a confirmed delisting.

    python research/results/phase1m/scripts/ended_securities_audit.py OUT.tsv
"""

import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def event_class(outcome: str, status: str) -> str:
    if outcome == "resumed_or_fragment":
        return "not a disappearance (trades again / fragment)"
    if outcome == "unknown":
        return "unexplained disappearance"
    if outcome.startswith("acquired"):
        return (
            "confirmed merger or acquisition"
            if status == "confirmed"
            else "merger or acquisition, single source"
        )
    if outcome in ("bankruptcy", "failure"):
        return (
            "confirmed bankruptcy or failure"
            if status == "confirmed"
            else "bankruptcy or failure, single source"
        )
    if outcome == "redeemed":
        return f"redemption, {status.replace('_', ' ')}"
    return f"other: {outcome} ({status})"


def main() -> int:
    db = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    ev = defaultdict(list)
    for sid, src, cat, when, detail in db.execute(
        "select security_id, source, category, event_date, detail from exit_evidence"
    ):
        ev[sid].append((src, cat, when, detail))
    rows = []
    for sid, sym, last, outcome, status, exit_type in db.execute(
        "select security_id, last_symbol, last_trade_session, outcome, outcome_status, exit_type from securities where status = 'ended' order by security_id"
    ):
        e = ev[sid]
        form25 = sorted({w for s, c, w, d in e if s == "sec" and d.startswith("25-NSE")})
        sources = sorted({s for s, *_ in e})
        rows.append((sid, sym, last, event_class(outcome, status), outcome, status, "yes " + ",".join(form25) if form25 else "no",
                     ",".join(sources) or "none", exit_type))  # fmt: skip
    with open(sys.argv[1], "w") as f:
        f.write(
            "security_id\tsymbol\tlast_trade\tevent_class\toutcome\toutcome_status\tform25_delisting\tevidence_sources\tmodel_exit_type\n"
        )
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")
    print(f"ended securities: {len(rows)}")
    by = Counter(r[3] for r in rows)
    for k, v in sorted(by.items(), key=lambda x: -x[1]):
        f25 = sum(r[3] == k and r[6].startswith("yes") for r in rows)
        print(f"  {k:48} {v:4}   with a Form 25 delisting notice: {f25}")
    print(
        f"delisting confirmed by Form 25: {sum(r[6].startswith('yes') for r in rows)} of {len(rows)}"
    )
    print("model exit_type vs audited class (the earlier 83 / 6 / 64 split was exit_type):")
    for (a, b), n in sorted(Counter((r[8], r[3]) for r in rows).items()):
        print(f"  {a:22} -> {b:48} {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
