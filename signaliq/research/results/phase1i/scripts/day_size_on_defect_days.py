#!/usr/bin/env python3
# ruff: noqa: E501
"""How large was a full trading day on each defect date? (stored data only, read-only)

The completeness allowance assumes a defective day lost at most ALLOWANCE average days of a
security's volume in that month. On each defect date, roughly half the liquid securities kept an
intact bar. Their volume that day divided by their own average daily volume that month (r) shows
how large a full day was on that date. A bar counts as intact when its trades are at least 50% of
its 20-session median (the trade ratios on these dates are bimodal: below 2% or above 50%).
Energy-related issuers (SIC 1300-1399 oil and gas extraction, 2900-2999 petroleum refining,
4400-4499 water transport, 4610-4619 pipelines) are shown separately for 2022-03-08.

    python research/results/phase1i/scripts/day_size_on_defect_days.py DB
"""

import sqlite3
import statistics
import sys
from collections import defaultdict

DAYS = ["2021-04-19", "2021-10-25", "2022-03-08"]


def energy(sic: str | None) -> bool:
    return (
        sic is not None
        and sic.isdigit()
        and (
            1300 <= int(sic) <= 1399
            or 2900 <= int(sic) <= 2999
            or 4400 <= int(sic) <= 4499
            or 4610 <= int(sic) <= 4619
        )
    )


def main() -> int:
    db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
    cal = [s for (s,) in db.execute("select distinct session from security_bars order by 1")]
    ix = {d: i for i, d in enumerate(cal)}
    sic = {}
    for sid, code in db.execute("select security_id, sic from issuer_sic order by as_of"):
        sic[sid] = (
            code  # latest on file; shortcut: not point in time, fine for a sector split of 2021-2022 days
        )
    bars = defaultdict(dict)
    for sid, s, v, n, sym in db.execute(
        "select security_id, session, volume, trade_count, symbol from security_bars where session between '2021-03-01' and '2022-03-31'"
    ):
        bars[sid][s] = (v, n or 0, sym)
    print(
        "r = volume on the defect date / the security's average daily volume over that calendar month (daily bars)"
    )
    print("intact bars only (trades >= 50% of the 20-session median, median >= 1,000)\n")
    for day in DAYS:
        i = ix[day]
        month = [d for d in cal if d[:7] == day[:7]]
        rs = []
        for sid, by in bars.items():
            if day not in by:
                continue
            med = statistics.median(by.get(cal[j], (0, 0, ""))[1] for j in range(i - 20, i))
            v, n, sym = by[day]
            if med < 1000 or n < 0.5 * med:
                continue
            mv = [by[d][0] for d in month if d in by]
            if len(mv) < len(month):
                continue
            rs.append((v / statistics.mean(mv), sym, energy(sic.get(sid))))
        rs.sort()
        q = lambda xs, p: xs[min(len(xs) - 1, int(p * len(xs)))][0]  # noqa: E731
        print(
            f"{day}: {len(rs)} intact bars; r median {q(rs, 0.5):.2f}, p90 {q(rs, 0.9):.2f}, p99 {q(rs, 0.99):.2f}, max {rs[-1][0]:.2f} ({rs[-1][1]})"
        )
        print(
            f"  share with r > 2: {sum(r > 2 for r, *_ in rs) / len(rs):.1%}; r > 3: {sum(r > 3 for r, *_ in rs) / len(rs):.1%}; top 5: {[(s, round(r, 2)) for r, s, _ in rs[-5:]]}"
        )
        en = [x for x in rs if x[2]]
        if en:
            print(
                f"  energy-related issuers: {len(en)}; r median {q(en, 0.5):.2f}, max {en[-1][0]:.2f} ({en[-1][1]}); r > 3: {sum(r > 3 for r, *_ in en)}; top 5: {[(s, round(r, 2)) for r, s, _ in en[-5:]]}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
