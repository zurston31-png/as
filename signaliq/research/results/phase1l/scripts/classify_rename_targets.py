#!/usr/bin/env python3
# ruff: noqa: E501
"""Stored evidence for every renamed ticker outside the candidate pool (read-only).

For each rename old -> new whose new ticker is not a candidate (and so was never fetched):
- form: the class Alpaca's symbol format implies (preferred .PR, warrant .WS, right .RT, unit .U,
  called .CL / PRxCL, CUSIP-style identifier, or plain). A convention, not evidence;
- Alpaca actions on the same CUSIP (worthless_removal is used for expired warrants and rights);
- SEC: whether the old or new ticker is in SEC's ticker lists (company_tickers_exchange.json,
  fetched 2026-11-24: today's listings, not point in time), with the company name;
- scale: the old ticker's stored monthly bars (same CUSIP, so the same instrument before the
  rename): its largest month of high x volume;
- CUSIP mentions in stored SEC documents (scan_sec_cache_for_cusips.py output, if given).
Evidence class per target:
- "verified non-common": a stored document names the instrument as preferred / warrant / right /
  unit / note, by its CUSIP;
- "same instrument as a pool ticker": the old ticker (same CUSIP) is a candidate with stored bars;
- "symbol form only": nothing stored beyond the symbol;
- "plain-form, unresolved": a plain symbol (could be common stock) with no type evidence.

    python research/results/phase1l/scripts/classify_rename_targets.py [CUSIP_HITS.json]
"""

import contextlib
import json
import re
import sqlite3
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rename_targets import targets

ROOT = Path(__file__).resolve().parents[4]
NONCOMMON = re.compile(
    r"(?i:\bpreferred\b|\bdepositary\b|\bwarrants?\b|\brights?\b|\bunits?\b|\bnotes? due\b|\bdebentures?\b)|\bADRs?\b|\bADS\b"
)


def form(sym: str) -> str:
    if ".PR" in sym or re.search(r"\.P[A-Z]?$", sym):
        return "preferred (.PR)"
    if sym.endswith(".CL") or re.search(r"PR[A-Z]?CL$", sym):
        return "called (.CL)"
    if re.search(r"\.WS[A-Z]?$", sym) or sym.endswith(".W"):
        return "warrant (.WS)"
    if sym.endswith(".RT"):
        return "right (.RT)"
    if sym.endswith(".U"):
        return "unit (.U)"
    if re.fullmatch(r"[0-9A-Z]{9}", sym) and any(c.isdigit() for c in sym):
        return "CUSIP-style identifier"
    return "plain"


def sec_lists():
    p = sqlite3.connect(f"file:{ROOT / 'data/universe_stage.db'}?mode=ro", uri=True)
    (r,) = p.execute(
        "select response from external_responses where request_key = 'https://www.sec.gov/files/company_tickers_exchange.json'"
    ).fetchone()
    b = r if isinstance(r, bytes) else r.encode()
    with contextlib.suppress(zlib.error):
        b = zlib.decompress(b)
    j = json.loads(b)
    j = json.loads(j) if isinstance(j, str) else j
    return {row[2]: (row[0], row[1], row[3]) for row in j["data"]}


def sec_forms(sym: str) -> list[str]:
    base = sym.replace(".PR", "-P").replace(".WS", "-WT").replace(".", "-")
    return [sym, base, sym.replace(".", "")]


def main() -> int:
    hy = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    ts = targets(hy)
    sec = sec_lists()
    hits = json.loads(Path(sys.argv[1]).read_text())["hits"] if len(sys.argv) > 1 else {}
    best = defaultdict(lambda: (0.0, None))
    for sym, m, h, v in hy.execute("select symbol, month, high, volume from monthly_bars"):
        if h * v > best[sym][0]:
            best[sym] = (h * v, str(m)[:7])
    rows = []
    for t in ts:
        f = form(t["new"])
        acts = Counter(a["action_type"] for a in t["other_actions"])
        listed = next(
            ((s, sec[s]) for x in (t["new"], t["old"]) for s in sec_forms(x) if s in sec), None
        )
        # the pool's own Alpaca records hold every CUSIP; only other stored answers count as evidence
        docs = [h for c in t["cusips"] for h in hits.get(c, []) if h["source"] != "alpaca_pool"]
        named = [h for h in docs if NONCOMMON.search(h["context"])]
        scale = best.get(t["old"], (0.0, None))
        if named:
            cls = "verified non-common (stored SEC document)"
        elif f == "plain" and not t["old_in_pool"]:
            cls = "plain-form, unresolved"
        elif f == "plain":
            cls = "plain-form, same instrument as a pool ticker"
        else:
            cls = "symbol form only"
        rows.append((cls, f, t, acts, listed, len(docs), len(named), scale))
    print(f"renames whose new ticker is outside the pool: {len(rows)} distinct (old, new) pairs")
    print("by evidence class:", dict(Counter(r[0] for r in rows)))
    print("by symbol form:", dict(Counter(r[1] for r in rows)))
    print(
        "with other Alpaca actions on the same CUSIP:",
        sum(bool(r[3]) for r in rows),
        dict(sum((r[3] for r in rows), Counter())),
    )
    print("old or new ticker in SEC's current ticker list:", sum(r[4] is not None for r in rows))
    print(
        "CUSIP found in stored SEC documents:",
        sum(r[5] > 0 for r in rows),
        "; naming it non-common:",
        sum(r[6] > 0 for r in rows),
    )
    print(
        "\nclass | form | date | old -> new | CUSIP | old ticker in pool | other Alpaca actions | SEC list | SEC docs (naming non-common) | old ticker's largest month high x volume"
    )
    for cls, f, t, acts, listed, nd, nn, scale in sorted(
        rows, key=lambda r: (r[0], r[1], r[2]["date"])
    ):
        sec_txt = (
            f"{listed[0]} (CIK {listed[1][0]}, {listed[1][1]}, {listed[1][2]})" if listed else "-"
        )
        print(
            f"{cls} | {f} | {t['date']} | {t['old']} -> {t['new']} | {','.join(t['cusips'])} | {t['old_in_pool']} | {dict(acts) or '-'} | {sec_txt} | {nd} ({nn}) | {f'{scale[0]:,.0f} ({scale[1]})' if scale[1] else 'none stored'}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
