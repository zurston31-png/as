#!/usr/bin/env python3
# ruff: noqa: E501
"""Dated stored evidence that each of the 37 share classes was listed, and the decisions it spans.

Dated evidence: the year of a stored EDGAR filing whose own text mentions the ticker (from the
accession number in its URL), Alpaca corporate-action dates, and SEC's current ticker list
(2026-11-24). EDGAR full-text search results are not used: they attach the company's current
tickers to old filings (UHAL.B appeared on a 2021 filing, a year before the class existed). A decision counts as potentially affected when it lies
between the earliest and latest dated evidence: this assumes continuous listing between those
dates, which stored data does not prove. Wikidata listings carry no dates and are not counted.

    python research/results/phase1l/scripts/listing_evidence_spans.py SYMBOL_SCAN.json
"""

import json
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from excluded_tickers import decode
from scan_sec_cache_for_symbols import CLASSES

ROOT = Path(__file__).resolve().parents[4]
SEC_LIST_DATE = "2026-11-24"


def main() -> int:
    hits = json.loads(Path(sys.argv[1]).read_text())["hits"]
    hy = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    st = sqlite3.connect(f"file:{ROOT / 'data/universe_stage.db'}?mode=ro", uri=True)
    decisions = [
        str(d)[:10]
        for (d,) in hy.execute("select distinct decision_session from membership order by 1")
    ]
    dates = {t: set() for t in CLASSES}
    years = {t: set() for t in CLASSES}  # filings known only by year
    for t, hs in hits.items():
        for h in hs:
            if h["source"] != "sec" or "company_tickers" in h["key"]:
                continue
            if "efts.sec.gov" in h["key"]:
                continue
            m = re.search(r"/data/\d+/\d{10}(\d{2})\d{6}/", h["key"])
            if m:
                years[t].add(f"20{m.group(1)}")
    for (resp,) in hy.execute(
        "select response from external_responses where source = 'alpaca_pool'"
    ):
        for a in decode(resp):
            for f in ("symbol", "old_symbol", "new_symbol", "acquiree_symbol", "acquirer_symbol"):
                if a.get(f) in CLASSES:
                    dates[a[f]].add(
                        (a.get("process_date") or a.get("ex_date") or a.get("effective_date"))[:10]
                    )
    (resp,) = st.execute(
        "select response from external_responses where request_key = 'https://www.sec.gov/files/company_tickers_exchange.json'"
    ).fetchone()
    for row in decode(resp)["data"]:
        t = row[2].replace("-", ".")
        if t in dates:
            dates[t].add(SEC_LIST_DATE)
    print(f"decisions: {len(decisions)} ({decisions[0]} .. {decisions[-1]})")
    print("ticker  earliest dated evidence  latest dated evidence  dated points  decisions spanned")
    any_span = set()
    for t in CLASSES:
        # a year counts as its last day when it is the earliest evidence, its first day when the latest
        early = sorted(dates[t] | {f"{y}-12-31" for y in years[t]})
        late = sorted(dates[t] | {f"{y}-01-01" for y in years[t]})
        ds = [early[0], late[-1]] if early else []
        if not ds:
            print(f"{t:7} none (undated sources only)")
            continue
        span = [d for d in decisions if ds[0] <= d <= ds[-1]]
        points = len(dates[t]) + len(years[t])
        any_span |= set(span)
        print(f"{t:7} {ds[0]}               {ds[-1]}             {points:12}  {len(span)}")
    print(
        f"\ndecisions spanned by at least one share class's dated evidence: {len(any_span)} of {len(decisions)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
