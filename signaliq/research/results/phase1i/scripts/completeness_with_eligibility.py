#!/usr/bin/env python3
# ruff: noqa: E501
"""Completeness at the decisions whose window touches a defect month, without a small fixed allowance.

For every ticker without daily data, the tighter strict bound (months the 63-session window
touches; phase1h) is raised by ALLOWANCE average days of each defect month. ALLOWANCE is 9: above
the largest full day observed on any defect date (8.77 average days of the month, LSCC 2021-04-19;
day_size_on_defect_days.txt). A ticker that reaches the N-th member is then tested against two
eligibility conditions that stored monthly bars decide strictly:
- price: the decision is the last session of its month, and Alpaca's monthly close equals the last
  daily close (57,837 of 57,837 ticker-months checked); a monthly close below $5 means the ticker
  fails the $5 filter on the decision day (or had no trade that day);
- history: 126 sessions with a bar need at least 126 trading sessions in the calendar months
  with trades up to the decision month (a month with a trade holds at most all its sessions).
Any ticker still reaching is listed with the share of intact bars on that defect date that were at
least as large as the day it would need.

    python research/results/phase1i/scripts/completeness_with_eligibility.py DB [ALLOWANCE]
"""

import sqlite3
import sys
from collections import defaultdict
from datetime import date

WINDOW, MIN_PRICE, ALLOWANCE, MIN_HISTORY = 63, 5.0, 9.0, 126
DEFECT_MONTHS = {
    date(2021, 4, 1): "2021-04-19",
    date(2021, 10, 1): "2021-10-25",
    date(2022, 3, 1): "2022-03-08",
}


def main() -> int:
    global ALLOWANCE
    if len(sys.argv) > 2:
        ALLOWANCE = float(sys.argv[2])  # sensitivity runs
    db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
    monthly = defaultdict(dict)
    for sym, m, high, close, vol, trades in db.execute(
        "select symbol, month, high, close, volume, trade_count from monthly_bars"
    ):
        monthly[sym][date.fromisoformat(str(m)[:10])] = (high, close, vol, trades or 0)
    cal = [
        date.fromisoformat(s)
        for (s,) in db.execute("select distinct session from security_bars order by 1")
    ]
    ix = {c: i for i, c in enumerate(cal)}
    ses = defaultdict(int)
    for c in cal:
        ses[date(c.year, c.month, 1)] += 1
    thr = {
        date.fromisoformat(str(d)[:10]): v
        for d, v in db.execute(
            "select decision_session, min(median_dollar_volume) from membership where member group by decision_session"
        )
    }
    left = [
        s for (s,) in db.execute("select symbol from candidates where selection = 'not_selected'")
    ]
    print(
        f"Allowance {ALLOWANCE:g} average days per defect month; strict eligibility tests: monthly close >= ${MIN_PRICE:g}, >= {MIN_HISTORY} sessions in months with trades\n"
    )
    total_left = 0
    for d in sorted(thr):
        m0 = date(d.year, d.month, 1)
        touched = sorted({date(c.year, c.month, 1) for c in cal[ix[d] - WINDOW + 1 : ix[d] + 1]})
        dm = [x for x in touched if x in DEFECT_MONTHS]
        if not dm:
            continue
        reach, price_out, hist_out, still = 0, [], [], []
        for s in left:
            b = monthly.get(s, {})
            now = b.get(m0)
            if now is None or now[2] <= 0 or now[0] < MIN_PRICE:
                continue
            base = sum(b[x][0] * b[x][2] for x in touched if x in b and b[x][2] > 0)
            per_day = sum(b[x][0] * b[x][2] / ses[x] for x in dm if x in b and b[x][2] > 0)
            if 2 * (base + ALLOWANCE * per_day) / WINDOW < thr[d]:
                continue
            reach += 1
            need = (thr[d] * WINDOW / 2 - base) / per_day if per_day else float("inf")
            most_bars = sum(ses[x] for x, v in b.items() if x <= m0 and v[2] > 0 and v[3] > 0)
            if now[1] < MIN_PRICE:
                price_out.append(f"{s} (close {now[1]:.2f}, needs {need:.1f} days)")
            elif most_bars < MIN_HISTORY:
                hist_out.append(
                    f"{s} (at most {most_bars} sessions with a bar, needs {need:.1f} days)"
                )
            else:
                still.append(f"{s} (needs a missing day > {need:.1f} average days)")
        total_left += len(still)
        print(
            f"{d} (defect month {', '.join(DEFECT_MONTHS[x] for x in dm)}): reach with the allowance {reach}; "
            f"ineligible by price {len(price_out)} {price_out}; by history {len(hist_out)} {hist_out}; STILL REACHING {len(still)} {still}"
        )
    print(
        f"\ntickers still reaching after the strict eligibility tests, all affected decisions: {total_left}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
