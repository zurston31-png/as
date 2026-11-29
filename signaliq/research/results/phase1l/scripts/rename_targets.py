#!/usr/bin/env python3
# ruff: noqa: E501
"""The renamed tickers that are not in the candidate pool (read-only helper).

Returns one record per (old ticker -> new ticker) rename from Alpaca's stored corporate-action pool
whose new ticker is not a candidate: dates, CUSIPs, and every other stored Alpaca action on the
same CUSIP.
"""

import contextlib
import json
import sqlite3
import zlib
from collections import defaultdict


def pool_actions(db: sqlite3.Connection) -> list[dict]:
    out = []
    for (resp,) in db.execute(
        "select response from external_responses where source = 'alpaca_pool'"
    ):
        body = resp if isinstance(resp, bytes) else resp.encode()
        with contextlib.suppress(zlib.error):
            body = zlib.decompress(body)
        out += json.loads(body)
    return out


def targets(db: sqlite3.Connection) -> list[dict]:
    cand = {s for (s,) in db.execute("select symbol from candidates")}
    acts = pool_actions(db)
    by_cusip = defaultdict(list)
    for a in acts:
        for k in ("cusip", "old_cusip", "new_cusip", "acquiree_cusip", "acquirer_cusip"):
            if a.get(k):
                by_cusip[a[k]].append(a)
    seen, out = set(), []
    for a in acts:
        if a["action_type"] != "name_change" or a["new_symbol"] in cand:
            continue
        key = (a["old_symbol"], a["new_symbol"])
        if key in seen:
            continue
        seen.add(key)
        cusips = {a.get("old_cusip"), a.get("new_cusip")} - {None, ""}
        other = [
            x
            for c in cusips
            for x in by_cusip[c]
            if x is not a and x.get("action_type") != "name_change"
        ]
        out.append({"old": a["old_symbol"], "new": a["new_symbol"], "date": a["process_date"][:10],
                    "cusips": sorted(cusips), "old_in_pool": a["old_symbol"] in cand, "other_actions": other})  # fmt: skip
    return out
