#!/usr/bin/env python3
# ruff: noqa: E501
"""R1 denominators, revision 4.1 vs 4.2, and the R1 reference state of every field (read-only).

For each of the 153 ended securities (the D rows), membership in R1's five denominators (present,
field 1 last trading date, field 2 Form 25 filing date, field 3 effective date, field 3a suspension
date) is derived twice, and the two must agree:
  - from the test set's own text (difficult_cases_v2.tsv for 4.1, difficult_cases_v3.tsv for 4.2);
  - independently, from the source audits (ended_securities_audit_v2/v3 event class, and
    form25_securities_v2/v3 class match and stated dates).
Then: the securities whose membership differs must be exactly the 8 conditional Form 25 matches,
each excluded from every denominator it was in, and no other security may differ in any field.

Reference state per field in revision 4.2 (what an R1 comparison can produce, rationale section 4):
  VERIFIABLE: x     an independent reference x: VERIFIED or CONFIRMED MISMATCH (or UNRESOLVED)
  UNCONFIRMED: x    our record x, not independently confirmed: agreement is never VERIFIED;
                    a disagreement is UNRESOLVED unless investigation settles it
  UNAVAILABLE: why  no reference of ours: recorded only, never VERIFIED, never a mismatch
  NOT APPLICABLE    the event does not exist for this security

    python research/results/phase1m/scripts/r1_denominators_v3.py OUT.tsv
"""

import csv
import sys
from collections import Counter
from pathlib import Path

R = Path(__file__).resolve().parents[1]
FIELDS = ("present", "field1", "field2", "field3", "field3a")
EIGHT = {"GOLD", "SE", "SNOW", "FTCH", "LK", "BTU", "TLN", "BETS"}


def tsv(name, key=None):
    with (R / name).open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    return {r[key]: r for r in rows} if key else rows


def from_test_set(row):
    fail = row["if_failed"].startswith("FAIL")
    p = row["pass_if"]
    return (
        fail,
        fail,
        "field 2 (Form 25 filing date) exact" in p,
        "(stated in the notice)" in p,
        "field 3a" in p,
    )


def from_sources(audit, f25, own_label):
    confirmed_end = (
        audit["event_class"].startswith("confirmed")
        or (f25 or {}).get("form25_result") == own_label
    )
    end = confirmed_end and not audit["event_class"].startswith("not a disappearance")
    own = (f25 or {}).get("form25_result") == own_label
    return (
        end,
        end,
        own,
        own and f25["stated_effective"] != "-",
        own and f25["stated_suspension"] != "-",
    )


def references(audit, f25, member):
    """Revision 4.2 reference state of each field for one security."""
    if audit["event_class"].startswith("not a disappearance"):
        return ["NOT APPLICABLE: no permanent end (trades again, or a fragment)"] * 5
    present, field1, field2, field3, field3a = member
    res = f25["form25_result"] if f25 else "no Form 25 stored"
    out = [
        "VERIFIABLE: ended" if present else f"UNCONFIRMED: ended ({audit['event_class']})",
        f"VERIFIABLE: {audit['last_trade']}"
        if field1
        else f"UNCONFIRMED: {audit['last_trade']} (end not confirmed)",
    ]
    if field2:
        out.append(f"VERIFIABLE: {f25['filing_date']}")
    else:
        out.append(f"UNAVAILABLE: {res}")
    if field3:
        out.append(f"VERIFIABLE: {f25['stated_effective']}")
    elif field2:
        out.append("UNAVAILABLE: " + f25["effective_date_status"].removeprefix("calculated only: "))
    else:
        out.append(f"UNAVAILABLE: {res}")
    if field3a:
        out.append(
            f"VERIFIABLE: {f25['stated_suspension']} (only if the vendor has a suspension field; else NOT APPLICABLE)"
        )
    else:
        out.append(
            "UNAVAILABLE: " + ("no suspension date stated in a stored notice" if field2 else res)
        )
    return out


def main() -> int:
    t41 = {r["our_security_id"]: r for r in tsv("difficult_cases_v2.tsv") if r["case"][0] == "D"}
    t42 = {r["our_security_id"]: r for r in tsv("difficult_cases_v3.tsv") if r["case"][0] == "D"}
    a41, a42 = (
        tsv("ended_securities_audit_v2.tsv", "security_id"),
        tsv("ended_securities_audit_v3.tsv", "security_id"),
    )
    f41, f42 = (
        tsv("form25_securities_v2.tsv", "security_id"),
        tsv("form25_securities_v3.tsv", "security_id"),
    )
    assert len(t41) == len(t42) == len(a41) == len(a42) == 153
    out = []
    for sid, row in t42.items():
        m41, m42 = from_test_set(t41[sid]), from_test_set(row)
        # the test set and the source audits must give the same membership, in both revisions
        assert m41 == from_sources(a41[sid], f41.get(sid), "own class"), (row["symbols"], "4.1")
        assert m42 == from_sources(a42[sid], f42.get(sid), "own class, confirmed"), (
            row["symbols"],
            "4.2",
        )
        assert a41[sid]["event_class"] == a42[sid]["event_class"], row["symbols"]
        changed = [f for f, x, y in zip(FIELDS, m41, m42, strict=True) if x != y]
        out.append((row["case"], row["symbols"], sid, a42[sid]["event_class"],
                    f41[sid]["form25_result"] if sid in f41 else "-", f42[sid]["form25_result"] if sid in f42 else "-",
                    *map(int, m41), *map(int, m42), ",".join(changed) or "-", *references(a42[sid], f42.get(sid), m42)))  # fmt: skip
    totals41 = [sum(r[6 + i] for r in out) for i in range(5)]
    totals42 = [sum(r[11 + i] for r in out) for i in range(5)]
    moved = {r[1]: r for r in out if r[16] != "-"}
    assert totals41 == [114, 114, 92, 12, 8], totals41
    assert totals42 == [106, 106, 84, 10, 7], totals42
    assert set(moved) == EIGHT, sorted(moved)
    for r in moved.values():
        assert not any(r[11:16]), r[1]  # excluded from every 4.2 denominator
        assert [f for f, x in zip(FIELDS, r[6:11], strict=True) if x] == r[16].split(","), r[1]
        assert r[5].startswith("own class, CONDITIONAL"), r[1]
    # no confirmed security dropped: everything confirmed in 4.2's sources is in every applicable 4.2 denominator
    for r in out:
        if r[1] not in EIGHT:
            assert r[6:11] == r[11:16], r[1]
    states = [Counter(r[17 + i].split(":")[0] for r in out) for i in range(5)]
    with open(sys.argv[1], "w") as f:
        f.write("case\tsymbol\tsecurity_id\tevent_class\tform25_4_1\tform25_4_2\t"
                + "\t".join(f"r4_1_{x}" for x in FIELDS) + "\t" + "\t".join(f"r4_2_{x}" for x in FIELDS)
                + "\tremoved_in_4_2\t" + "\t".join(f"ref_4_2_{x}" for x in FIELDS) + "\n")  # fmt: skip
        for r in out:
            f.write("\t".join(map(str, r)) + "\n")
    print("4.1 denominators (present, f1, f2, f3, f3a):", totals41)
    print("4.2 denominators (present, f1, f2, f3, f3a):", totals42)
    for sym, r in sorted(moved.items()):
        print(f"  removed {sym:5} from {r[16]}")
    for name, c in zip(FIELDS, states, strict=True):
        print(f"  {name:8} reference states in 4.2: {dict(sorted(c.items()))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
