#!/usr/bin/env python3
# ruff: noqa: E501
"""The difficult-case test set for evaluating a listing / price data vendor (read-only, stored data).

Every row is a record the vendor's data must reproduce, with what our stored data says and what
counts as a pass. Categories:
  A share classes       two classes of one company: plain pairs in our data, and the 37 the pool rejected
  B renames             every ticker change in our daily data (security_bars)
  C ticker reuse        tickers used by two different securities in 2016-2024
  D ended securities    every security in our data that stopped trading (acquired, merged, bankrupt, unexplained)
  E long gap            a listed security with a long trading suspension
  F security types      every ETF, ADR, partnership, preferred and unknown-type security in our data
  G raw bars            defect-day bars and a fixed random sample of ordinary bars (raw close, volume, trades)
  H month-end universe  three decisions: the vendor's data must reproduce the 100 members under our rule
  I uncertain decisions the volumes that would settle the three uncertain decisions

    python research/results/phase1m/scripts/difficult_cases.py OUT.tsv
"""

import random
import sqlite3
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research" / "results" / "phase1l" / "scripts"))
from scan_sec_cache_for_symbols import CLASSES  # noqa: E402

SEED = 20261129
DEFECT_BARS = [("AFL", "2021-10-25"), ("SPGI", "2021-10-25"), ("AJG", "2022-03-08"), ("AME", "2022-03-08"),
               ("K", "2018-03-26"), ("A", "2021-04-19"), ("AA", "2021-04-19")]  # fmt: skip
UNCERTAIN = [
    ("DASH", "2021-10-25"),
    ("SPGI", "2021-10-25"),
    ("PANW", "2021-10-25"),
    ("AMC", "2022-03-08"),
]
MONTH_ENDS = ["2020-01-31", "2022-06-30", "2024-11-29"]


def main() -> int:
    db = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    rows = []

    def add(cat, symbols, sid, dates, verify, ours, passes):
        rows.append(
            (
                f"{cat}{sum(r[0].startswith(cat) for r in rows) + 1:03d}",
                symbols,
                sid,
                dates,
                verify,
                ours,
                passes,
            )
        )

    # A. share classes
    seq = {}
    for sid, s, sym in db.execute(
        "select security_id, session, symbol from security_bars order by security_id, session"
    ):
        seq.setdefault(sid, []).append((s, sym))
    last = {sid: v[-1][1] for sid, v in seq.items()}
    sym_sid = {v: k for k, v in last.items()}
    for a, b in (
        ("GOOG", "GOOGL"),
        ("FOX", "FOXA"),
        ("NWS", "NWSA"),
        ("LEN", "LEN.B"),
        ("UHAL", "UHAL.B"),
        ("BRK.A", "BRK.B"),
        ("BF.A", "BF.B"),
    ):
        add("A", f"{a} / {b}", f"{sym_sid.get(a, '-')} / {sym_sid.get(b, '-')}", "2019-10..2024-11",
            "two separate permanent ids, each typed common, with listing dates", "ours: daily data only where an id is shown; dotted classes never in our pool",
            "both classes present as separate securities of one issuer, typed, with dated listings")  # fmt: skip
    for t in CLASSES:
        add("A", t, "-", "2016..2024", "present? type? listing and delisting dates?", "rejected by the pool's format rule; no stored bars",
            "present with type and dates, or a documented reason it is absent")  # fmt: skip
    # B. renames
    for sid, v in seq.items():
        changes = [(x, y) for x, y in pairwise(v) if x[1] != y[1]]
        for (d0, a), (d1, b) in changes:
            add("B", f"{a} -> {b}", sid, f"last {d0}, first {d1}", "same permanent id across the change, with the change date",
                f"one security in our data; change between {d0} and {d1}", "same id, change dated within the sessions shown")  # fmt: skip
    # C. ticker reuse (a ticker carried by two securities' daily bars, or a known reuse)
    tick_sessions = {}
    for sym, s in db.execute("select symbol, session from ticker_bars where is_filler = 0"):
        tick_sessions.setdefault(sym, set()).add(s)
    for sid, v in seq.items():
        syms = [y for _, y in v]
        for a, b in pairwise(dict.fromkeys(syms)):
            common = tick_sessions.get(a, set()) & tick_sessions.get(b, set())
            if common:
                add("C", f"{a} / {b}", sid, f"{min(common)}..{max(common)}",
                    "the other ticker's bars on these dates belong to a different security", "our security used one of them; the other belonged to someone else then",
                    "the vendor attributes each ticker-date to the right security")  # fmt: skip
    for t, story in (("CTRA", "Contura (renamed AMR 2021), then Coterra"), ("FI", "Frank's International (renamed XPRO 2021), then Fiserv (2023)"),
                     ("META", "a fund until 2022, then Facebook"), ("DOC", "Physicians Realty, then Healthpeak (2024)"), ("COHR", "Coherent, then II-VI renamed Coherent (2022)")):  # fmt: skip
        add(
            "C",
            t,
            "-",
            "2016..2024",
            "two different securities under one ticker, at different dates",
            story,
            "two ids, each with its own dated ticker period",
        )
    # D. ended securities
    for sid, sym, ex, lt, outcome in db.execute(
        "select security_id, last_symbol, exit_type, last_trade_session, outcome from securities where status = 'ended' order by security_id"
    ):
        add("D", sym, sid, f"last trade {lt}", "present after its delisting, with delisting date and reason", f"ours: {ex}, {outcome}",
            "present, delisting date within 3 sessions of ours, reason consistent")  # fmt: skip
    # E. long gap
    add("E", "YNDX -> NBIS", 616, "2022-02-25 .. 2024-10-21", "one security across the 665-session suspension", "documented merge exception",
        "same id; the gap shown as no trading, not as two securities")  # fmt: skip
    # F. types
    for sid, sym, typ in db.execute(
        "select security_id, last_symbol, security_type from securities where security_type in ('etf', 'adr', 'partnership', 'preferred', 'unknown') order by security_type, security_id"
    ):
        add(
            "F",
            sym,
            sid,
            "-",
            "security type",
            f"ours: {typ}",
            "same type; for 'unknown', any type the vendor gives is recorded as new evidence",
        )
    # G. raw bars
    for sym, day in DEFECT_BARS:
        r = db.execute(
            "select close, volume, trade_count from ticker_bars where symbol = ? and session = ?",
            (sym, day),
        ).fetchone()
        add("G", sym, sym_sid.get(sym, "-"), day, "raw close, volume and trades (an independent record of a known Alpaca defect day)",
            f"ours (hybrid): close {r[0]}, volume {r[1]:,}, trades {r[2]}" if r else "not in our bars", "volume and trades from a source independent of Alpaca's defect, or recorded as the same defect")  # fmt: skip
    rng = random.Random(SEED)
    sample = db.execute(
        "select symbol, session, close, volume from ticker_bars where is_filler = 0 and session between '2019-10-01' and '2024-11-29'"
    ).fetchall()
    # the sampled bars' values are raw market data: kept out of git, beside the other local data
    values = ROOT / "data" / "phase1m" / "sample_bar_values.tsv"
    values.parent.mkdir(parents=True, exist_ok=True)
    with values.open("w") as vf:
        vf.write("symbol\tsession\tclose\tvolume\n")
        for sym, day, c, v in sorted(rng.sample(sample, 100)):
            vf.write(f"{sym}\t{day}\t{c}\t{v}\n")
            add(
                "G",
                sym,
                sym_sid.get(sym, "-"),
                day,
                "raw (unadjusted) close and volume",
                "ours: Alpaca SIP raw bar (values in data/phase1m/sample_bar_values.tsv, not in git)",
                "close within 0.5%, volume within 2%, or explained",
            )
    # H. month-end universe
    for d in MONTH_ENDS:
        n = db.execute(
            "select count(*) from membership where member = 1 and decision_session like ?",
            (d + "%",),
        ).fetchone()[0]
        add("H", "100 members", "-", d, "rebuild the decision from the vendor's listings and raw bars with our rule", f"ours: {n} members (stored)",
            "same members, or every difference explained by data the vendor has and we lack (e.g. a dotted share class)")  # fmt: skip
    # I. uncertain decisions
    for sym, day in UNCERTAIN:
        r = db.execute(
            "select close, volume, trade_count from ticker_bars where symbol = ? and session = ?",
            (sym, day),
        ).fetchone()
        add("I", sym, sym_sid.get(sym, "-"), day, "the day's true volume (settles an uncertain decision if independent of Alpaca's defect)",
            f"ours: volume {r[1]:,}, trades {r[2]}" if r else "not in our bars", "a volume consistent with a full trading day, from an independent record")  # fmt: skip
    with open(sys.argv[1], "w") as f:
        f.write("case\tsymbols\tour_security_id\tdates\tverify\tour_record\tpass_if\n")
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")
    print(f"difficult cases: {len(rows)}; by category: {dict(Counter(r[0][0] for r in rows))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
