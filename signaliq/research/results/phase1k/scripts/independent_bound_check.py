#!/usr/bin/env python3
# ruff: noqa: E501
"""Independent check of the strict median bound (Phase 1k). Shares no code with phase1j.

Differences from phase1j's implementation, on purpose:
- the window comes from the exchange calendar the membership rule uses (app.data.validation.
  trading_days), not from the sessions present in the data;
- medians are recomputed from security_bars, not read from the membership table (and then
  compared with it);
- the bound is found exactly, by enumerating the thresholds where the count can change
  (S_k / j), not by bisection;
- a security whose ticker changed inside the window is not skipped: the monthly bars of every
  ticker it traded under in the window are summed (and, separately, the bound from the decision
  day's ticker alone is reported, which is what a ticker without daily data gets).

Checks:
A. calendar: exchange sessions vs sessions present in security_bars;
B. data premises, for every (ticker, month) with daily bars: monthly volume = sum of daily
   volumes, monthly high >= every daily close, and no month with daily bars but no monthly bar;
C. every eligible security-decision: recomputed median = stored median, and median <= bound;
D. the same with the decision-day ticker plus every earlier ticker in its rename chain, as recorded
   in Alpaca's stored corporate-action pool, each earlier ticker only up to the month of its rename
   (what a ticker without daily data can get); undated chains reported too.

    python research/results/phase1k/scripts/independent_bound_check.py DB
"""

import contextlib
import json
import math
import sqlite3
import statistics
import sys
import zlib
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from app.data.validation import trading_days

HALF = 32  # 63 sessions: the median is the 32nd value, so median >= T needs 32 values >= T


def exact_bound(caps: list[tuple[float, int]]) -> float:
    """Largest T with sum(min(w, floor(s / T))) >= HALF, for caps [(s, w)]."""
    candidates = sorted({s / j for s, w in caps if s > 0 for j in range(1, w + 1)}, reverse=True)
    for t in candidates:
        if (
            sum(
                min(w, int(s // t) if s / t - int(s // t) < 1 - 1e-12 else int(s // t) + 1)
                for s, w in caps
            )
            >= HALF
        ):
            return t
    return 0.0


def main() -> int:
    path = sys.argv[1]
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    calendar = trading_days(date(2016, 1, 1), date(2024, 12, 31))
    data_sessions = {
        date.fromisoformat(s) for (s,) in db.execute("select distinct session from security_bars")
    }
    lo, hi = date(2019, 9, 1), date(2024, 11, 29)
    exch = {d for d in calendar if lo <= d <= hi}
    data = {d for d in data_sessions if lo <= d <= hi}
    print(
        f"A. calendar 2019-09-01..2024-11-29: exchange sessions {len(exch)}, sessions in security_bars {len(data)}; "
        f"exchange-only {sorted(exch - data)[:5]}, data-only {sorted(data - exch)[:5]}"
    )

    monthly = {}
    for sym, m, high, vol in db.execute("select symbol, month, high, volume from monthly_bars"):
        monthly[(sym, str(m)[:7])] = (high, vol)
    daily = defaultdict(lambda: [0, 0.0, 0])
    for sym, s, close, vol in db.execute(
        "select symbol, session, close, volume from ticker_bars where is_filler = 0"
    ):
        k = (sym, s[:7])
        daily[k][0] += vol
        daily[k][1] = max(daily[k][1], close)
        daily[k][2] += 1
    vol_bad = [k for k, (v, c, n) in daily.items() if k in monthly and monthly[k][1] != v]
    high_bad = [k for k, (v, c, n) in daily.items() if k in monthly and monthly[k][0] < c - 1e-9]
    missing = [k for k in daily if k not in monthly and "2016-01" <= k[1] <= "2024-11"]
    print(
        f"B. ticker-months with daily bars: {len(daily)}; monthly volume != sum of daily: {len(vol_bad)} {vol_bad[:5]}; "
        f"monthly high < a daily close: {len(high_bad)} {high_bad[:5]}; daily bars but no monthly bar: {len(missing)} {missing[:5]}"
    )

    index = {d: i for i, d in enumerate(calendar)}
    bars = defaultdict(dict)
    for sid, s, sym, close, vol in db.execute(
        "select security_id, session, symbol, close, volume from security_bars"
    ):
        bars[sid][date.fromisoformat(s)] = (sym, close * vol)
    older = defaultdict(set)
    for (resp,) in db.execute(
        "select response from external_responses where source = 'alpaca_pool'"
    ):
        body = resp if isinstance(resp, bytes) else resp.encode()
        with contextlib.suppress(zlib.error):
            body = zlib.decompress(body)
        for a in json.loads(body):
            if a.get("action_type") == "name_change":
                when = (a.get("process_date") or a.get("ex_date"))[:7]
                older[a["new_symbol"]].add((a["old_symbol"], when))

    def plus_two_months(ym):
        if ym == "9999-12":
            return ym
        y, m = divmod(int(ym[:4]) * 12 + int(ym[5:7]) - 1 + 2, 12)
        return f"{y:04d}-{m + 1:02d}"

    def chain(sym, dated, decision_month="9999-12"):
        """{ticker: last month (YYYY-MM) it belonged to the security trading as sym in the
        decision month}. Dated: a rename counts only while the new ticker belonged to the security,
        and the old ticker only up to that rename. Undated: every recorded rename, no limit."""
        last = {sym: decision_month if dated else "9999-12"}
        todo = [sym]
        while todo:
            cur = todo.pop()
            for o, when in older.get(cur, ()):
                if dated and when > plus_two_months(last[cur]):
                    continue  # recorded dates trail the first trade under the new ticker by up to ~10 days
                cut = when if dated else "9999-12"
                if cut > last.get(o, ""):
                    last[o] = cut
                    todo.append(o)
        return last

    viol_chain = viol_undated = 0
    chain_examples = []
    checked = mismatch = viol_all = viol_one = multi = 0
    worst = 0.0
    examples = []
    for d, sid, stored in db.execute(
        "select decision_session, security_id, median_dollar_volume from membership where eligible"
    ):
        d = date.fromisoformat(str(d)[:10])
        window = calendar[index[d] - 62 : index[d] + 1]
        values = [bars[sid][s][1] if s in bars[sid] else 0.0 for s in window]
        median = statistics.median(values)
        checked += 1
        if not math.isclose(median, stored or 0.0, rel_tol=1e-9, abs_tol=1e-6):
            mismatch += 1
        if median <= 0:
            continue
        per_month = defaultdict(int)
        for s in window:
            per_month[f"{s:%Y-%m}"] += 1
        syms = {bars[sid][s][0] for s in window if s in bars[sid]}
        multi += len(syms) > 1

        def caps(symbols, per_month=per_month):
            limit = symbols if isinstance(symbols, dict) else dict.fromkeys(symbols, "9999-12")
            return [
                (
                    sum(
                        monthly.get((y, m), (0, 0))[0] * monthly.get((y, m), (0, 0))[1]
                        for y, until in limit.items()
                        if m <= until
                    ),
                    w,
                )
                for m, w in per_month.items()
            ]

        b_all = exact_bound(caps(syms))
        b_one = exact_bound(caps({bars[sid][d][0]}))
        b_chain = exact_bound(caps(chain(bars[sid][d][0], dated=True, decision_month=f"{d:%Y-%m}")))
        viol_undated += median > exact_bound(caps(chain(bars[sid][d][0], dated=False))) * (1 + 1e-9)
        if median > b_chain * (1 + 1e-9):
            viol_chain += 1
            if len(chain_examples) < 15:
                chain_examples.append(
                    (
                        str(d),
                        sid,
                        sorted(syms),
                        chain(bars[sid][d][0], dated=True, decision_month=f"{d:%Y-%m}"),
                    )
                )
        worst = max(worst, median / b_all if b_all else math.inf)
        if median > b_all * (1 + 1e-9):
            viol_all += 1
        if median > b_one * (1 + 1e-9):
            viol_one += 1
            if len(examples) < 10:
                examples.append(
                    (
                        str(d),
                        sid,
                        sorted(syms),
                        round(median / b_one, 3) if b_one else "no monthly bars for that ticker",
                    )
                )
    print(f"C. eligible security-decisions: {checked}; recomputed median != stored: {mismatch}")
    print(f"   window spans more than one ticker: {multi}")
    print(
        f"   median above the bound (all tickers of the security in the window): {viol_all}; highest median / bound {worst:.4f}"
    )
    print(f"   median above the bound from the decision-day ticker alone: {viol_one} {examples}")
    print(
        f"D. median above the bound from the decision-day ticker plus its recorded rename chain, dated: {viol_chain} {chain_examples}"
    )
    print(f"   same with undated chains: {viol_undated}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
