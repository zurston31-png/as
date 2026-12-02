#!/usr/bin/env python3
# ruff: noqa: E501
"""Form 25 evidence, version 3 (read-only; stored data only). Builds on form25_review_v2's outputs.

Audit 1, class match strength. A level-2 ("unique title") match proves uniqueness only within our
universe. It is confirmed independently when the issuer's own stored filing, from the notice's year
or earlier, lists the classes registered under Section 12(b) and exactly one of them is of the
security's type. Otherwise it rests on our universe being complete: conditional, never a
confirmation.
  confirmed    level 1 (direct), or level 2 with that 12(b) evidence
  conditional  level 2 without it
  (level 3 / 4 notices never match; unchanged from version 2)

Audit 2, dates in every notice. All 103 notices are read in full: every date expression in the
notice documents (not only the effective-date pattern), classified by the words before it, and the
exhibit's storage state: body stored / stored but states nothing / listed in the index but not
stored (its content unknown: a date it may state cannot be established).

    python research/results/phase1m/scripts/form25_evidence_v3.py NOTICES.tsv SECURITIES.tsv
"""

import contextlib
import csv
import re
import sqlite3
import sys
import zlib
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from form25_review_v2 import keys_under, text

ROOT = Path(__file__).resolve().parents[4]
R = ROOT / "research/results/phase1m"
M = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
ANY_DATE = re.compile(
    rf"(?i)\b(?:(?:{M})[a-z]*\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}}|\d{{1,2}}\s+(?:{M})[a-z]*\.?,?\s+\d{{4}}|\d{{1,2}}/\d{{1,2}}/\d{{2,4}}|\d{{4}}-\d{{2}}-\d{{2}})\b"
)
H12B = re.compile(
    r"(?i)registered(?:\s+or\s+to\s+be\s+registered)?\s+pursuant\s+to\s+section\s+12\s*\(\s*b\s*\)"
)
END12B = re.compile(
    r"(?i)section 12\s*\(\s*g\s*\)|indicate by check mark|check the appropriate box|emerging growth"
)
EXCH = re.compile(
    r"(?:The\s+)?(?:New York Stock Exchange(?:\s+LLC)?|NYSE(?:\s+American|\s+Arca|\s+MKT)?(?:\s+LLC)?|Nasdaq[A-Za-z ,.]*?(?:Market|LLC)|NASDAQ[A-Za-z ,.]*?(?:Market|LLC)|Cboe[A-Za-z ]*?(?:Exchange|LLC)|BATS[A-Za-z ]*?(?:Exchange|LLC))",
    re.I,
)
NOT_EQUITY = re.compile(r"(?i)\bunits?\b|warrant|\brights?\b|preferred|\bnotes?\b|debenture")
FIT = {
    "common": r"(?i)common|ordinary shares|beneficial interest",
    "adr": r"(?i)depositary",
    "preferred": r"(?i)preferred",
}
TICK = re.compile(r"\b([A-Z]{1,5}(?:\.[A-Z])?)\s*$")


def raw(st, key):
    (r,) = st.execute(
        "select response from external_responses where source = 'sec' and request_key = ?", (key,)
    ).fetchone()
    b = r if isinstance(r, bytes) else str(r).encode()
    with contextlib.suppress(zlib.error):
        b = zlib.decompress(b)
    return b


def listed_rows(segment):
    """(title, ticker or None) for each row of a 12(b) list: title, optional ticker, exchange."""
    out, prev = [], 0
    for m in EXCH.finditer(segment):
        row = re.sub(
            r"(?i)^.*?title of (?:each )?class|trading symbol\(?s?\)?|name of each exchange on which registered",
            "",
            segment[prev : m.start()],
        ).strip(" ,;:")
        prev = m.end()
        if row:
            t = TICK.search(row)
            out.append((row, t.group(1) if t else None))
    return out


def class_list(docs, typ, year):
    """Latest stored 12(b) list (notice year or earlier) with a row of this type: (accession, rows of the type)."""
    for k, t in sorted(docs, key=lambda d: d[0].rsplit("/", 2)[1][10:12], reverse=True):
        if int(k.rsplit("/", 2)[1][10:12]) > year:
            continue
        for m in H12B.finditer(t):
            seg = t[m.end() : m.end() + 2000]
            e = END12B.search(seg)
            rows = listed_rows(seg[: e.start()] if e else seg)
            fit = [
                (r, tk)
                for r, tk in rows
                if re.search(FIT.get(typ, r"$^"), r)
                and (typ != "common" or not NOT_EQUITY.search(r))
            ]
            if fit:
                return k.rsplit("/", 2)[1], fit
    return None, []


def kind(before):
    b = before.lower()
    if "suspend" in b:
        return "suspension"
    if "became final" in b:
        return "determination final"
    if "delisting determination" in b[-80:]:
        return "letter date"
    if re.search(
        r"effective|opening of (?:the trading session|business)|from listing and registration on", b
    ):
        return "effective"
    return "other"


def main() -> int:
    db = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    st = sqlite3.connect(f"file:{ROOT / 'data/universe_stage.db'}?mode=ro", uri=True)
    cik = dict(db.execute("select security_id, cik from security_issuers"))
    ref_of = {
        r.rsplit("/", 1)[1].removesuffix("-index.htm"): r
        for (r,) in db.execute(
            "select reference from exit_evidence where source = 'sec' and detail like '25-NSE%'"
        )
    }
    with (R / "form25_review_v2.tsv").open() as f:
        notices = list(csv.DictReader(f, delimiter="\t"))
    with (R / "form25_securities_v2.tsv").open() as f:
        secs = list(csv.DictReader(f, delimiter="\t"))
    issuer_docs, out_n = {}, []
    for n in notices:
        acc, sym, typ = n["accession"], n["symbol"], n["our_type"]
        ref = ref_of[acc]
        folders = [
            f"https://www.sec.gov/Archives/edgar/data/{int(acc[:10])}/{acc.replace('-', '')}/",
            ref.rsplit("/", 1)[0] + "/",
        ]
        docs = sorted({k for fo in folders for k in keys_under(st, fo)} - {ref})
        narrative = [k for k in docs if not k.endswith((".xml", ".sgml"))]
        body = re.sub(r"\s+", " ", " ".join(text(st, k) for k in narrative))
        xml_dates = sorted(
            {
                d
                for k in docs
                if k.endswith(".xml")
                for d in re.findall(
                    r"<(\w+)>(\d{4}-\d{2}-\d{2})<", raw(st, k).decode("utf-8", "replace")
                )
            }
        )
        listed = bool(re.search(r"EX-99\.25", text(st, ref)))
        stored_body = re.sub(r"(?i)EX-99\.25|\S+-?form25\S*|\S+\.txt|form 25|\d+", "", body).strip(
            " \"'"
        )
        exhibit = (
            "body stored"
            if len(stored_body) > 40
            else (
                "stored, states nothing"
                if narrative
                else ("listed, NOT stored" if listed else "none listed")
            )
        )
        found = [
            (m.group(0), kind(body[max(0, m.start() - 120) : m.start()]))
            for m in ANY_DATE.finditer(body)
        ]
        eff_found = sorted({d for d, k in found if k == "effective"})
        missed = [d for d in eff_found if re.sub(r"\s+", " ", d) != n["stated_effective"]]
        strength, evidence = "-", "-"
        if n["class_evidence"] == "1 direct":
            strength, evidence = "confirmed", n["link"]
        elif n["class_evidence"] == "2 unique title":
            folder = f"https://www.sec.gov/Archives/edgar/data/{int(cik[int(n['security_id'])])}/"
            if folder not in issuer_docs:
                issuer_docs[folder] = [
                    (k, re.sub(r"\s+", " ", text(st, k)))
                    for k in keys_under(st, folder)
                    if not k.endswith("-index.htm")
                ]
            acc12, fit = class_list(issuer_docs[folder], typ, int(n["form25_filed"][2:4]))
            if len(fit) == 1:
                tk = fit[0][1]
                strength = "confirmed"
                evidence = f"issuer 12(b) list {acc12}: one {typ} class" + (
                    " under our ticker"
                    if tk == sym
                    else f" (listed as {tk}; our symbol {sym})"
                    if tk
                    else " (no ticker in list)"
                )
            elif fit:
                strength, evidence = (
                    "conditional",
                    f"issuer 12(b) list {acc12}: {len(fit)} {typ} classes",
                )
            else:
                strength, evidence = (
                    "conditional",
                    "no 12(b) class list in stored issuer filings: rests on our universe being complete",
                )
        out_n.append((n["security_id"], sym, typ, acc, n["form25_filed"], n["class_evidence"], strength, evidence, exhibit,
                      "; ".join(f"{d} ({k})" for d, k in found) or "-", ",".join(f"{k}={d}" for k, d in xml_dates) or "-",
                      n["stated_effective"], n["stated_suspension"], "; ".join(missed) or "-"))  # fmt: skip
    by_sec = {}
    for row in out_n:
        by_sec.setdefault(row[0], []).append(row)
    out_s = []
    for s in secs:
        rows = by_sec[s["security_id"]]
        matched = [r for r in rows if r[6] in ("confirmed", "conditional")]
        strength = (
            "confirmed"
            if any(r[6] == "confirmed" for r in matched)
            else ("conditional" if matched else "-")
        )
        best = next((r for r in matched if r[6] == strength), None)
        result = {
            "confirmed": "own class, confirmed",
            "conditional": "own class, CONDITIONAL (rests on our universe)",
        }.get(strength, s["form25_result"])
        eff, susp = s["stated_effective"], s["stated_suspension"]
        if eff != "-":
            status = (
                "stated in a confirmed own-class notice"
                if strength == "confirmed"
                else "stated, but the class match is conditional: not scored"
            )
        elif not matched:
            status = "not applicable"
        else:
            status = "calculated only: " + (
                "the exhibit is not stored (a stated date cannot be ruled out)"
                if any(r[8] == "listed, NOT stored" for r in matched)
                else "the stored notice states no date"
            )
        out_s.append(
            (
                s["security_id"],
                s["symbol"],
                s["our_type"],
                result,
                best[7] if best else "-",
                s["filing_date"],
                eff,
                susp,
                status,
            )
        )
    with open(sys.argv[1], "w") as f:
        f.write(
            "security_id\tsymbol\tour_type\taccession\tform25_filed\tclass_evidence\tmatch_strength\tstrength_evidence\texhibit\tdates_in_notice_text\txml_dates\tv2_stated_effective\tv2_stated_suspension\teffective_dates_missed_by_v2\n"
        )
        for r in out_n:
            f.write("\t".join(map(str, r)) + "\n")
    with open(sys.argv[2], "w") as f:
        f.write(
            "security_id\tsymbol\tour_type\tform25_result\tmatch_evidence\tfiling_date\tstated_effective\tstated_suspension\teffective_date_status\n"
        )
        for r in out_s:
            f.write("\t".join(map(str, r)) + "\n")
    assert len(out_n) == 103, len(out_n)
    assert len(out_s) == 97, len(out_s)
    assert not any(r[13] != "-" for r in out_n), [r[1] for r in out_n if r[13] != "-"]
    print("notices by exhibit:", dict(Counter(r[8] for r in out_n)))
    print(
        "notices with any date in narrative text:",
        sum(r[9] != "-" for r in out_n),
        "; XML dates:",
        dict(Counter(r[10].split("=")[0] for r in out_n)),
    )
    print("effective dates missed by v2:", sum(r[13] != "-" for r in out_n))
    print(
        "level-2 notices by strength:",
        dict(Counter(r[6] for r in out_n if r[5] == "2 unique title")),
    )
    print("securities:", dict(Counter(r[3] for r in out_s)))
    print("conditional:", [r[1] for r in out_s if "CONDITIONAL" in r[3]])
    print("effective-date status:", dict(Counter(r[8] for r in out_s)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
