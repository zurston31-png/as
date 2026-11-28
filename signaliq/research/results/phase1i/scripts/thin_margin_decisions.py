#!/usr/bin/env python3
# ruff: noqa: E501
"""The decisions where the completeness proof's closest ticker has under one average day of margin.

For each: the proof's own ratio (4-month span), the tighter strict ratio (months the window
touches), the missing volume that would make it reach the N-th member (in average days of the
window months), the strict eligibility tests (monthly close, sessions in months with trades), and
an indicative ratio: average daily traded value (monthly vwap x volume over the window months,
divided by their sessions) against the N-th member. The indicative ratio is not a bound: a median
can exceed the mean.

    python research/results/phase1i/scripts/thin_margin_decisions.py DB
"""

import sqlite3
import sys
from collections import defaultdict
from datetime import date

WINDOW = 63
CASES = [
    ("2020-01-31", "VRSN"),
    ("2021-05-28", "TRIP"),
    ("2021-09-30", "CLVT"),
    ("2022-02-28", "CFLT"),
    ("2023-08-31", "WAT"),
    ("2024-05-31", "RL"),
]


def back(m: date, k: int) -> date:
    y, mo = divmod(m.year * 12 + m.month - 1 - k, 12)
    return date(y, mo + 1, 1)


def main() -> int:
    db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
    cal = [
        date.fromisoformat(s)
        for (s,) in db.execute("select distinct session from security_bars order by 1")
    ]
    ix = {c: i for i, c in enumerate(cal)}
    ses = defaultdict(int)
    for c in cal:
        ses[date(c.year, c.month, 1)] += 1
    thr = {
        str(d)[:10]: v
        for d, v in db.execute(
            "select decision_session, min(median_dollar_volume) from membership where member group by decision_session"
        )
    }
    print(
        "decision    ticker  proof ratio  tight ratio  days to reach (tight)  close  sessions<=decision  indicative mean/N-th"
    )
    for d, sym in CASES:
        dd = date.fromisoformat(d)
        m0 = date(dd.year, dd.month, 1)
        b = {
            date.fromisoformat(str(m)[:10]): (h, c, v, vw, n)
            for m, h, c, v, vw, n in db.execute(
                "select month, high, close, volume, vwap, trade_count from monthly_bars where symbol=?",
                (sym,),
            )
        }
        touched = sorted({date(c.year, c.month, 1) for c in cal[ix[dd] - WINDOW + 1 : ix[dd] + 1]})
        span = [back(m0, k) for k in range(4)]
        hv = lambda ms, b=b: sum(b[x][0] * b[x][2] for x in ms if x in b and b[x][2] > 0)  # noqa: E731
        proof, tight = 2 * hv(span) / WINDOW / thr[d], 2 * hv(touched) / WINDOW / thr[d]
        per_day = hv(touched) / sum(ses[x] for x in touched)
        days = (thr[d] * WINDOW / 2 - hv(touched)) / per_day
        most = sum(ses[x] for x, v in b.items() if x <= m0 and v[2] > 0 and v[4])
        mean = sum(b[x][3] * b[x][2] for x in touched if x in b) / sum(ses[x] for x in touched)
        print(
            f"{d}  {sym:6}  {proof:11.3f}  {tight:11.3f}  {days:21.1f}  {b[m0][1]:5.2f}  {most:18}  {mean / thr[d]:.2f}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
