#!/usr/bin/env python3
"""Search every stored SEC answer (Stage 1.1's cache, read-only) for the target CUSIPs.

python research/results/phase1l/scripts/scan_sec_cache_for_cusips.py OUT.json
"""

import contextlib
import json
import re
import sqlite3
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rename_targets import targets

ROOT = Path(__file__).resolve().parents[4]
hy = sqlite3.connect(f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True)
cusips = {c for t in targets(hy) for c in t["cusips"]}
pat = re.compile("|".join(sorted(cusips)).encode())
db = sqlite3.connect(f"file:{ROOT / 'data/universe_stage.db'}?mode=ro", uri=True)
hits = {}
n = 0
for src, key, resp in db.execute("select source, request_key, response from external_responses"):
    n += 1
    b = resp if isinstance(resp, bytes) else str(resp if resp is not None else "").encode()
    with contextlib.suppress(zlib.error):
        b = zlib.decompress(b)
    for m in pat.finditer(b):
        c = m.group().decode()
        ctx = b[max(0, m.start() - 300) : m.end() + 300].decode("utf-8", "replace")
        hits.setdefault(c, []).append({"source": src, "key": key, "context": ctx})
Path(sys.argv[1]).write_text(
    json.dumps({"rows_scanned": n, "cusips_searched": len(cusips), "hits": hits}, indent=1)
)
print(f"rows scanned {n}; CUSIPs searched {len(cusips)}; CUSIPs found {len(hits)}")
