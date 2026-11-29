#!/usr/bin/env python3
"""Search every stored SEC answer (Stage 1.1's cache, read-only) for the rename targets' CUSIPs.

Each stored answer is decompressed and streamed as one line to `grep -F` (many fixed strings in
one pass); the matching lines are then read again for context. Coverage is recorded: rows read,
bytes scanned, answers that were not compressed, and answers that could not be decoded.

    python research/results/phase1l/scripts/scan_sec_cache_for_cusips.py OUT.json
"""

import json
import sqlite3
import subprocess
import sys
import tempfile
import zlib
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rename_targets import targets

ROOT = Path(__file__).resolve().parents[4]


def body(resp) -> tuple[bytes, str]:
    if resp is None:
        return b"", "empty"
    b = resp if isinstance(resp, bytes) else str(resp).encode()
    try:
        return zlib.decompress(b), "compressed"
    except zlib.error:
        return b, "plain"


def main() -> int:
    hy = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    ts = targets(hy)
    owner = {c: f"{t['old']} -> {t['new']}" for t in ts for c in t["cusips"]}
    db = sqlite3.connect(f"file:{ROOT / 'data/universe_stage.db'}?mode=ro", uri=True)
    sql = "select rowid, source, request_key, response from external_responses order by rowid"
    kinds, sources, total = Counter(), Counter(), 0
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("\n".join(sorted(owner)) + "\n")
        patterns = f.name
    found = Path(patterns).with_suffix(".out")
    rowids = []
    with found.open("wb") as gout:
        grep = subprocess.Popen(
            ["grep", "-F", "-n", "-o", "-f", patterns], stdin=subprocess.PIPE, stdout=gout
        )
        for rowid, src, _key, resp in db.execute(sql):
            b, kind = body(resp)
            kinds[kind] += 1
            sources[src] += 1
            total += len(b)
            rowids.append(rowid)
            grep.stdin.write(b.replace(b"\n", b" ").replace(b"\r", b" ") + b"\n")
        grep.stdin.close()
        grep.wait()
    out_lines = found.read_text().splitlines()
    found.unlink()
    Path(patterns).unlink()
    hits = {}
    for line in out_lines:
        n, c = line.split(":", 1)
        rowid = rowids[int(n) - 1]
        src, key, resp = db.execute(
            "select source, request_key, response from external_responses where rowid = ?", (rowid,)
        ).fetchone()
        b, _ = body(resp)
        i = b.find(c.encode())
        hits.setdefault(c, []).append(
            {
                "rename": owner[c],
                "source": src,
                "key": key,
                "context": b[max(0, i - 300) : i + 300].decode("utf-8", "replace"),
            }
        )
    summary = {
        "rows_scanned": len(rowids),
        "bytes_scanned": total,
        "answers_by_kind": dict(kinds),
        "answers_by_source": dict(sources),
        "cusips_searched": len(owner),
        "cusips_found": len(hits),
        "grep_exit": grep.returncode,
    }
    Path(sys.argv[1]).write_text(json.dumps({"summary": summary, "hits": hits}, indent=1))
    print(json.dumps(summary, indent=1))
    return 0 if grep.returncode in (0, 1) else 1


if __name__ == "__main__":
    sys.exit(main())
