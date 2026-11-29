#!/usr/bin/env python3
"""Search every stored SEC answer (Stage 1.1's cache, read-only) for the 37 share-class tickers.

Each ticker X.Y is searched in the spellings filings use: X.Y, X-Y, X/Y. Each stored answer is
streamed as one line to `grep -F -w`; the matching answers are read again for context. Coverage
is recorded as in scan_sec_cache_for_cusips.py.

    python research/results/phase1l/scripts/scan_sec_cache_for_symbols.py OUT.json
"""

import json
import sqlite3
import subprocess
import sys
import tempfile
import zlib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CLASSES = [
    "AGM.A",
    "AKO.A",
    "AKO.B",
    "ATH.A",
    "BF.A",
    "BF.B",
    "BH.A",
    "BIO.B",
    "BNRE.A",
    "BRK.A",
    "BRK.B",
    "BWL.A",
    "CBS.A",
    "CIG.C",
    "CRD.A",
    "CRD.B",
    "FCE.A",
    "FCE.B",
    "GEF.B",
    "GTN.A",
    "HEI.A",
    "HVT.A",
    "JW.A",
    "JW.B",
    "LEN.B",
    "MKC.V",
    "MOG.A",
    "MOG.B",
    "OAK.A",
    "OAK.B",
    "OIBR.C",
    "PBR.A",
    "RDS.A",
    "RDS.B",
    "TAP.A",
    "UHAL.B",
    "WSO.B",
]


def body(resp):
    if resp is None:
        return b"", "empty"
    b = resp if isinstance(resp, bytes) else str(resp).encode()
    try:
        return zlib.decompress(b), "compressed"
    except zlib.error:
        return b, "plain"


def main() -> int:
    spell = {}
    for t in CLASSES:
        base, cls = t.split(".")
        for s in (f"{base}.{cls}", f"{base}-{cls}", f"{base}/{cls}"):
            spell[s] = t
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("\n".join(sorted(spell)) + "\n")
        patterns = f.name
    found = Path(patterns).with_suffix(".out")
    db = sqlite3.connect(f"file:{ROOT / 'data/universe_stage.db'}?mode=ro", uri=True)
    kinds, rowids, total = Counter(), [], 0
    with found.open("wb") as gout:
        grep = subprocess.Popen(
            ["grep", "-F", "-w", "-n", "-o", "-f", patterns], stdin=subprocess.PIPE, stdout=gout
        )
        for rowid, resp in db.execute("select rowid, response from external_responses"):
            b, kind = body(resp)
            kinds[kind] += 1
            total += len(b)
            rowids.append(rowid)
            grep.stdin.write(b.replace(b"\n", b" ").replace(b"\r", b" ") + b"\n")
        grep.stdin.close()
        grep.wait()
    hits = {}
    for line in found.read_text().splitlines():
        n, s = line.split(":", 1)
        rowid = rowids[int(n) - 1]
        src, key, resp = db.execute(
            "select source, request_key, response from external_responses where rowid = ?", (rowid,)
        ).fetchone()
        b, _ = body(resp)
        i = b.find(s.encode())
        ctx = b[max(0, i - 400) : i + 200].decode("utf-8", "replace")
        entry = {"spelling": s, "source": src, "key": key, "context": ctx}
        if entry not in hits.setdefault(spell[s], []):
            hits[spell[s]].append(entry)
    found.unlink()
    Path(patterns).unlink()
    summary = {
        "rows_scanned": len(rowids),
        "bytes_scanned": total,
        "answers_by_kind": dict(kinds),
        "tickers_searched": len(CLASSES),
        "tickers_found": len(hits),
        "grep_exit": grep.returncode,
    }
    Path(sys.argv[1]).write_text(json.dumps({"summary": summary, "hits": hits}, indent=1))
    print(json.dumps(summary, indent=1))
    return 0 if grep.returncode in (0, 1) else 1


if __name__ == "__main__":
    sys.exit(main())
