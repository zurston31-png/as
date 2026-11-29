#!/usr/bin/env python3
# ruff: noqa: E501
"""Every ticker the candidate pool rejected for its format (read-only, stored sources only).

The pool admits only ^[A-Z]{1,5}$ (app/universe/batch.py PLAIN_TICKER). This lists every other
ticker that the pool's own stored sources name:
- Alpaca's market-wide corporate actions 2016-2024 (alpaca_pool; historical, but a ticker appears
  only if it had an action);
- the Wikidata US-listing query (wikidata_pool; listings that overlap 2016-2024);
- SEC's company_tickers_exchange.json (fetched 2026-11-24: today's listings only, survivors).
Tickers are normalised to Alpaca's format (BRK-B -> BRK.B). The form is read from the symbol and
is a convention, not evidence of the security type.

    python research/results/phase1l/scripts/excluded_tickers.py
"""

import contextlib
import json
import re
import sqlite3
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PLAIN = re.compile(r"^[A-Z]{1,5}$")
FIELDS = ("symbol", "old_symbol", "new_symbol", "acquiree_symbol", "acquirer_symbol")


def decode(resp):
    b = resp if isinstance(resp, bytes) else resp.encode()
    with contextlib.suppress(zlib.error):
        b = zlib.decompress(b)
    j = json.loads(b)
    return json.loads(j) if isinstance(j, str) else j


def norm(t: str) -> str:
    t = t.strip().upper()
    m = re.fullmatch(r"([A-Z]{1,5})-([A-Z]{1,2})", t)
    return f"{m.group(1)}.{m.group(2)}" if m else t


def form(t: str) -> str:
    if re.fullmatch(r"[0-9A-Z]{9}", t) and any(c.isdigit() for c in t):
        return "CUSIP-style identifier"
    if re.search(r"\.PR|\.P[A-Z]?$|-P[A-Z]?$", t):
        return "preferred"
    if re.search(r"\.WS[A-Z]?$|\.WT$", t):
        return "warrant"
    if re.search(r"\.U$|\.UN$", t):
        return "unit"
    if re.search(r"\.RT$|\.R$|\.RI$", t):
        return "right"
    if t.endswith((".WI", ".WD")):
        return "when-issued / when-distributed"
    if t.endswith(".CL") or re.search(r"PR[A-Z]?CL$", t):
        return "called"
    if re.fullmatch(r"[A-Z]{1,5}\.[A-Z]", t):
        return "share class (X.A / X.B ...)"
    if re.fullmatch(r"[A-Z]{6,}", t):
        return "6+ letters"
    return "other"


def main() -> int:
    hy = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    st = sqlite3.connect(f"file:{ROOT / 'data/universe_stage.db'}?mode=ro", uri=True)
    seen = defaultdict(lambda: defaultdict(set))  # ticker -> source -> dates/notes
    for (resp,) in hy.execute(
        "select response from external_responses where source = 'alpaca_pool'"
    ):
        for a in decode(resp):
            for f in FIELDS:
                v = a.get(f)
                if isinstance(v, str) and not PLAIN.match(v.strip().upper()):
                    seen[norm(v)]["alpaca actions"].add(
                        f"{a['action_type']} {(a.get('process_date') or a.get('ex_date') or a.get('effective_date') or '')[:10]}"
                    )
    for (resp,) in hy.execute(
        "select response from external_responses where source = 'wikidata_pool'"
    ):
        for r in decode(resp):
            v = r.get("ticker", {}).get("value", "")
            if v and not PLAIN.match(v.strip().upper()):
                seen[norm(v)]["wikidata listing"].add(
                    r.get("item", {}).get("value", "").rsplit("/", 1)[-1]
                )
    (resp,) = st.execute(
        "select response from external_responses where request_key = 'https://www.sec.gov/files/company_tickers_exchange.json'"
    ).fetchone()
    for cik, name, ticker, exch in decode(resp)["data"]:
        if exch in ("NYSE", "Nasdaq", "CBOE") and not PLAIN.match(ticker):
            seen[norm(ticker)]["SEC list (today)"].add(f"CIK {cik} {name}")
    rows = sorted(seen.items())
    print(f"tickers named by the pool's stored sources but rejected by ^[A-Z]{{1,5}}$: {len(rows)}")
    print("by form:", dict(Counter(form(t) for t, _ in rows)))
    print("by source:", dict(Counter(s for _, src in rows for s in src)))
    cls = [(t, src) for t, src in rows if form(t) == "share class (X.A / X.B ...)"]
    print(
        f"\nshare-class form (X.A / X.B ...): {len(cls)}; the form common share classes use, but not proof of common stock"
    )
    for t, src in cls:
        print(f"  {t:8} " + "; ".join(f"{s}: {', '.join(sorted(v))[:150]}" for s, v in src.items()))
    print(
        "\nother and 6+-letter forms:", [t for t, _ in rows if form(t) in ("other", "6+ letters")]
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
