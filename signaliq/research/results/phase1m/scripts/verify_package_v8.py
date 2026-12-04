#!/usr/bin/env python3
# ruff: noqa: E501
"""Verify the acceptance rules' current version and its evaluation package (read-only). Version 8.

Versions 1 to 7 are kept unchanged. Version 8 is version 7 for revision 4.7 (verifier corrected):
the tamper suite runs twice on the scratch copy, with the current row "preferred candidate (NOT
ACTIVE)" and "ACTIVE", and every tampering must actually change the file (V1, V2); it checks that
4.7 changes no criteria (sections 1-8 of the rationale equal 4.6's apart from section letters) and
that every other file of the 4.6 manifest is carried with the same checksum. Version 7's
description follows.

Version 7.

Versions 1 to 6 are kept unchanged. Version 7 is version 6 for revision 4.6 (text only): it also
checks that the rationale's section 7c and the package state the three rules (disclosure of
rejected optional fields; no false validation claims; core requirements cannot be relabelled), and
that 4.6 is text-only: every file of the 4.5 manifest except the rationale, the package and the
verifier is carried into the 4.6 manifest with the same checksum. Version 6's description follows.

Version 6.

Versions 1 to 5 are kept unchanged. Version 6 is version 5 for revision 4.5 (one evidence standard
for every rule; core requirements separated from optional capabilities): it also regenerates the
evidence audit and test set v5 (evidence_audit_v5.py, which asserts that every FAIL-class row rests
on established evidence), checks that test set v5 differs from v4 only in the PASS and FAIL texts of
the 219 listed rows, that every class change since 4.1 is explained, that the rationale has the
evidence audit table (7a), the five-outcome table for R1-R16 (7b) and the core/optional split with
the optional-field verdicts (7c), that D17 is flagged as a treatment change, that the thresholds
are those of revision 4.4, and that the ledger's current row names this verifier. Version 5's
description follows.

Version 5.

Versions 1 to 4 are kept unchanged. Version 5 is version 4 for revision 4.4 (missing evidence
blocks acceptance): it regenerates test set v4 and r1_outcomes_v4 (which checks every D row's text
against the per-field outcome states), checks that test set v4 differs from v3 only in the D rows'
PASS text and the sample file's name, that no non-blocking wording remains, that UNAVAILABLE and
the result EVIDENCE INCOMPLETE are defined as blocking in the rationale and the package, that the
per-field outcome table in the rationale equals r1_outcomes_v4, that the consolidated R1-R16 table
is complete, and that the ledger's current row names this verifier. Version 4's description follows.

Version 4.

Versions 1 to 3 are kept unchanged. Version 4 is version 3 for revision 4.3: it also regenerates
the R1 denominator reconciliation (r1_denominators_v3, which asserts that only the 8 conditional
matches leave R1 and that each leaves every denominator it was in), checks that the five R1
outcomes are defined, that missing notice text never yields a scored or VERIFIABLE date, and that
the notice counts (12 / 50 / 41) and security counts (10 / 2 / 43 / 37 / 5) agree across the
evidence files, the rationale and the package. Version 3's description follows.

Versions 1 and 2 are kept unchanged. Version 3 is version 2 for revision 4.2: it also regenerates
form25_evidence_v3 (match strength, every notice date), reconciles test set v3 against v2 (only
the 8 conditional Form 25 matches change class), and re-proves revision 4.1: its audit and test set
regenerate byte for byte with 371 FAIL-class / 315 CONDITIONAL-class. Otherwise as version 2:
- reads the version pointer: the single current row of research/plans/rules_versions.txt;
- checks every checksum in that row's manifest, and that the manifest, the ledger and the package
  all name the same rationale (the package exactly one);
- regenerates the Form 25 review, the ended-securities audit and the test set into a scratch
  directory and compares them byte for byte; the 100 sample bars must equal version 1's;
- recomputes every count, checks every test row's rule reference against the rationale's table,
  checks that no withdrawn rule text remains, that the date fields are named consistently, and
  that the D4 test reproduces its worked examples;
- checks the earlier manifests are unchanged (they are records);
- tamper test: on a scratch copy, changing any covered file, the package's rationale link, or the
  pointer must make verification fail.

    python research/results/phase1m/scripts/verify_package_v8.py SCRATCH_DIR
"""

import csv
import hashlib
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
R = ROOT / "research/results/phase1m"
CURRENT = ("preferred candidate (NOT ACTIVE)", "ACTIVE")
WITHDRAWN = [r"filing-to-effective", r"\b(10|ten|3|three) sessions?\b", r"\bwindow\b", r"more than 2%",
             r"2% on established", r"rationale 3[ab]", r"\(3[ab]\)", r"calculated"]  # fmt: skip
ALLOWED = [r"a calculated date is never a reference", r"window day"]  # explanatory, not a rule
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def pointer(root: Path):
    rows = [
        [c.strip() for c in line.split("|")]
        for line in (root / "research/plans/rules_versions.txt").read_text().splitlines()
        if line.strip() and not line.startswith(("#", "revision"))
    ]
    return rows, [r for r in rows if r[3] in CURRENT]


def manifest(root: Path, path: str):
    return [
        line.split(None, 1)
        for line in (root / path).read_text().splitlines()
        if len(line.split()) == 2 and len(line.split()[0]) == 64
    ]


def integrity(root: Path) -> list[str]:
    """Pointer, manifest and linkage problems under root (empty = sound)."""
    problems = []
    _, current = pointer(root)
    if len(current) != 1:
        return [f"{len(current)} current rows in the ledger (exactly 1 required)"]
    rationale, man = current[0][1], current[0][2]
    entries = manifest(root, man)
    for digest, path in entries:
        if not (root / path).exists() or sha(root / path) != digest:
            problems.append(f"checksum differs: {path}")
    paths = {p for _, p in entries}
    if rationale not in paths:
        problems.append("the manifest does not cover the pointer's rationale")
    package = [p for p in paths if "provider_evaluation_plan" in p]
    if len(package) != 1:
        problems.append("the manifest must cover exactly one package")
    else:
        named = set(
            re.findall(r"acceptance_threshold_rationale\w*\.md", (root / package[0]).read_text())
        )
        if named != {Path(rationale).name}:
            problems.append(
                f"the package names {sorted(named)}, the pointer {Path(rationale).name}"
            )
    for need in (
        "difficult_cases_v4.tsv",
        "difficult_cases_v4.py",
        "difficult_cases_v5.tsv",
        "evidence_audit_v5.py",
        "evidence_audit_v5.tsv",
        "verify_package_v8.py",
        "r1_outcomes_v4.py",
        "r1_outcomes_v4.tsv",
        "r1_denominators_v3.py",
        "r1_denominators_v3.tsv",
        "form25_evidence_v3.py",
    ):
        if not any(p.endswith(need) for p in paths):
            problems.append(f"the manifest does not cover {need}")
    return problems


def run(script, *args):
    subprocess.run(
        [sys.executable, str(R / "scripts" / script), *map(str, args)],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )


def main() -> int:
    scratch = Path(sys.argv[1])
    scratch.mkdir(parents=True, exist_ok=True)

    # 1. pointer, manifest, linkage
    rows, current = pointer(ROOT)
    check(
        "ledger lists revisions 2, 3, 4, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7",
        [r[0] for r in rows] == ["2", "3", "4", "4.1", "4.2", "4.3", "4.4", "4.5", "4.6", "4.7"],
        [r[0] for r in rows],
    )
    check("exactly one current row (the pointer)", len(current) == 1, [r[0] for r in current])
    check("every ledger row has 8 columns; the current row names verify_package_v8.py as its verifier",
          all(len(r) == 8 for r in rows) and bool(current) and current[0][6].startswith("research/results/phase1m/scripts/verify_package_v8.py"))  # fmt: skip
    status = current[0][3] if current else "-"
    check(
        f"current rules: revision {current[0][0] if current else '-'}, {status}", status in CURRENT
    )
    problems = integrity(ROOT)
    check(
        "manifest checksums, rationale link and package link all consistent",
        not problems,
        "; ".join(problems),
    )
    for r in rows:
        if r[3] == "superseded":
            ok = all((ROOT / p).exists() and sha(ROOT / p) == d for d, p in manifest(ROOT, r[2]))
            check(f"superseded revision {r[0]}: manifest still matches its files", ok)

    # 2. byte-for-byte regeneration
    recorded_sample = "12f704579073b0bfc75d9f4219467da9c6f0aded6593126f30e8f3bc229f2937"
    sample = ROOT / "data/phase1m/sample_bar_values_v4.tsv"
    run("form25_review_v2.py", scratch / "f25n.tsv", scratch / "f25s.tsv")
    check(
        "Form 25 review v2 regenerates byte for byte",
        sha(scratch / "f25n.tsv") == sha(R / "form25_review_v2.tsv"),
    )
    check(
        "Form 25 securities v2 regenerates byte for byte",
        sha(scratch / "f25s.tsv") == sha(R / "form25_securities_v2.tsv"),
    )
    run(
        "form25_evidence_v3.py", scratch / "f25n3.tsv", scratch / "f25s3.tsv"
    )  # asserts 0 missed dates
    check(
        "Form 25 evidence v3 (notices, securities) regenerates byte for byte; 0 effective dates missed",
        sha(scratch / "f25n3.tsv") == sha(R / "form25_notices_v3.tsv")
        and sha(scratch / "f25s3.tsv") == sha(R / "form25_securities_v3.tsv"),
    )
    run("ended_securities_audit_v3.py", scratch / "audit.tsv")
    check(
        "ended audit v3 regenerates byte for byte",
        sha(scratch / "audit.tsv") == sha(R / "ended_securities_audit_v3.tsv"),
    )
    run("difficult_cases_v4.py", scratch / "cases.tsv")
    check(
        "test set v4 regenerates byte for byte",
        sha(scratch / "cases.tsv") == sha(R / "difficult_cases_v4.tsv"),
    )
    run(
        "evidence_audit_v5.py", scratch / "ea.tsv", scratch / "cases5.tsv"
    )  # asserts its own counts
    check(
        "evidence audit and test set v5 regenerate byte for byte; every FAIL-class row rests on established evidence",
        sha(scratch / "ea.tsv") == sha(R / "evidence_audit_v5.tsv")
        and sha(scratch / "cases5.tsv") == sha(R / "difficult_cases_v5.tsv"),
    )
    run("r1_outcomes_v4.py", scratch / "r1o.tsv")  # asserts states == every D row's text
    check(
        "R1 outcomes per field regenerate byte for byte, consistent with every D row's text",
        sha(scratch / "r1o.tsv") == sha(R / "r1_outcomes_v4.tsv"),
    )
    run("r1_denominators_v3.py", scratch / "r1.tsv")  # asserts the reconciliation
    check(
        "R1 reconciliation regenerates byte for byte: only the 8 leave R1, each from every denominator it was in",
        sha(scratch / "r1.tsv") == sha(R / "r1_denominators_v3.tsv"),
    )
    # revision 4.1 (superseded) still reproduces: 371 / 315
    run("ended_securities_audit_v2.py", scratch / "audit2.tsv")
    run("difficult_cases_v2.py", scratch / "cases2.tsv")
    with (scratch / "cases2.tsv").open() as f:
        c2 = Counter(r["if_failed"].split(" ")[0] for r in csv.DictReader(f, delimiter="\t"))
    check(
        "revision 4.1: audit v2 and test set v2 regenerate byte for byte, 371 FAIL / 315 CONDITIONAL",
        sha(scratch / "audit2.tsv") == sha(R / "ended_securities_audit_v2.tsv")
        and sha(scratch / "cases2.tsv") == sha(R / "difficult_cases_v2.tsv")
        and (c2["FAIL"], c2["CONDITIONAL"]) == (371, 315),
        dict(c2),
    )
    check(
        "100 sample bars identical to version 1 (12f70457...)",
        sha(sample) == recorded_sample == sha(ROOT / "data/phase1m/sample_bar_values.tsv"),
    )
    check("sample values not tracked by git",
          subprocess.run(["git", "ls-files", "--error-unmatch", str(sample)], cwd=ROOT, capture_output=True).returncode != 0)  # fmt: skip

    # 3. counts and reconciliation with version 1
    with (R / "difficult_cases_v5.tsv").open() as f:
        rows2 = list(csv.DictReader(f, delimiter="\t"))
    with (R / "difficult_cases_v4.tsv").open() as f:
        rows4 = list(csv.DictReader(f, delimiter="\t"))
    with (R / "evidence_audit_v5.tsv").open() as f:
        audit = list(csv.DictReader(f, delimiter="\t"))
    with (R / "difficult_cases_v3.tsv").open() as f:
        rows3 = list(csv.DictReader(f, delimiter="\t"))
    with (R / "difficult_cases_v2.tsv").open() as f:
        rows1 = list(csv.DictReader(f, delimiter="\t"))
    cls = lambda r: r["if_failed"].split(" ")[0]  # noqa: E731
    diff43 = Counter(
        (a["case"][0], k) for a, b in zip(rows3, rows4, strict=True) for k in a if a[k] != b[k]
    )
    diff54 = Counter(
        (a["case"][0], k) for a, b in zip(rows4, rows2, strict=True) for k in a if a[k] != b[k]
    )
    check("test set v5 vs v4: only PASS / FAIL texts of A7 B17 C8 D144 F32 G7 I4 differ, as the audit lists",
          diff54 == {("A", "pass_if"): 7, ("A", "if_failed"): 2, ("B", "pass_if"): 17, ("B", "if_failed"): 17,
                     ("C", "pass_if"): 8, ("C", "if_failed"): 8, ("D", "pass_if"): 144, ("D", "if_failed"): 106,
                     ("F", "pass_if"): 32, ("F", "if_failed"): 32, ("G", "pass_if"): 7, ("G", "if_failed"): 7,
                     ("I", "pass_if"): 4, ("I", "if_failed"): 4}
          and {a["case"] for a in audit if a["changed"] != "-"} == {a["case"] for a, b in zip(rows4, rows2, strict=True) if a != b}, dict(diff54))  # fmt: skip
    check("every FAIL-class row of v5 is core and ESTABLISHED in the audit; every not-established core row is CONDITIONAL",
          all((a["class_4_5"] == "FAIL") <= (a["level"] == "ESTABLISHED" and a["gating"] == "core") for a in audit)
          and all(a["class_4_5"] == "CONDITIONAL" for a in audit if a["gating"] == "core" and a["level"] != "ESTABLISHED")
          and [a["class_4_5"] for a in audit] == [cls(r) for r in rows2])  # fmt: skip
    check("test set v4 vs v3 (revision 4.4): only the 153 D PASS texts and the 100 G sample-file names differ",
          diff43 == {("D", "pass_if"): 153, ("G", "our_record"): 100}, dict(diff43))  # fmt: skip
    check("686 cases; same cases, order and securities as version 2",
          len(rows2) == 686 and [(r["case"], r["symbols"], r["our_security_id"]) for r in rows1] == [(r["case"], r["symbols"], r["our_security_id"]) for r in rows2])  # fmt: skip
    check("by category A44 B102 C36 D153 E1 F180 G107 H59 I4",
          dict(Counter(r["case"][0] for r in rows2)) == {"A": 44, "B": 102, "C": 36, "D": 153, "E": 1, "F": 180, "G": 107, "H": 59, "I": 4})  # fmt: skip
    fails = sum(cls(r) == "FAIL" for r in rows2)
    check("304 FAIL-class / 382 CONDITIONAL-class, nothing else (4.4: 363 / 323)",
          (fails, sum(cls(r) == "CONDITIONAL" for r in rows2)) == (304, 382) and Counter(cls(r) for r in rows4) == {"FAIL": 363, "CONDITIONAL": 323}, fails)  # fmt: skip
    changed = Counter(
        (r1["case"][0], cls(r1), cls(r2))
        for r1, r2 in zip(rows1, rows2, strict=True)
        if cls(r1) != cls(r2)
    )
    check("every class change vs v2 (4.1) explained: 8 D (D9); then B 17 (D12), C 8 (D13), A 2 (D14), F 32 (D15), all FAIL->CONDITIONAL",
          changed == {("D", "FAIL", "CONDITIONAL"): 8, ("B", "FAIL", "CONDITIONAL"): 17, ("C", "FAIL", "CONDITIONAL"): 8,
                      ("A", "FAIL", "CONDITIONAL"): 2, ("F", "FAIL", "CONDITIONAL"): 32}, dict(changed))  # fmt: skip
    with (R / "form25_securities_v3.tsv").open() as f:
        cond = sorted(
            r["symbol"]
            for r in csv.DictReader(f, delimiter="\t")
            if r["form25_result"].startswith("own class, CONDITIONAL")
        )
    check("the 8 D changes are exactly the conditional Form 25 matches",
          sorted(r2["symbols"] for r1, r2 in zip(rows1, rows2, strict=True) if r1["case"][0] == "D" and cls(r1) != cls(r2)) == cond == sorted(["GOLD", "SE", "SNOW", "FTCH", "LK", "BTU", "TLN", "BETS"]))  # fmt: skip
    check("D: 106 FAIL-class", sum(r["case"][0] == "D" and cls(r) == "FAIL" for r in rows2) == 106)
    with (R / "critical_47_review.tsv").open() as f:
        c47 = {r["security_id"] for r in csv.DictReader(f, delimiter="\t")}
    est = {a["case"] for a in audit if a["level"] == "ESTABLISHED"}
    check("the 47 are exactly the R7 rows; FAIL-class exactly the 15 whose type is established",
          {r["our_security_id"] for r in rows2 if r["rule"] == "R7"} == c47
          and {r["case"] for r in rows2 if r["rule"] == "R7" and cls(r) == "FAIL"} == {r["case"] for r in rows2 if r["rule"] == "R7"} & est
          and sum(r["rule"] == "R7" and cls(r) == "FAIL" for r in rows2) == 15)  # fmt: skip
    check("F rules: R7 47, R8 29, R10 16, R11 88",
          dict(Counter(r["rule"] for r in rows2 if r["case"][0] == "F")) == {"R7": 47, "R8": 29, "R10": 16, "R11": 88})  # fmt: skip

    # 4. rule references
    rationale = (ROOT / current[0][1]).read_text() if current else ""
    defined = set(re.findall(r"^\| \*\*(R\d+)\*\* \|", rationale, re.M))
    check(
        "rationale table defines R1-R16", defined == {f"R{i}" for i in range(1, 17)}, len(defined)
    )
    refs = [set(r["rule"].split(", ")) for r in rows2]
    check(
        "every test row names a rule defined in the rationale",
        all(x and x <= defined for x in refs),
    )
    package = (ROOT / "research/plans/provider_evaluation_plan_v8.md").read_text()
    check("every package hard failure cites a defined rule",
          all(set(re.findall(r"R\d+", line)) <= defined and re.search(r"R\d+", line) for line in package.splitlines() if re.match(r"\| H\d \|", line)))  # fmt: skip

    # 5. withdrawn rules: none active in the test set or the package
    hits = []
    for r in rows2:
        for col in ("verify", "pass_if", "if_failed", "our_record", "dates"):
            text = r[col]
            for a in ALLOWED:
                text = re.sub(a, "", text, flags=re.I)
            hits += [(r["case"], col, p) for p in WITHDRAWN if re.search(p, text, re.I)]
    check("test set: 0 active references to withdrawn rules", not hits, hits[:3])
    pkg = re.sub(
        r"The rules of version 1 of\nthis package \(.*?\) are withdrawn\.", "", package, flags=re.S
    )
    phits = [p for p in WITHDRAWN[:5] if re.search(p, pkg, re.I)]
    check("package: 0 active references to withdrawn rules", not phits, phits)

    # 6. date fields named consistently
    fields = [
        "last exchange trading",
        "Form 25 filing date",
        "effective date",
        "suspension date",
        "OTC trading",
        "inactive date",
    ]
    check("rationale names the six date fields (1, 2, 3, 3a, 4, 5)", all(re.search(rf"\| \*\*{n}\*\* \| \*\*.*{re.escape(f)}", rationale, re.I) for n, f in zip(["1", "2", "3", "3a", "4", "5"], fields, strict=True)))  # fmt: skip
    q7 = package[package.index("7. **Date fields.**") : package.index("8. **Prices.**")]
    check("package question 7 asks about all six, including the suspension date",
          all(t in q7 for t in ("(1)", "(2)", "(3)", "(3a)", "(4)", "(5)", "suspension")))  # fmt: skip
    dfields = {
        m for r in rows2 if r["case"][0] == "D" for m in re.findall(r"field (\w+) \(", r["pass_if"])
    }
    check(
        "test-set D rows cite only fields 1, 2, 3, 3a",
        dfields == {"1", "2", "3", "3a"},
        sorted(dfields),
    )
    check("D rows score field 2 for 84, field 3 for 10, field 3a for 7; the 8 conditional are recorded only",
          (sum("field 2 (Form 25 filing date) exact" in r["pass_if"] for r in rows2), sum("(stated in the notice)" in r["pass_if"] for r in rows2),
           sum("field 3a (suspension date) exact" in r["pass_if"] for r in rows2), sum("rests on our universe" in r["pass_if"] for r in rows2)) == (84, 10, 7, 8))  # fmt: skip

    # 6b. R1 outcomes, and missing notice text never counts as evidence
    outcomes = rationale[rationale.index("### R1 outcomes") :]
    check("rationale defines the five R1 outcomes",
          all(re.search(rf"^\| \*\*{o}\*\* \|", outcomes, re.M) for o in ("NOT APPLICABLE", "VERIFIED", "UNAVAILABLE", "CONFIRMED MISMATCH", "UNRESOLVED")))  # fmt: skip
    check("package names the five R1 outcomes",
          all(o in package for o in ("NOT APPLICABLE", "VERIFIED", "UNAVAILABLE", "CONFIRMED MISMATCH", "UNRESOLVED")))  # fmt: skip
    with (R / "form25_notices_v3.tsv").open() as f:
        notices = list(csv.DictReader(f, delimiter="\t"))
    with (R / "form25_securities_v3.tsv").open() as f:
        f25s = list(csv.DictReader(f, delimiter="\t"))
    with (R / "r1_denominators_v3.tsv").open() as f:
        r1 = {r["security_id"]: r for r in csv.DictReader(f, delimiter="\t")}
    ex = Counter(r["exhibit"] for r in notices)
    st = Counter(r["effective_date_status"].split(":")[0].split(" (")[0] for r in f25s)
    nostore = {r["security_id"] for r in f25s if "not stored" in r["effective_date_status"]}
    check("evidence files: notices 12 body stored / 50 stating nothing / 41 not stored",
          (ex["body stored"], ex["stored, states nothing"], ex["listed, NOT stored"]) == (12, 50, 41), dict(ex))  # fmt: skip
    check("evidence files: securities 10 stated confirmed / 2 stated conditional / 43 no date / 37 not stored / 5 n/a",
          (st["stated in a confirmed own-class notice"], st["stated, but the class match is conditional"],
           sum("states no date" in r["effective_date_status"] for r in f25s), len(nostore), st["not applicable"]) == (10, 2, 43, 37, 5), dict(st))  # fmt: skip
    norm = lambda t: re.sub(r"\s+", " ", t)  # noqa: E731
    check("rationale states the same notice and security counts",
          all(x in norm(rationale) for x in ("| exhibit body stored (each states its effective date) | 12 |", "| exhibit stored, states nothing | 50 |", "| exhibit listed, **not stored** | 41 |",
                                             "| effective date stated, confirmed match | 10 |", "(LK, BETS) | 2 |", "(42 confirmed + 1 conditional) | 43 |", "(32 confirmed + 5 conditional) | 37 |", "unresolved 1) | 5 |")))  # fmt: skip
    check("package states the same notice and security counts",
          all(x in norm(package) for x in ("body stored 12", "stating nothing 50", "not stored 41", "confirmed match 10", "conditional match 2", "states no date 43", "not stored 37", "no matched notice 5")))  # fmt: skip
    body_confirmed = {
        r["security_id"]
        for r in notices
        if r["exhibit"] == "body stored" and r["match_strength"] == "confirmed"
    }
    scored3 = {
        r["our_security_id"]
        for r in rows2
        if "(stated in the notice)" in r["pass_if"]
        or "field 3a (suspension date) exact" in r["pass_if"]
    }
    verif3 = {
        k
        for k, r in r1.items()
        if r["ref_4_2_field3"].startswith("VERIFIABLE")
        or r["ref_4_2_field3a"].startswith("VERIFIABLE")
    }
    check("missing notice text never counts: every scored field 3 / 3a rests on a stored, confirmed notice body",
          scored3 == verif3 and verif3 <= body_confirmed and not (verif3 & nostore), sorted(verif3 - body_confirmed))  # fmt: skip
    check("the 37 securities with notice text not stored: field 3 UNAVAILABLE, field 3a UNAVAILABLE",
          all(r1[k]["ref_4_2_field3"].startswith("UNAVAILABLE") and r1[k]["ref_4_2_field3a"].startswith("UNAVAILABLE") for k in nostore))  # fmt: skip

    # 6c. revision 4.4: missing evidence blocks; no non-blocking wording; consolidated table
    sec2 = rationale[rationale.index("## 2.") : rationale.index("## 3.")]
    check("rationale: ACCEPTED requires no open UNAVAILABLE; EVIDENCE INCOMPLETE defined as not accepted",
          "no open UNAVAILABLE outcome" in sec2 and "| **NOT ACCEPTED: EVIDENCE INCOMPLETE** |" in sec2 and "no open UNAVAILABLE outcome" in rationale[rationale.index("**ACCEPTED** ="):])  # fmt: skip
    unav = next(line for line in outcomes.splitlines() if line.startswith("| **UNAVAILABLE** |"))
    na = next(line for line in outcomes.splitlines() if line.startswith("| **NOT APPLICABLE** |"))
    check("R1 outcomes: UNAVAILABLE blocks final acceptance and is never VERIFIED; NOT APPLICABLE covers optional fields not offered",
          "blocks final acceptance" in unav and "never VERIFIED" in unav and "optional field" in na and "does not block" not in unav)  # fmt: skip
    check("package: UNAVAILABLE blocks; EVIDENCE INCOMPLETE named; no non-blocking wording",
          "**blocks final acceptance**" in norm(package) and "EVIDENCE INCOMPLETE" in package and "does not block" not in package)  # fmt: skip
    drows = [r for r in rows2 if r["case"][0] == "D"]
    check("test set: no D row says 'not scored'; every D row with an R1 event says presence and field 1 are core and fields 2-4 optional",
          not any("not scored" in r["pass_if"] for r in drows)
          and all("presence and field 1 are core: UNAVAILABLE and UNRESOLVED block final acceptance; fields 2, 3, 3a and 4 are optional" in r["pass_if"] or "R1 NOT APPLICABLE" in r["pass_if"] for r in drows)
          and all("rejects that field only" in r["if_failed"] for r in drows if cls(r) == "FAIL"))  # fmt: skip  # fmt: skip
    with (R / "r1_outcomes_v4.tsv").open() as f:
        states = [r["states"] for r in csv.DictReader(f, delimiter="\t")]
    table = {
        m.group(1): tuple(int(x) for x in m.groups()[1:])
        for m in re.finditer(
            r"^\| (present|1 last|2 Form|3 effective|3a suspension)[^|]*\| (\d+) \| (\d+) \| (\d+) \| (\d+) \|",
            outcomes,
            re.M,
        )
    }
    measured = {
        name: tuple(sum(s[i] == k for s in states) for k in "ABCD")
        for i, name in enumerate(("present", "1 last", "2 Form", "3 effective", "3a suspension"))
    }
    check("rationale's per-field outcome table equals r1_outcomes_v4", table == measured, measured)
    sec7 = rationale[rationale.index("## 7.") : rationale.index("## 8.")]
    s7a = sec7[sec7.index("### 7a.") : sec7.index("### 7b.")]
    s7b = sec7[sec7.index("### 7b.") : sec7.index("### 7c.")]
    s7c = sec7[sec7.index("### 7c.") :]
    t7a = [line for line in s7a.splitlines() if re.match(r"\| \*\*R\d+\*\* \|", line)]
    t7b = [line for line in s7b.splitlines() if re.match(r"\| \*\*R\d+\*\*", line)]
    check("7a evidence audit: R1-R16, 9 columns each: sources, single-source, missing evidence, agreement-without-support",
          [re.match(r"\| \*\*(R\d+)", x).group(1) for x in t7a] == [f"R{i}" for i in range(1, 17)] and all(x.count(" | ") == 8 for x in t7a)
          and "| Rule | Evidence sources (ours) | Cases | Established | Single source | Missing evidence | Conflict / judgment | Agreement a pass without support (4.4) | 4.5 |" in s7a)  # fmt: skip
    check("7b five outcomes: R1 (core and optional rows) and R2-R16, 8 columns each",
          [re.match(r"\| \*\*(R\d+)", x).group(1) for x in t7b] == ["R1", "R1"] + [f"R{i}" for i in range(2, 17)] and all(x.count(" | ") == 7 for x in t7b)
          and "| Rule | Core or optional | Denominator and threshold | VERIFIED | CONFIRMED MISMATCH | UNAVAILABLE | UNRESOLVED | NOT APPLICABLE |" in s7b)  # fmt: skip
    check("7c: core and optional listed; optional verdicts ESTABLISHED / NOT ESTABLISHED / REJECTED; optional never blocks",
          all(x in s7c for x in ("**Core (gating):**", "never blocks, never fails, never lowers", "| **ESTABLISHED** |", "| **NOT ESTABLISHED** |", "| **REJECTED** |")))  # fmt: skip
    check("D17 flagged as a treatment change; 93 core cases stated as open under full agreement",
          "Treatment change, flagged for your decision" in rationale and "93 core cases open" in norm(rationale))  # fmt: skip
    # revision 4.6: the three rules, in the rationale (section 7c) and the package; text only
    rules = (
        (
            "1. **Disclosure.** Every vendor evaluation report identifies each REJECTED optional field by name",
            "states that it failed validation",
        ),
        (
            "2. **No false validation claims.** SignalIQ never describes a REJECTED field as verified, reliable",
            "Vendor marketing or documentation claims do not override SignalIQ's evidence",
        ),
        (
            "3. **Core requirements cannot be relabelled.**",
            "How a vendor categorises or labels its own features",
        ),
    )
    for n, (a, b) in enumerate(rules, 1):
        check(f"rule {n} of 4.6 ({a.split('**')[1]}) stated in rationale section 7c and in the package",
              norm(a) in norm(s7c) and norm(b) in norm(s7c) and norm(a) in norm(package) and norm(b) in norm(package))  # fmt: skip
    m45 = {p: h for h, p in manifest(ROOT, "research/plans/acceptance_rules_r4_6.sha256")}
    m46 = {p: h for h, p in manifest(ROOT, current[0][2])} if current else {}
    swap = {
        "acceptance_threshold_rationale_r4_6.md",
        "provider_evaluation_plan_v7.md",
        "verify_package_v7.py",
    }
    carried = {p: h for p, h in m45.items() if Path(p).name not in swap}
    check("4.7 changes no criteria file: the other 23 files of the 4.6 manifest (test set v5, evidence audit, ...) carried with identical checksums",
          len(carried) == 23 and all(m46.get(p) == h for p, h in carried.items()) and len(m46) == len(m45)
          and {Path(p).name for p in set(m46) - set(m45)} == {"acceptance_threshold_rationale_r4_7.md", "provider_evaluation_plan_v8.md", "verify_package_v8.py"})  # fmt: skip
    old = (ROOT / "research/plans/acceptance_threshold_rationale_r4_4.md").read_text()
    o7 = old[old.index("## 7.") : old.index("## 8.")]
    keep = (
        "errors ≤ 1% of resolved, rounded down",
        "errors ≤ 3% of resolved, rounded down",
        "0.5% close / 2% volume",
        "0 errors",
        "| 100% |",
        "5 of 510",
        "1 of 36",
    )
    check("thresholds unchanged from revision 4.4 (R1-R5, R16 100%; R7 0 errors; R9 1%; R10 3%; R13 0.5% / 2%)",
          all(k in o7 for k in keep[:5]) and all(k.strip("| ") in rationale for k in keep), [k for k in keep if k.strip("| ") not in rationale])  # fmt: skip  # fmt: skip
    prev = (ROOT / "research/plans/acceptance_threshold_rationale_r4_6.md").read_text()
    body = lambda t: t[t.index("## 1. Principles") : t.index("## 9.")]  # noqa: E731
    check("4.7 changes no criteria: rationale sections 1-8 equal 4.6's apart from the section letters 0a -> 0b",
          body(rationale) == body(prev).replace("(section 0a)", "(section 0b)") and body(rationale) != body(prev))  # fmt: skip

    # 7. D4
    out = subprocess.run(
        [sys.executable, str(R / "scripts/systematic_test.py")], capture_output=True, text=True
    )
    check(
        "D4 test reproduces its 7 worked examples",
        out.returncode == 0 and out.stdout.count("\n") == 7,
    )

    # 8. tamper test on a scratch copy, under both current statuses (V1): each change must be
    # caught, and each tampering must actually change the file, or it would pass silently (V2)
    copy = scratch / "tamper"
    shutil.rmtree(copy, ignore_errors=True)
    covered = [p for _, p in manifest(ROOT, current[0][2])] + [
        "research/plans/rules_versions.txt",
        current[0][2],
    ]
    for p in covered:
        (copy / p).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / p, copy / p)
    ledger = copy / "research/plans/rules_versions.txt"
    base = ledger.read_text()

    def set_status(text, old, new, first_only=False):
        out, done = [], False
        for line in text.splitlines(keepends=True):
            cells = line.split(" | ")
            if len(cells) == 8 and cells[3] in old and not (first_only and done):
                cells[3], done = new, True
                line = " | ".join(cells)
            out.append(line)
        return "".join(out)

    for status in CURRENT:
        tag = f"tamper test ({status})"
        ledger.write_text(set_status(base, CURRENT, status))
        start = ledger.read_text()
        cur = pointer(copy)[1]
        check(
            f"{tag}: the copy's single current row has this status",
            len(cur) == 1 and cur[0][3] == status,
        )
        check(f"{tag}: the untouched copy verifies", not integrity(copy), integrity(copy))
        caught = 0
        for p in covered[:-2]:
            original = (copy / p).read_bytes()
            (copy / p).write_bytes(original + b"\n")
            caught += bool(integrity(copy))
            (copy / p).write_bytes(original)
        check(
            f"{tag}: changing each covered file is caught ({caught} of {len(covered) - 2})",
            caught == len(covered) - 2,
        )
        pkg_path = copy / next(p for p in covered if "provider_evaluation_plan" in p)
        original = pkg_path.read_text()
        tampered = original.replace(
            Path(current[0][1]).name, "acceptance_threshold_rationale_r4_6.md"
        )
        pkg_path.write_text(tampered)
        linkage = integrity(copy)
        pkg_path.write_text(original)
        check(
            f"{tag}: a package pointing at another rationale is caught (the tampering changed it)",
            tampered != original and any("package names" in x for x in linkage),
            linkage,
        )
        for name, tampered in (
            ("two current rows", set_status(start, ("superseded",), status, first_only=True)),
            ("no current row", set_status(start, CURRENT, "superseded")),
        ):
            ledger.write_text(tampered)
            check(
                f"{tag}: {name} in the ledger is caught (the tampering changed it)",
                tampered != start and bool(integrity(copy)),
            )
        ledger.write_text(start)
    shutil.rmtree(copy)

    width = max(len(n) for n, *_ in results)
    for name, ok, detail in results:
        print(f"{'OK  ' if ok else 'FAIL'} {name:{width}}  {detail}")
    bad = sum(not ok for _, ok, _ in results)
    print(f"\n{len(results) - bad} of {len(results)} checks passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
