#!/usr/bin/env python3
# ruff: noqa: E501
"""Review of the stored Form 25 records: is each effective date confirmed by the notice itself?

For every 25-NSE row in exit_evidence (read-only): locate the notice's documents in Stage 1.1's SEC
cache (the filing folder), read every stored document except the index, and look for a stated date
next to effective / removal / opening of business (an effective date), or next to suspend (a
suspension date: a different event). Results per notice:
- effective date confirmed by the notice text;
- suspension date stated (recorded as its own event, not as the effective date);
- notice located but no date stated: the effective date is CALCULATED only (filing + 10 calendar
  days, Rule 12d2-2(d)(1)), never treated as verified;
- notice not located in the cache: UNRESOLVED.

    python research/results/phase1m/scripts/form25_review.py OUT.tsv
"""

import contextlib
import re
import sqlite3
import sys
import zlib
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
DATE = rf"((?:{MONTHS})\s+\d{{1,2}},\s+\d{{4}}|\d{{1,2}}/\d{{1,2}}/\d{{4}}|\d{{4}}-\d{{2}}-\d{{2}})"
EFFECTIVE = re.compile(
    rf"(?is)(effective|removal|opening of business|delisted)[^.]{{0,120}}?{DATE}|{DATE}[^.]{{0,80}}?(effective|opening of business)"
)
SUSPEND = re.compile(rf"(?is)suspend\w*[^.]{{0,120}}?{DATE}")


def text(st, key):
    r = st.execute(
        "select response from external_responses where request_key = ?", (key,)
    ).fetchone()
    b = r[0] if isinstance(r[0], bytes) else str(r[0]).encode()
    with contextlib.suppress(zlib.error):
        b = zlib.decompress(b)
    return re.sub(r"<[^>]+>", " ", b.decode("utf-8", "replace").replace("\\n", " "))


def main() -> int:
    db = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    st = sqlite3.connect(f"file:{ROOT / 'data/universe_stage.db'}?mode=ro", uri=True)
    rows = db.execute(
        "select e.security_id, s.last_symbol, s.last_trade_session, e.event_date, e.detail, e.reference from exit_evidence e join securities s using (security_id) where e.source = 'sec' and e.detail like '25-NSE%' order by e.security_id, e.event_date"
    ).fetchall()
    out = []
    for sid, sym, last, filed, detail, ref in rows:
        folder = ref.rsplit("/", 1)[0] + "/"
        keys = [
            k
            for (k,) in st.execute(
                "select request_key from external_responses where request_key like ?",
                (folder + "%",),
            )
        ]
        docs = [k for k in keys if not k.endswith("-index.htm")]
        calc = (date.fromisoformat(filed[:10]) + timedelta(days=10)).isoformat()
        if not keys:
            status, eff, susp = "UNRESOLVED: notice not in the cache", "-", "-"
        else:
            body = " ".join(text(st, k) for k in docs)
            e = EFFECTIVE.search(body)
            s = SUSPEND.search(body)
            eff = next((g for g in (e.groups() if e else ()) if g and re.match(DATE, g)), "-")
            susp = s.group(1) if s else "-"
            if eff != "-":
                status = "effective date confirmed by the notice"
            elif not docs:
                status = "notice index only: effective date CALCULATED"
            else:
                status = "notice read, no effective date stated: CALCULATED"
        out.append(
            (
                sid,
                sym,
                last,
                filed[:10],
                "amended" if "25-NSE/A" in detail else "original",
                status,
                eff,
                susp,
                calc,
                len(docs),
            )
        )
    with open(sys.argv[1], "w") as f:
        f.write(
            "security_id\tsymbol\tlast_trade\tform25_filed\tkind\tstatus\tstated_effective\tstated_suspension\tcalculated_effective\tdocs_read\n"
        )
        for r in out:
            f.write("\t".join(str(x) for x in r) + "\n")
    print(
        f"Form 25 records: {len(out)} ({len({r[0] for r in out})} securities); amended: {sum(r[4] == 'amended' for r in out)}"
    )
    print("by status:", dict(Counter(r[5] for r in out)))
    print("suspension date stated (a different event):", sum(r[7] != "-" for r in out))
    multi = Counter(r[0] for r in out)
    print(
        "securities with more than one Form 25 record:",
        {r[1]: multi[r[0]] for r in out if multi[r[0]] > 1},
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
