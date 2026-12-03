#!/usr/bin/env python3
# ruff: noqa: E501
"""Evidence audit of R1-R16, revision 4.5 candidate (read-only). Fixed before any vendor data is seen.

One principle for every rule (rationale r4_5, section 1):
  ESTABLISHED      our reference rests on a primary record (an SEC filing or SEC list; the SIP
                   consolidated tape outside known defect bars; the vendor's own written licence)
                   or on two independent sources (type_status 'confirmed')
                   -> agreement VERIFIED, a difference CONFIRMED MISMATCH
  NOT ESTABLISHED  one source only, or none -> agreement UNAVAILABLE, a difference UNRESOLVED
  CONFLICT         our own sources disagree -> UNRESOLVED whatever the vendor shows
  JUDGMENT         the facts are established but two treatments are defensible (precedent: E001
                   YNDX/NBIS) -> either treatment is recorded; NOT APPLICABLE as pass or fail
The vendor under test is never a source for its own reference.

For each of the 686 rows of difficult_cases_v4.tsv this writes the evidence level, whether the
check is core (gating) or reported (optional), the outcome if the vendor agrees or differs, and the
row's class in 4.4 and 4.5; then it writes difficult_cases_v5.tsv: v4 with only the rows whose
treatment changes rewritten. Opens the hybrid database read-only.

    python research/results/phase1m/scripts/evidence_audit_v5.py AUDIT.tsv TESTSET_V5.tsv
"""

import csv
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

R = Path(__file__).resolve().parents[1]
ROOT = R.parents[2]
DB = ROOT / "data/stage_1_1_hybrid/universe_stage.db"
SHARE_CLASSES = ROOT / "research/results/phase1l/share_classes.txt"
EST, NOT, CONFLICT, JUDGMENT = "ESTABLISHED", "NOT ESTABLISHED", "CONFLICT", "JUDGMENT"
OUT = {
    EST: ("VERIFIED", "CONFIRMED MISMATCH"),
    NOT: ("UNAVAILABLE", "UNRESOLVED"),
    CONFLICT: ("UNRESOLVED", "UNRESOLVED"),
    JUDGMENT: ("NOT APPLICABLE (recorded)", "NOT APPLICABLE (recorded)"),
}
CORE_D = "presence and field 1 are core: UNAVAILABLE and UNRESOLVED block final acceptance; fields 2, 3, 3a and 4 are optional: their outcomes give a per-field verdict and never block or fail the vendor"
EXPECTED_CHANGES = {"B": 17, "C": 8, "A": 7, "F": 32, "G": 7, "I": 4, "D": 144}
EXPECTED_CLASSES = {"4.4": (363, 323), "4.5": (304, 382)}


def tsv(path):
    with open(path) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main() -> int:
    rows = tsv(R / "difficult_cases_v4.tsv")
    r1 = {r["case"]: r["states"] for r in tsv(R / "r1_outcomes_v4.tsv")}
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    sym_cik = defaultdict(set)  # (security, symbol) -> CIKs from SEC cover pages / filings
    sid_cik = defaultdict(set)
    for sid, sym, cik in db.execute("select security_id, symbol, cik from issuer_evidence"):
        sym_cik[(sid, sym)].add(cik)
        sid_cik[sid].add(cik)
    users = defaultdict(set)
    link = {}
    for sid, sym, how in db.execute("select security_id, symbol, linked_by from ticker_history"):
        users[sym].add(sid)
        link[(sid, sym)] = how
    tstat = {s: (t, st) for s, t, st in db.execute("select security_id, security_type, type_status from securities")}  # fmt: skip
    tsrc = defaultdict(set)
    for sid, src in db.execute("select security_id, source from type_evidence"):
        tsrc[sid].add(src)
    # stored SEC evidence for dotted classes (phase 1l scan): SEC list, or a stored SEC document
    sec_dotted = {}  # ticker -> its stored SEC document excerpt
    for line in SHARE_CLASSES.read_text().splitlines():
        p = [x.strip() for x in line.split(" | ")]
        if len(p) == 7 and p[0] != "ticker" and (p[3] != "-" or p[4] != "none"):
            sec_dotted[p[0]] = p[4]

    def sec_class(sym):
        # a plain class also counts when a stored SEC document of its dotted sibling names it
        sibling = any(
            t.startswith(sym + ".") and re.search(rf"\b{sym}\b(?![.-])", x)
            for t, x in sec_dotted.items()
        )
        return sym in sec_dotted or sibling or any(s == sym for (_, s) in sym_cik)

    def type_level(sid):
        st = tstat[sid][1]
        return {"confirmed": EST, "resolved": EST, "single_source": NOT, "unknown": NOT, "conflict": CONFLICT}[st]  # fmt: skip

    audit, v5 = [], []
    for r in rows:
        case, rule, kind = r["case"], r["rule"], r["case"][0]
        sid = int(r["our_security_id"]) if r["our_security_id"].isdigit() else None
        gating, level, evidence = "core", EST, ""
        new = dict(r)
        if kind == "B":
            old, nsym = (s.strip() for s in r["symbols"].split("->"))
            a, b = sym_cik[(sid, old)], sym_cik[(sid, nsym)]
            how = link.get((sid, nsym), "?").split(":")[0]
            how = "corporate-action rename" if re.fullmatch(r"[0-9a-f-]{36}", how) else how
            if a & b:
                evidence = f"SEC: same CIK {min(a & b)} under {old} and {nsym}"
            elif a and b:
                level, evidence = (
                    JUDGMENT,
                    f"Alpaca {how} only; SEC: a different registrant under each symbol ({min(a)} / {min(b)})",
                )
                new["pass_if"] = (
                    "one id with the change dated, or two ids with the first ending where the second begins: both defensible, recorded (NOT APPLICABLE as pass or fail); an overlap or a gap is investigated"
                )
                new["if_failed"] = (
                    "CONDITIONAL (two ids are defensible: SEC shows a new registrant)"
                )
            else:
                level = NOT
                evidence = f"Alpaca {how} only; SEC filings under {'neither symbol' if not (a or b) else 'one symbol only'}"
                new["pass_if"] += (
                    f"; our link rests on one source ({evidence}): agreement is UNAVAILABLE, a split UNRESOLVED; both block final acceptance"
                )
                new["if_failed"] = "CONDITIONAL (our rename link rests on one source)"
        elif kind == "E":
            level, evidence = (
                JUDGMENT,
                "documented merge exception (SEC: same CIK; the company changed)",
            )
        elif kind == "C":
            syms = [s.strip() for s in r["symbols"].split("/")]
            ids = sorted(set().union(*(users[s] for s in syms)))
            bad = []
            for i in ids:
                for j in ids:
                    distinct_cik = sid_cik[i] and sid_cik[j] and not sid_cik[i] & sid_cik[j]
                    # one issuer: distinct only if both types are established and differ (common vs preferred)
                    distinct_type = sid_cik[i] & sid_cik[j] and type_level(i) == type_level(j) == EST and tstat[i][0] != tstat[j][0]  # fmt: skip
                    if i < j and not (distinct_cik or distinct_type):
                        bad.append(f"{i}/{j}")
            evidence = "SEC: distinct CIKs for " + ", ".join(f"{i}:{'/'.join(sorted(sid_cik[i])) or 'none'}" for i in ids)  # fmt: skip
            if bad:
                level = NOT
                new["pass_if"] += (
                    f"; securities {', '.join(bad)} are not distinguished by stored SEC evidence: agreement is UNAVAILABLE, a merge UNRESOLVED; both block final acceptance"
                )
                new["if_failed"] = "CONDITIONAL (one of the securities has no stored SEC identity)"
        elif kind == "A":
            if rule == "R4" and r["if_failed"].startswith("FAIL"):
                pair = [s.strip() for s in r["symbols"].split("/")]
                held = [s for s in pair if sec_class(s)]
                evidence = "SEC records for " + (", ".join(held) or "neither class")
                if len(held) == 2:
                    new["pass_if"] += (
                        "; R4 gates on separation and presence: a type or listing date without an established reference of ours is recorded as UNAVAILABLE (reported)"
                    )
                else:
                    level = NOT
                    new["pass_if"] += (
                        f"; the pair is not established by stored SEC records ({evidence}; the rest from Alpaca bars or Wikidata): agreement is UNAVAILABLE, a merge or a missing class UNRESOLVED; both block final acceptance"
                    )
                    new["if_failed"] = "CONDITIONAL (pair not established by stored SEC records)"
            elif r["if_failed"].startswith("FAIL"):
                evidence = "SEC document states the class as common stock"
            else:
                gating, level, evidence = "reported", NOT, "type unknown to us"
        elif kind == "F":
            t, st = tstat[sid]
            level = type_level(sid)
            evidence = f"{t} ({st}); sources: {','.join(sorted(tsrc[sid])) or 'none'}"
            gating = {"R7": "core", "R10": "core (rate)", "R8": "reported", "R11": "reported"}[rule]
            if rule == "R7" and level != EST:
                new["pass_if"] += (
                    f"; our type rests on {evidence}, not established: agreement is UNAVAILABLE, typed common UNRESOLVED; both block final acceptance"
                )
                new["if_failed"] = "CONDITIONAL (our type is not established)"
        elif kind == "G" and rule == "R13":
            evidence = "SIP consolidated tape (Alpaca), fixed-seed sample, no known defect bar"
        elif kind == "G":
            level, evidence = NOT, "our bar is a known defect (hybrid, partial day)"
            new["pass_if"] = (
                "recorded: the vendor's own full-day record is not independent of the vendor: it is UNRESOLVED until a second independent record agrees; the same defect is UNAVAILABLE (agreement with a known defect is never VERIFIED)"
            )
            new["if_failed"] = (
                "CONDITIONAL (recorded; blocks only where the bar decides a member: rows I)"
            )
        elif kind == "I":
            level, evidence = NOT, "uncertain decision: our window-day bar is a known defect"
            new["pass_if"] = (
                "the decision is settled only by a full-day record independent of the vendor under test (a second source agreeing with the vendor's record); the vendor's record alone leaves that member UNRESOLVED"
            )
            new["if_failed"] = (
                "CONDITIONAL (UNRESOLVED at that member until independently settled; blocks)"
            )
        elif kind == "H":
            # the FAIL (cannot rebuild, or a difference not traced) is observed on the vendor's own data
            evidence = "stored membership from SIP bars; a rebuild failure is observed directly" + (
                "; one member rests on a defect bar: judged under rows I"
                if "uncertain decision" in r["our_record"]
                else ""
            )
        elif kind == "D":
            st = r1[case]
            level = {"A": EST, "B": NOT, "D": EST}[st[0]]
            evidence = f"R1 buckets present/f1/f2/f3/f3a = {'/'.join(st)} (r1_outcomes_v4.tsv)"
            if st[0] != "D":
                assert "UNAVAILABLE and UNRESOLVED block final acceptance" in r["pass_if"], case
                new["pass_if"] = r["pass_if"].replace(
                    "UNAVAILABLE and UNRESOLVED block final acceptance", CORE_D
                )
            if r["if_failed"].startswith("FAIL"):
                new["if_failed"] = (
                    r["if_failed"].replace("or a scored date differs", "or field 1 differs")
                    + "; a confirmed difference in optional field 2, 3 or 3a rejects that field only"
                )
        if level == JUDGMENT:
            gating = "reported"
        changed = [k for k in r if r[k] != new[k]]
        agree, differ = OUT[level]
        if gating == "core" and level == EST and r["if_failed"].startswith("FAIL"):
            differ += " (FAIL)"
        audit.append((case, rule, r["symbols"], r["our_security_id"], evidence, level, gating, agree, differ,
                      r["if_failed"].split(" ")[0], new["if_failed"].split(" ")[0], ",".join(changed) or "-"))  # fmt: skip
        v5.append(new)

    # checks: nothing outside the listed rows moves; the class counts are the expected ones
    moved = Counter(a[0][0] for a in audit if a[-1] != "-")
    assert dict(moved) == EXPECTED_CHANGES, dict(moved)
    for key, col in (("4.4", -3), ("4.5", -2)):
        c = Counter(a[col] for a in audit)
        assert (c["FAIL"], c["CONDITIONAL"]) == EXPECTED_CLASSES[key], (key, c)
    for a in audit:  # a core FAIL-class row in 4.5 always rests on established evidence
        assert a[-2] != "FAIL" or (a[5] == EST and a[6] == "core"), a
    with open(sys.argv[1], "w") as f:
        f.write("case\trule\tsymbols\tsecurity_id\tevidence\tlevel\tgating\tif_vendor_agrees\tif_vendor_differs\tclass_4_4\tclass_4_5\tchanged\n")  # fmt: skip
        for a in audit:
            f.write("\t".join(map(str, a)) + "\n")
    with open(sys.argv[2], "w") as f:
        f.write("\t".join(rows[0]) + "\n")
        for r in v5:
            f.write("\t".join(r.values()) + "\n")
    by = defaultdict(Counter)
    for a in audit:
        for rl in a[1].split(", "):
            by[rl][a[5]] += 1
    for rl in sorted(by, key=lambda x: int(x[1:])):
        print(f"{rl:4}", dict(sorted(by[rl].items())))
    print("rows changed:", dict(sorted(moved.items())))
    print("FAIL / CONDITIONAL: 4.4", EXPECTED_CLASSES["4.4"], "-> 4.5", EXPECTED_CLASSES["4.5"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
