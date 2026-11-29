#!/usr/bin/env python3
# ruff: noqa: E501
"""Independent review of the 15 PASS decisions (read-only).

Uses the exact bound of research/results/phase1k/scripts/independent_bound_check.py (enumeration,
not bisection) and its own rename chain, eligibility tests and allowances, not the phase1j/phase1k
recheck code. For each PASS decision and each candidate without daily data: the largest possible
63-session median when (a) a known defect day lost 15 average days and (b) every month of the
window hid a lost day of 9 average days. The decision holds if no eligible ticker reaches the
100th member's median in either case.

    python research/results/phase1l/scripts/independent_pass_review.py DB DECISION_STATUS_FINAL.txt
"""

import contextlib
import json
import sqlite3
import sys
import zlib
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research" / "results" / "phase1k" / "scripts"))
from independent_bound_check import exact_bound  # noqa: E402

from app.data.validation import trading_days  # noqa: E402

DEFECT = {"2021-04", "2021-10", "2022-03"}


def main() -> int:
    db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
    passes = [
        line[:10] for line in Path(sys.argv[2]).read_text().splitlines() if line[12:16] == "PASS"
    ]
    cal = trading_days(date(2016, 1, 1), date(2024, 12, 31))
    ix = {d: i for i, d in enumerate(cal)}
    per_month = defaultdict(int)
    for d in cal:
        per_month[f"{d:%Y-%m}"] += 1
    monthly = defaultdict(dict)
    for sym, m, high, close, vol, trades in db.execute(
        "select symbol, month, high, close, volume, trade_count from monthly_bars"
    ):
        monthly[sym][str(m)[:7]] = (high, close, vol, trades or 0)
    daily = {s for (s,) in db.execute("select distinct symbol from security_bars")}
    left = [
        s
        for (s,) in db.execute("select symbol from candidates where selection = 'not_selected'")
        if s not in daily
    ]
    older = defaultdict(list)
    for (resp,) in db.execute(
        "select response from external_responses where source = 'alpaca_pool'"
    ):
        body = resp if isinstance(resp, bytes) else resp.encode()
        with contextlib.suppress(zlib.error):
            body = zlib.decompress(body)
        for a in json.loads(body):
            if a.get("action_type") == "name_change":
                older[a["new_symbol"]].append((a["old_symbol"], a["process_date"][:7]))
    cutoff = {
        str(d)[:10]: v
        for d, v in db.execute(
            "select decision_session, min(median_dollar_volume) from membership where member = 1 group by decision_session"
        )
    }

    def plus2(ym):
        y, m = divmod(int(ym[:4]) * 12 + int(ym[5:]) + 1, 12)
        return f"{y}-{m + 1:02d}"

    def chain(sym, dm):
        last, todo = {sym: dm}, [sym]
        while todo:
            cur = todo.pop()
            for o, when in older.get(cur, ()):
                if when <= plus2(last[cur]) and when > last.get(o, ""):
                    last[o] = when
                    todo.append(o)
        return last

    print(f"PASS decisions reviewed: {len(passes)}; candidates without daily data: {len(left)}")
    ok_all = True
    for ds in passes:
        d = date.fromisoformat(ds)
        dm = f"{d:%Y-%m}"
        w = defaultdict(int)
        for s in cal[ix[d] - 62 : ix[d] + 1]:
            w[f"{s:%Y-%m}"] += 1
        t = cutoff[ds]
        worst = (0.0, None, None)
        for sym in left:
            ch = chain(sym, dm)
            now = monthly.get(sym, {}).get(dm)
            if now is None or now[2] <= 0 or now[1] < 5:
                continue  # no trade in the decision month, or a monthly close below $5
            hist = sum(
                per_month[m]
                for y, until in ch.items()
                for m, v in monthly.get(y, {}).items()
                if m <= min(dm, until) and v[2] > 0 and v[3] > 0
            )
            if hist < 126:
                continue
            base = {
                m: sum(
                    monthly.get(y, {}).get(m, (0, 0, 0))[0]
                    * monthly.get(y, {}).get(m, (0, 0, 0))[2]
                    for y, until in ch.items()
                    if m <= until
                )
                for m in w
            }
            for label, extra in (
                ("known defect 15 days", {m: 15 for m in w if m in DEFECT}),
                ("9 days every month", dict.fromkeys(w, 9)),
            ):
                caps = [(base[m] * (1 + extra.get(m, 0) / per_month[m]), w[m]) for m in w]
                b = exact_bound(caps)
                if b / t > worst[0]:
                    worst = (b / t, sym, label)
        ok = worst[0] < 1
        ok_all &= ok
        print(
            f"{ds}: largest possible median / 100th member = {worst[0]:.3f} ({worst[1]}, {worst[2]}) -> {'holds' if ok else 'FAILS'}"
        )
    print(f"\nall PASS decisions hold within the pool as built: {ok_all}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
