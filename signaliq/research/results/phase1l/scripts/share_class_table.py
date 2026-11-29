#!/usr/bin/env python3
# ruff: noqa: E501
"""The 37 suspected share classes the pool rejected: sources, ticker changes, type evidence, and the
plain sibling's status in our data (read-only).

Type evidence classes:
- "stored SEC document names it as common stock": a stored SEC answer mentions the ticker within
  the same passage as "common" (e.g. a 10-K cover page listing each class with its ticker);
- "stored SEC document mentions it, type not stated": mentioned, no type wording near it;
- "symbol form only": nothing stored beyond the ticker.
These are classes of stored evidence, not a type resolution by the project's rules
(app/universe/sectypes), which never ran on any of these tickers.

    python research/results/phase1l/scripts/share_class_table.py SYMBOL_SCAN.json
"""

import contextlib
import json
import re
import sqlite3
import sys
import zlib
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scan_sec_cache_for_symbols import CLASSES

ROOT = Path(__file__).resolve().parents[4]
COMMON = re.compile(r"common\s+(stock|shares)", re.I)
NONCOMMON = re.compile(r"preferred|depositary|american depositary|ADR|ADS", re.I)


def decode(resp):
    b = resp if isinstance(resp, bytes) else resp.encode()
    with contextlib.suppress(zlib.error):
        b = zlib.decompress(b)
    j = json.loads(b)
    return json.loads(j) if isinstance(j, str) else j


def main() -> int:
    hits = json.loads(Path(sys.argv[1]).read_text())
    summary, hits = hits["summary"], hits["hits"]
    hy = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    st = sqlite3.connect(f"file:{ROOT / 'data/universe_stage.db'}?mode=ro", uri=True)
    actions = defaultdict(list)
    for (resp,) in hy.execute(
        "select response from external_responses where source = 'alpaca_pool'"
    ):
        for a in decode(resp):
            for f in ("symbol", "old_symbol", "new_symbol", "acquiree_symbol", "acquirer_symbol"):
                if a.get(f) in CLASSES:
                    when = (
                        a.get("process_date") or a.get("ex_date") or a.get("effective_date") or ""
                    )[:10]
                    detail = {"name_change": f"{a.get('old_symbol')} -> {a.get('new_symbol')}",
                              "cash_merger": f"{a.get('acquiree_symbol')} acquired for cash by {a.get('acquirer_symbol')}",
                              "stock_merger": f"{a.get('acquiree_symbol')} -> {a.get('acquirer_symbol')}"}.get(a["action_type"], a.get("symbol") or "")  # fmt: skip
                    actions[a[f]].append(f"{when} {a['action_type']} {detail}")
    wiki = defaultdict(set)
    for (resp,) in hy.execute(
        "select response from external_responses where source = 'wikidata_pool'"
    ):
        for r in decode(resp):
            t = r.get("ticker", {}).get("value", "").replace("-", ".")
            if t in CLASSES:
                wiki[t].add(r.get("item", {}).get("value", "").rsplit("/", 1)[-1])
    (resp,) = st.execute(
        "select response from external_responses where request_key = 'https://www.sec.gov/files/company_tickers_exchange.json'"
    ).fetchone()
    sec = {
        row[2].replace("-", "."): f"CIK {row[0]} {row[1]} ({row[3]})"
        for row in decode(resp)["data"]
    }
    cand = dict(hy.execute("select symbol, selection from candidates"))
    daily = {}
    for sym, sid in hy.execute("select distinct symbol, security_id from security_bars"):
        daily[sym] = sid
    members = defaultdict(int)
    for (sid,) in hy.execute("select security_id from membership where member = 1"):
        members[sid] += 1
    types = defaultdict(set)
    for sid, src, typ in hy.execute("select security_id, source, security_type from type_evidence"):
        types[sid].add(f"{src}: {typ}")
    print(f"SEC-cache symbol scan: {summary}")
    print(
        "\nticker | sources | Alpaca actions (ticker changes etc.) | SEC list today | stored SEC documents | type evidence class | plain sibling in our data"
    )
    counts = defaultdict(int)
    for t in CLASSES:
        base = t.split(".")[0]
        srcs = [
            s
            for s, ok in (
                ("Alpaca actions", t in actions),
                ("Wikidata", t in wiki),
                ("SEC list (today)", t in sec),
            )
            if ok
        ]
        docs = hits.get(t, [])
        named_common = [
            d for d in docs if COMMON.search(d["context"]) and not NONCOMMON.search(d["context"])
        ]
        named_other = [d for d in docs if NONCOMMON.search(d["context"])]
        if named_common:
            cls = "stored SEC document names it as common stock"
        elif named_other:
            cls = "stored SEC document places it near preferred/depositary wording"
        elif docs:
            cls = "stored SEC document mentions it, type not stated"
        else:
            cls = "symbol form only"
        counts[cls] += 1
        if base in daily:
            sid = daily[base]
            sib = f"{base}: daily data (security {sid}, member at {members[sid]} decisions; types {sorted(types[sid])})"
        elif base in cand:
            sib = f"{base}: candidate ({cand[base]}), no daily data"
        else:
            sib = f"{base}: not in our data"
        ex = (named_common or named_other or docs or [None])[0]
        doc = (
            f"{len(docs)} answers; e.g. {ex['key'][:90]} :: ...{ex['context'][-260:].strip()[:260]}..."
            if ex
            else "none"
        )
        print(
            f"{t} | {', '.join(srcs)} | {'; '.join(actions.get(t, [])) or '-'} | {sec.get(t, '-')} | {doc} | {cls} | {sib}"
        )
    print(f"\nby type evidence class: {dict(counts)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
