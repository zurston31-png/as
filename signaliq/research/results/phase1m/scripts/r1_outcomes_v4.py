#!/usr/bin/env python3
# ruff: noqa: E501
"""R1 outcomes per field, revision 4.4 (read-only). Fixed before any vendor data is seen.

For each of the 153 ended securities and each R1 field, the outcomes a vendor value can receive,
from what we hold (r1_denominators_v3.tsv, form25_securities_v3.tsv):
  A  independent reference        VERIFIED, or CONFIRMED MISMATCH
  B  our record, not established  UNAVAILABLE if the vendor agrees, UNRESOLVED if it differs
                                  (an end resting on one source; a date from a conditional match)
  C  no reference of ours         UNAVAILABLE, whatever the vendor's value
  D  no such event                NOT APPLICABLE if the vendor shows none, UNRESOLVED if it shows one
Optional fields (2, 3, 3a, 4) that the vendor does not offer are NOT APPLICABLE. Field 4 (OTC
period) has no stored reference for any security; field 5 (vendor inactive date) is a vendor
bookkeeping date, NOT APPLICABLE to R1. UNAVAILABLE and UNRESOLVED both block final acceptance.
Each state is checked against the D row's own text in difficult_cases_v4.tsv.

    python research/results/phase1m/scripts/r1_outcomes_v4.py OUT.tsv
"""

import csv
import sys
from collections import Counter
from pathlib import Path

R = Path(__file__).resolve().parents[1]
FIELDS = ("present", "field1", "field2", "field3", "field3a")
OUTCOMES = {
    "A": "VERIFIED or CONFIRMED MISMATCH",
    "B": "UNAVAILABLE if it agrees, UNRESOLVED if it differs",
    "C": "UNAVAILABLE",
    "D": "NOT APPLICABLE, or UNRESOLVED if the vendor shows an end",
}
EXPECTED = {
    "present": {"A": 106, "B": 38, "D": 9},
    "field1": {"A": 106, "B": 38, "D": 9},
    "field2": {"A": 84, "B": 8, "C": 52, "D": 9},
    "field3": {"A": 10, "B": 2, "C": 132, "D": 9},
    "field3a": {"A": 7, "B": 1, "C": 136, "D": 9},
}


def tsv(name):
    with (R / name).open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main() -> int:
    den = tsv("r1_denominators_v3.tsv")
    f25 = {r["security_id"]: r for r in tsv("form25_securities_v3.tsv")}
    rows = {r["our_security_id"]: r for r in tsv("difficult_cases_v4.tsv") if r["case"][0] == "D"}
    held = {"field2": "filing_date", "field3": "stated_effective", "field3a": "stated_suspension"}
    out = []
    for d in den:
        sid, text = d["security_id"], rows[d["security_id"]]["pass_if"]
        states = []
        for fld in FIELDS:
            ref = d[f"ref_4_2_{fld}"].split(":")[0]
            if ref == "VERIFIABLE":
                st = "A"
            elif ref == "NOT APPLICABLE":
                st = "D"
            elif ref == "UNCONFIRMED":
                st = "B"
            else:  # UNAVAILABLE in 4.3: B when we hold a value from a conditional match, else C
                v = f25.get(sid, {})
                cond = v.get("form25_result", "").startswith("own class, CONDITIONAL")
                st = "B" if cond and v.get(held[fld], "-") != "-" else "C"
            states.append(st)
        # the test set's own text must say the same thing
        p, f1, f2, f3, f3a = states
        assert (p == "A") == rows[sid]["if_failed"].startswith("FAIL"), d["symbol"]
        assert (f1 == "B") == ("our end not independently confirmed" in text), d["symbol"]
        assert (p == "D") == ("R1 NOT APPLICABLE" in text), d["symbol"]
        assert (f2 == "A") == ("field 2 (Form 25 filing date) exact" in text), d["symbol"]
        assert (f3 == "A") == ("field 3 (effective date) exact" in text), d["symbol"]
        assert (f3a == "A") == ("field 3a (suspension date) exact" in text), d["symbol"]
        assert (f2 == "B") == ("rests on our universe" in text), d["symbol"]
        if p != "D":
            assert "UNAVAILABLE and UNRESOLVED block final acceptance" in text, d["symbol"]
        assert "not scored" not in text, d["symbol"]
        field4 = (
            "NOT APPLICABLE, or UNRESOLVED if the vendor shows an end"
            if p == "D"
            else "UNAVAILABLE (if offered)"
        )
        out.append((d["case"], d["symbol"], sid, *(OUTCOMES[s] for s in states), field4, "NOT APPLICABLE (vendor bookkeeping date)"))  # fmt: skip
        out[-1] = (*out[-1], "".join(states))
    counts = {
        fld: dict(sorted(Counter(r[-1][i] for r in out).items())) for i, fld in enumerate(FIELDS)
    }
    assert counts == EXPECTED, counts
    with open(sys.argv[1], "w") as f:
        f.write("case\tsymbol\tsecurity_id\t" + "\t".join(f"{x}_if_vendor_gives_it" for x in FIELDS)
                + "\tfield4_if_vendor_gives_it\tfield5\tstates\n")  # fmt: skip
        for r in out:
            f.write("\t".join(map(str, r)) + "\n")
    for fld, c in counts.items():
        print(f"{fld:8}", "  ".join(f"{OUTCOMES[k]}: {v}" for k, v in c.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
