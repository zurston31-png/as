#!/usr/bin/env python3
# ruff: noqa: E501
"""Ticker changes in the daily data: recorded by Alpaca? gaps? double counting? (read-only)

For every security whose daily bars (security_bars) carry more than one ticker:
- each change old -> new is looked up in Alpaca's stored rename records (alpaca_pool name_change,
  following chains);
- the trading sessions between the old ticker's last bar and the new ticker's first bar that have
  no bar are counted (a gap counts as 0 in a median window and is missing from the history count);
- double counting: whether both tickers have a ticker_bars row on the same session (security_bars
  keeps one row per session by its primary key, so a session can never be counted twice there; this
  shows where a choice between two rows was made).

    python research/results/phase1k/scripts/ticker_change_audit.py DB
"""

import contextlib
import json
import sqlite3
import sys
import zlib
from collections import defaultdict
from datetime import date
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from app.data.validation import trading_days


def main() -> int:
    db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
    older = defaultdict(set)
    for (resp,) in db.execute(
        "select response from external_responses where source = 'alpaca_pool'"
    ):
        body = resp if isinstance(resp, bytes) else resp.encode()
        with contextlib.suppress(zlib.error):
            body = zlib.decompress(body)
        for a in json.loads(body):
            if a.get("action_type") == "name_change":
                older[a["new_symbol"]].add(a["old_symbol"])

    def recorded(old, new):
        seen, todo = {new}, [new]
        while todo:
            for o in older.get(todo.pop(), ()):
                if o == old:
                    return True
                if o not in seen:
                    seen.add(o)
                    todo.append(o)
        return False

    cal = trading_days(date(2016, 1, 1), date(2024, 12, 31))
    ix = {d: i for i, d in enumerate(cal)}
    rows = defaultdict(list)
    for sid, s, sym in db.execute(
        "select security_id, session, symbol from security_bars order by security_id, session"
    ):
        rows[sid].append((date.fromisoformat(s), sym))
    tick = defaultdict(set)
    for sym, s in db.execute("select symbol, session from ticker_bars where is_filler = 0"):
        tick[sym].add(s)
    members = defaultdict(set)
    for d, sid in db.execute("select decision_session, security_id from membership where member"):
        members[sid].add(date.fromisoformat(str(d)[:10]))
    changes = []
    for sid, rs in rows.items():
        for (d0, a), (d1, b) in pairwise(rs):
            if a != b:
                changes.append((sid, a, b, d0, d1, ix[d1] - ix[d0] - 1))
    unrec = [c for c in changes if not recorded(c[1], c[2])]
    gaps = [c for c in changes if c[5] > 0]
    both = [c for c in changes if tick[c[1]] & tick[c[2]]]
    print(
        f"securities with more than one ticker in their daily bars: {len({c[0] for c in changes})}; ticker changes: {len(changes)}"
    )
    print(
        f"changes recorded in Alpaca's rename records (following chains): {len(changes) - len(unrec)} of {len(changes)}"
    )
    print(
        f"  not recorded: {len(unrec)}: "
        + "; ".join(f"id {s} {a}->{b} {d1}" for s, a, b, d0, d1, g in unrec)
    )
    print(
        f"changes with sessions missing between the old ticker's last bar and the new one's first: {len(gaps)}"
    )
    for s, a, b, d0, d1, g in gaps:
        affected = sorted(d for d in members[s] if ix[d] - 62 <= ix[d1] - 1 and ix[d0] + 1 <= ix[d])
        print(
            f"  id {s} {a} (last {d0}) -> {b} (first {d1}): {g} sessions without a bar; member at decisions whose window holds the gap: {[str(x) for x in affected]}"
        )
    print(
        f"changes where both tickers have a daily bar on a common session (security_bars kept one): {len(both)}"
    )
    for s, a, b, *_ in both[:20]:
        common = sorted(tick[a] & tick[b])
        print(f"  id {s} {a} / {b}: {len(common)} common sessions, {common[0]}..{common[-1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
