#!/usr/bin/env python3
# ruff: noqa: E501
"""Form 25 review, version 2 (read-only): every stored notice document, and class-specific matching.

Fixes two defects of version 1 (form25_review.py, kept unchanged):
- D7: version 1 looked for notice documents only under the issuer's EDGAR folder. EDGAR stores a
  Form 25 under the filer agent's folder (the exchange; the accession prefix), so most notices were
  wrongly classed "index only". Version 2 reads both folders.
- D5: stored Form 25 rows are attached to securities by issuer (CIK), not by class.

Class evidence per notice, strongest first (only the first two match a notice to the security):
  1 direct        the notice text names the security's ticker, or a stored filing of the issuer,
                  from the notice's year or earlier,
                  links the notice's class title to the ticker in cover-page form: the title, then
                  only spacing, then the ticker (e.g. "Series A Common Stock  DISCA")
  2 unique title  the class title fits the security's stored type, is the only fitting title among
                  the issuer's notices, and no other security of that issuer and type in our data was
                  listed at the filing date
  3 unresolved    the title fits, but several titles, or several securities of the issuer listed at
                  the filing date, could be meant; or our type is unknown: UNRESOLVED
  4 other class   the title does not fit the security's type (preferred, units, ...): not a match
A ticker in the exhibit file name is recorded as a clue only and never decides a match.
Effective and suspension dates count only from a matched notice. Calculated effective dates
(filing + 10 days) are recorded for reference and are never evidence.

    python research/results/phase1m/scripts/form25_review_v2.py NOTICES.tsv SECURITIES.tsv
"""

import contextlib
import re
import sqlite3
import sys
import zlib
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from form25_review import DATE, EFFECTIVE, SUSPEND

ROOT = Path(__file__).resolve().parents[4]
FITS = {
    "common": r"(?i)common|ordinary|beneficial interest",
    "adr": r"(?i)depositary",
    "etf": r"ETF",
    "preferred": r"(?i)preferred",
}
MATCHED = ("1 direct", "2 unique title")


def text(st, key):
    # by primary key (source, request_key): form25_review.text omits source and scans the table
    (r,) = st.execute(
        "select response from external_responses where source = 'sec' and request_key = ?", (key,)
    ).fetchone()
    b = r if isinstance(r, bytes) else str(r).encode()
    with contextlib.suppress(zlib.error):
        b = zlib.decompress(b)
    t = (
        b.decode("utf-8", "replace")
        .replace("\\n", " ")
        .replace("&nbsp;", " ")
        .replace("&#160;", " ")
    )
    return re.sub(r"<[^>]+>", " ", t)


def keys_under(st, prefix):
    return [
        k
        for (k,) in st.execute(
            "select request_key from external_responses where source = 'sec' and request_key >= ? and request_key < ?",
            (prefix, prefix + "￿"),
        )
    ]


def main() -> int:
    db = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    st = sqlite3.connect(f"file:{ROOT / 'data/universe_stage.db'}?mode=ro", uri=True)
    cik = dict(db.execute("select security_id, cik from security_issuers"))
    span = {
        sid: (typ, first, last)
        for sid, typ, first, last in db.execute(
            "select security_id, security_type, first_session, last_trade_session from securities"
        )
    }

    def rivals(sid, typ, filed):
        # other securities of the issuer with this type that were listed when the notice was filed
        lo = (date.fromisoformat(filed[:10]) - timedelta(days=120)).isoformat()
        return [
            o
            for o, c in cik.items()
            if c == cik.get(sid)
            and o != sid
            and span[o][0] == typ
            and str(span[o][1])[:10] <= filed[:10]
            and str(span[o][2])[:10] >= lo
        ]

    rows = db.execute(
        "select e.security_id, s.last_symbol, s.security_type, e.event_date, e.detail, e.reference from exit_evidence e join securities s using (security_id) where e.source = 'sec' and e.detail like '25-NSE%' order by e.security_id, e.event_date, e.reference"
    ).fetchall()
    by_sec = defaultdict(list)
    for r in rows:
        by_sec[r[0]].append(r)
    issuer_text = {}

    def issuer_links(folder, title, sym, filed):
        if folder not in issuer_text:
            issuer_text[folder] = [
                (k, text(st, k)) for k in keys_under(st, folder) if not k.endswith("-index.htm")
            ]
        tick = re.compile(rf"\b{re.escape(sym)}\b")
        parts = [p.strip().lower() for p in title.split(";") if p.strip()]
        for k, t in issuer_text[folder]:
            # a later filing can describe a re-listed security under the same ticker (OAS 2022);
            # shortcut: year from the accession number, so a same-year filing after the notice still counts
            if int(k.rsplit("/", 2)[1][10:12]) > int(filed[2:4]):
                continue
            for m in tick.finditer(t):
                before = t[max(0, m.start() - 120) : m.start()].lower()
                for part in parts:
                    j = before.rfind(part)
                    gap = before[j + len(part) :] if j >= 0 else "x"
                    # cover-page shape only: the title, then nothing but spacing, then the ticker
                    if len(gap) <= 40 and not re.search(r"[a-z0-9]", gap):
                        return k.rsplit("/", 2)[1]
        return None

    notices, securities = [], []
    for sid, recs in by_sec.items():
        sym, typ = recs[0][1], recs[0][2]
        fit = re.compile(FITS.get(typ, r"$^"))
        titles = [re.search(r"class '([^']*)'", d).group(1) for *_, d, _ in recs]
        fitting = {t for t in titles if fit.search(t)}
        out = []
        for (_, _, _, filed, detail, ref), title in zip(recs, titles, strict=True):
            acc = ref.rsplit("/", 1)[1].removesuffix("-index.htm")
            agent = (
                f"https://www.sec.gov/Archives/edgar/data/{int(acc[:10])}/{acc.replace('-', '')}/"
            )
            issuer = ref.rsplit("/", 1)[0] + "/"
            docs = sorted({k for f in (agent, issuer) for k in keys_under(st, f)} - {ref})
            body = " ".join(text(st, k) for k in docs)
            clue = "yes" if f"{sym.lower()}-form25" in detail.lower() else "no"
            rival = rivals(sid, typ, filed)
            if typ == "unknown":
                why = "our type unknown: only direct evidence can match"
            elif len(fitting) > 1:
                why = f"{len(fitting)} fitting class titles"
            elif rival:
                why = f"issuer had {len(rival)} other listed {typ} security(ies) at filing"
            else:
                why = ""
            if typ != "unknown" and not fit.search(title):
                level, link = "4 other class", "-"
            elif re.search(rf"\b{re.escape(sym)}\b", body):
                level, link = "1 direct", "ticker in notice text"
            elif link := issuer_links(
                f"https://www.sec.gov/Archives/edgar/data/{int(cik.get(sid) or 0)}/",
                title,
                sym,
                filed,
            ):
                level, link = "1 direct", f"issuer filing {link} links title to ticker"
            elif why:
                level, link = "3 unresolved", why
            else:
                level, link = "2 unique title", "-"
            e, s = EFFECTIVE.search(body), SUSPEND.search(body)
            eff = next((g for g in (e.groups() if e else ()) if g and re.match(DATE, g)), "-")
            susp = s.group(1) if s else "-"
            calc = (date.fromisoformat(filed[:10]) + timedelta(days=10)).isoformat()
            out.append((sid, sym, typ, acc, filed[:10], "amended" if "25-NSE/A" in detail else "original",
                        title, len(docs), level, link, clue, eff, susp, calc))  # fmt: skip
        notices += out
        matched = [n for n in out if n[8] in MATCHED]
        if matched:
            result = "own class"
        elif any(n[8] == "3 unresolved" for n in out):
            result = "UNRESOLVED (class match not established)"
        else:
            result = "another class only"
        effs = sorted({n[11] for n in matched if n[11] != "-"})
        susps = sorted({n[12] for n in matched if n[12] != "-"})
        assert len(effs) <= 1, (sym, effs)
        assert len({n[4] for n in matched}) <= 1, sym
        securities.append((sid, sym, typ, len(out), result,
                           matched[0][8] if matched else "-", matched[0][4] if matched else "-",
                           effs[0] if effs else "-", susps[0] if susps else "-",
                           "confirmed by own-class notice" if effs else ("calculated only" if matched else "not applicable")))  # fmt: skip
    with open(sys.argv[1], "w") as f:
        f.write(
            "security_id\tsymbol\tour_type\taccession\tform25_filed\tkind\tclass_title\tdocs_read\tclass_evidence\tlink\tfilename_clue\tstated_effective\tstated_suspension\tcalculated_effective_never_evidence\n"
        )
        for n in notices:
            f.write("\t".join(map(str, n)) + "\n")
    with open(sys.argv[2], "w") as f:
        f.write(
            "security_id\tsymbol\tour_type\tnotices\tform25_result\tbest_evidence\tfiling_date\tstated_effective\tstated_suspension\teffective_date_status\n"
        )
        for s in securities:
            f.write("\t".join(map(str, s)) + "\n")
    assert len(notices) == 103, len(notices)
    assert len(securities) == 97, len(securities)
    count = defaultdict(int)
    for n in notices:
        count[n[8]] += 1
    print(f"notices {len(notices)}; with documents read {sum(n[7] > 0 for n in notices)}")
    print("class evidence by notice:", dict(sorted(count.items())))
    res = defaultdict(list)
    for s in securities:
        res[s[4]].append(s[1])
    for k, v in sorted(res.items()):
        print(f"  {k}: {len(v)}" + (f" {v}" if len(v) < 10 else ""))
    print(
        "effective date confirmed by own-class notice:",
        [(s[1], s[7]) for s in securities if s[7] != "-"],
    )
    print(
        "suspension stated in own-class notice:", [(s[1], s[8]) for s in securities if s[8] != "-"]
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
