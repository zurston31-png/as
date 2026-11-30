#!/usr/bin/env python3
# ruff: noqa: E501
"""The difficult-case test set for evaluating a listing / price data vendor (read-only, stored data).

Every row is a record the vendor's data must reproduce: what to verify, what our stored data says,
what counts as a PASS, and what a mismatch is classed as, fixed in advance:
  if_failed = FAIL         a hard failure: never waived because the limitation is documented
  if_failed = CONDITIONAL  a defensible treatment may be accepted (it must be written down)
Identifiers: our permanent security id, the issuer CIK on file, CUSIPs from stored corporate
actions, and FIGIs from stored OpenFIGI lookups. The FIGIs were looked up by ticker in 2026, so for
a renamed or reused ticker they can belong to the ticker's current holder: they must be verified.

Categories:
  A share classes       two classes of one company: plain pairs in our data, and the 37 the pool rejected
  B renames             every ticker change in our daily data
  C ticker reuse        tickers used by two different securities in 2016-2024
  D ended securities    the 153 securities that stopped trading, by audited event class (ended_securities_audit.tsv)
  E long gap            a listed security with a long trading suspension
  F security types      every ETF, ADR, partnership, preferred and unknown-type security in our data
  G raw bars            defect-day bars, and 100 bars drawn with a fixed seed (values kept out of git)
  H month-end universe  all 59 decisions rebuilt from the vendor's listings and raw bars with our rule
  I uncertain decisions focused analysis of the three uncertain decisions

    python research/results/phase1m/scripts/difficult_cases.py OUT.tsv
"""

import contextlib
import csv
import json
import random
import sqlite3
import sys
import zlib
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research" / "results" / "phase1l" / "scripts"))
from scan_sec_cache_for_symbols import CLASSES  # noqa: E402

SEED = 20261129
SAMPLE_SIZE = 100
SEC_CONFIRMED_COMMON = {
    "AGM.A",
    "GTN.A",
    "JW.A",
    "JW.B",
    "LEN.B",
    "TAP.A",
}  # Phase 1l: named Class X common stock in stored filings
DEFECT_BARS = [("AFL", "2021-10-25"), ("SPGI", "2021-10-25"), ("AJG", "2022-03-08"), ("AME", "2022-03-08"),
               ("K", "2018-03-26"), ("A", "2021-04-19"), ("AA", "2021-04-19")]  # fmt: skip
UNCERTAIN = {"2021-11-30": ("FDX", "DASH", "2021-10-25"), "2021-12-31": ("TMUS", "SPGI", "2021-10-25"),
             "2022-04-29": ("ATVI", "AMC", "2022-03-08")}  # fmt: skip
UNCERTAIN_EXTRA = [
    ("PANW", "2021-10-25")
]  # the conservative variant's second candidate for 2021-12-31


def decode(resp):
    b = resp if isinstance(resp, bytes) else resp.encode()
    with contextlib.suppress(zlib.error):
        b = zlib.decompress(b)
    return json.loads(b)


def main() -> int:
    db = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    rows = []

    # identifiers
    seq = defaultdict(list)
    for sid, s, sym in db.execute(
        "select security_id, session, symbol from security_bars order by security_id, session"
    ):
        seq[sid].append((s, sym))
    symbols_of = {sid: list(dict.fromkeys(y for _, y in v)) for sid, v in seq.items()}
    sym_sid = {v[-1][1]: sid for sid, v in seq.items()}
    cik = dict(db.execute("select security_id, cik from security_issuers"))
    cusips = defaultdict(set)
    for (raw,) in db.execute("select raw from corporate_actions"):
        a = json.loads(raw)
        for sf, cf in (("symbol", "cusip"), ("old_symbol", "old_cusip"), ("new_symbol", "new_cusip"),
                       ("acquiree_symbol", "acquiree_cusip"), ("acquirer_symbol", "acquirer_cusip")):  # fmt: skip
            if a.get(sf) and a.get(cf):
                cusips[a[sf]].add(a[cf])
    figi = {}
    for key, resp in db.execute(
        "select request_key, response from external_responses where source = 'openfigi'"
    ):
        with contextlib.suppress(ValueError, TypeError):
            hits = decode(resp)
            if hits:
                figi[key] = (
                    f"{hits[0].get('compositeFIGI') or '-'}/{hits[0].get('shareClassFIGI') or '-'}"
                )

    def ids(sid):
        if sid in (None, "-"):
            return "-", "-", "-"
        syms = symbols_of.get(sid, [])
        cu = sorted({c for s in syms for c in cusips.get(s, ())})
        fg = sorted({f"{s}:{figi[s]}" for s in syms if s in figi})
        return cik.get(sid, "-"), ",".join(cu) or "-", ",".join(fg) or "-"

    def add(cat, symbols, sid, dates, verify, ours, passes, if_failed):
        c, cu, fg = ids(sid)
        n = sum(r[0].startswith(cat) for r in rows) + 1
        rows.append(
            (f"{cat}{n:03d}", symbols, sid, c, cu, fg, dates, verify, ours, passes, if_failed)
        )

    # A. share classes
    for a, b in (
        ("GOOG", "GOOGL"),
        ("FOX", "FOXA"),
        ("NWS", "NWSA"),
        ("LEN", "LEN.B"),
        ("UHAL", "UHAL.B"),
        ("BRK.A", "BRK.B"),
        ("BF.A", "BF.B"),
    ):
        sa, sb = sym_sid.get(a, "-"), sym_sid.get(b, "-")
        add("A", f"{a} / {b}", sa if sa != "-" else sb, "2019-10..2024-11", "two separate permanent ids of one issuer, each typed, with dated listings",
            f"ours: ids {sa} / {sb} ('-' = no daily data; dotted classes never in our pool)", "both classes present as separate securities, typed and dated",
            "FAIL (share classes merged or one missing)")  # fmt: skip
    for t in CLASSES:
        add("A", t, "-", "2016..2024", "present? type? listing and delisting dates?", "rejected by the pool's format rule; no stored bars",
            "present with type and dates, or a documented reason it is absent",
            "FAIL (SEC-confirmed common class missing)" if t in SEC_CONFIRMED_COMMON else "CONDITIONAL (type unknown to us)")  # fmt: skip
    # B. renames
    for sid, v in seq.items():
        for (d0, a), (d1, b) in pairwise(v):
            if a != b:
                add("B", f"{a} -> {b}", sid, f"last {d0}, first {d1}", "same permanent id across the change, with the change date",
                    f"one security in our data; change between {d0} and {d1}", "same id, change dated within the sessions shown",
                    "FAIL (identity split across a rename)")  # fmt: skip
    # C. ticker reuse
    tick_sessions = defaultdict(set)
    for sym, s in db.execute("select symbol, session from ticker_bars where is_filler = 0"):
        tick_sessions[sym].add(s)
    for sid, syms in symbols_of.items():
        for a, b in pairwise(syms):
            common = tick_sessions[a] & tick_sessions[b]
            if common:
                add("C", f"{a} / {b}", sid, f"{min(common)}..{max(common)}", "each ticker-date attributed to the right security",
                    "our security used one ticker; the other belonged to a different security then", "correct attribution on every date",
                    "FAIL (two securities merged under one id)")  # fmt: skip
    for t, story in (("CTRA", "Contura (renamed AMR 2021), then Coterra"), ("FI", "Frank's International (renamed XPRO 2021), then Fiserv (2023)"),
                     ("META", "a fund until 2022, then Facebook"), ("DOC", "Physicians Realty, then Healthpeak (2024)"), ("COHR", "Coherent, then II-VI renamed Coherent (2022)")):  # fmt: skip
        add("C", t, "-", "2016..2024", "two different securities under one ticker, at different dates", story, "two ids, each with its own dated ticker period",
            "FAIL (two securities merged under one id)")  # fmt: skip
    # D. ended securities, by audited class
    with (ROOT / "research/results/phase1m/ended_securities_audit.tsv").open() as f:
        audit = list(csv.DictReader(f, delimiter="\t"))
    for r in audit:
        cls, f25 = r["event_class"], r["form25_delisting"]
        confirmed = cls.startswith("confirmed") or f25.startswith("yes")
        if cls.startswith("not a disappearance"):
            verify, passes, fail = (
                "no permanent delisting at this date (the ticker trades again or the run is a fragment)",
                "the vendor shows continued or resumed trading",
                "CONDITIONAL (investigate)",
            )
        elif cls == "unexplained disappearance":
            verify, passes, fail = (
                "present after it stopped trading; what does the vendor say happened?",
                "present; its reason recorded as new evidence (not tested against ours)",
                "FAIL (missing)" if f25.startswith("yes") else "CONDITIONAL (our record is weak)",
            )
        else:
            verify, passes = (
                "present after its delisting, with delisting date and reason",
                "present; last trading date exact (rationale 3a); delisting date within the Form 25 filing-to-effective window, or within 10 sessions after our last trade without a Form 25 (3b); reason consistent",
            )
            fail = (
                "FAIL (confirmed ended security missing or wrong)"
                if confirmed
                else "CONDITIONAL (our record is single-source)"
            )
        add("D", r["symbol"], int(r["security_id"]), f"last trade {r['last_trade']}", verify,
            f"audited: {cls}; Form 25: {f25}; sources: {r['evidence_sources']}", passes, fail)  # fmt: skip
    # E. long gap
    add("E", "YNDX -> NBIS", 616, "2022-02-25 .. 2024-10-21", "one security across the 665-session suspension", "documented merge exception (a judgment)",
        "same id, the gap shown as no trading", "CONDITIONAL (two ids are defensible: the company changed)")  # fmt: skip
    # F. types
    for sid, sym, typ in db.execute(
        "select security_id, last_symbol, security_type from securities where security_type in ('etf', 'adr', 'partnership', 'preferred', 'unknown') order by security_type, security_id"
    ):
        add("F", sym, sid, "-", "security type", f"ours: {typ}", "same type" if typ != "unknown" else "any type, recorded as new evidence",
            "CONDITIONAL (a type mismatch; more than 2% on established types is FAIL)" if typ != "unknown" else "CONDITIONAL (new evidence)")  # fmt: skip
    # G. raw bars
    for sym, day in DEFECT_BARS:
        r = db.execute(
            "select close, volume, trade_count from ticker_bars where symbol = ? and session = ?",
            (sym, day),
        ).fetchone()
        add("G", sym, sym_sid.get(sym, "-"), day, "raw close, volume and trades on a known Alpaca defect day",
            f"ours (hybrid): close {r[0]}, volume {r[1]:,}, trades {r[2]}" if r else "not in our bars",
            "an independent full-day record, or the same defect recorded", "CONDITIONAL (recorded either way)")  # fmt: skip
    rng = random.Random(SEED)
    sample = db.execute(
        "select symbol, session, close, volume from ticker_bars where is_filler = 0 and session between '2019-10-01' and '2024-11-29' order by symbol, session"
    ).fetchall()
    values = ROOT / "data" / "phase1m" / "sample_bar_values.tsv"  # raw market data: kept out of git
    values.parent.mkdir(parents=True, exist_ok=True)
    with values.open("w") as vf:
        vf.write("symbol\tsession\tclose\tvolume\n")
        for sym, day, c, v in sorted(rng.sample(sample, SAMPLE_SIZE)):
            vf.write(f"{sym}\t{day}\t{c}\t{v}\n")
            add("G", sym, sym_sid.get(sym, "-"), day, "raw (unadjusted) close and volume",
                "ours: Alpaca SIP raw bar (values in data/phase1m/sample_bar_values.tsv, not in git)", "close within 0.5%, volume within 2%",
                "CONDITIONAL (explained venue / session difference); no unadjusted data at all is FAIL")  # fmt: skip
    # H. all 59 decisions
    for (d,) in db.execute("select distinct decision_session from membership order by 1"):
        d = str(d)[:10]
        flag = " (uncertain decision: see I)" if d in UNCERTAIN else ""
        add("H", "100 members", "-", d, "rebuild the decision from the vendor's listings and raw bars with our rule",
            f"ours: stored membership{flag}", "same 100 members, or each difference traced to a security the vendor has and we lack (e.g. a dotted class)",
            "FAIL (cannot rebuild, or a difference with no traceable cause)")  # fmt: skip
    # I. the three uncertain decisions, focused
    for d, (kept, entrant, day) in UNCERTAIN.items():
        r = db.execute(
            "select volume, trade_count from ticker_bars where symbol = ? and session = ?",
            (entrant, day),
        ).fetchone()
        add("I", f"{kept} vs {entrant}", sym_sid.get(entrant, "-"), f"{d} (window day {day})",
            f"{entrant}'s full-day volume on {day}, from a record independent of Alpaca's defect; then the decision recomputed",
            f"ours: {entrant} volume {r[0]:,}, trades {r[1]}; stored member kept: {kept}", "a full-day record that settles the decision either way",
            "CONDITIONAL (stays uncertain if the vendor shares the defect)")  # fmt: skip
    for sym, day in UNCERTAIN_EXTRA:
        r = db.execute(
            "select volume, trade_count from ticker_bars where symbol = ? and session = ?",
            (sym, day),
        ).fetchone()
        add("I", f"TMUS vs {sym}", sym_sid.get(sym, "-"), f"2021-12-31 (window day {day})", f"{sym}'s full-day volume on {day}",
            f"ours: volume {r[0]:,}, trades {r[1]}", "a full-day record", "CONDITIONAL (stays uncertain if the vendor shares the defect)")  # fmt: skip

    with open(sys.argv[1], "w") as f:
        f.write(
            "case\tsymbols\tour_security_id\tcik\tcusips\tfigi_by_ticker\tdates\tverify\tour_record\tpass_if\tif_failed\n"
        )
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")
    print(f"difficult cases: {len(rows)}; by category: {dict(Counter(r[0][0] for r in rows))}")
    print(f"if failed: {dict(Counter(r[10].split(' ')[0] for r in rows))}")
    with_id = [r for r in rows if r[2] not in (None, "-")]
    print(
        f"rows with our security id: {len(with_id)}; of them with a CIK {sum(r[3] != '-' for r in with_id)}, CUSIP {sum(r[4] != '-' for r in with_id)}, FIGI {sum(r[5] != '-' for r in with_id)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
