#!/usr/bin/env python3
# ruff: noqa: E501
"""The smallest hidden-volume scenarios that would let a ticker without daily data reach the
100th member, at every decision (read-only; uses completeness_recheck_v2's data and bound).

For each eligible ticker (price and history tests passed; type never used) three numbers:
- one month: the smallest lost day (in average days of that month) that, added to a single month
  of the window, lets the strict median bound reach the cutoff;
- every month: the same lost day added to every month of the window at once (Phase 1j's measure);
- cheapest total: the least hidden dollar volume, spread over the window's months in the cheapest
  way, that lets the bound reach (greedy, exact for this count), in average days of the ticker.
Reaching the bound is necessary for a ticker to become a member, not sufficient: the bound allows
every session that could be at the cutoff to be exactly there.

    python research/results/phase1k/scripts/minimum_scenarios.py DB
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import completeness_recheck_v2 as v

TOP = 3


def cheapest_total(caps: list[tuple[float, int]], t: float) -> float:
    have = sum(min(w, math.floor(s / t + 1e-9)) for s, w in caps)
    need = v.NEED - have
    if need <= 0:
        return 0.0
    steps = []
    for s, w in caps:
        c = min(w, math.floor(s / t + 1e-9))
        if c < w:
            steps.append(t * (c + 1) - s)  # first extra session in this month
            steps += [t] * (w - c - 1)  # each further one costs a full cutoff
    steps.sort()
    return sum(steps[:need]) if len(steps) >= need else math.inf


def main() -> int:
    data = v.Data(sys.argv[1])
    print(
        "decision    ticker  one month (days, month)  every month (days)  cheapest total (avg days; $)"
    )
    for d in sorted(data.thr):
        m0, w, t = v.month_of(d), data.window(d), data.thr[d]
        rows = []
        for sym in data.left:
            totals = {x: data.month_total(sym, x, m0) for x in w}
            if sum(s * (1 + v.MAX_A / data.n[x]) for x, s in totals.items()) < v.NEED * t:
                continue
            if data.eligibility(sym, d) is not None:
                continue
            caps = [(totals[x], w[x]) for x in w]
            total = cheapest_total(caps, t)
            per_day = sum(totals.values()) / sum(data.n[x] for x in w)
            one = math.inf, None
            for x in w:
                lo, hi = 0.0, v.MAX_A

                def reaches(a, x=x, w=w, totals=totals, t=t):
                    return (
                        sum(
                            min(
                                w[y],
                                math.floor(
                                    totals[y] * ((1 + a / data.n[y]) if y == x else 1) / t + 1e-9
                                ),
                            )
                            for y in w
                        )
                        >= v.NEED
                    )

                if not reaches(hi):
                    continue
                for _ in range(40):
                    mid = (lo + hi) / 2
                    lo, hi = (lo, mid) if reaches(mid) else (mid, hi)
                one = min(one, (hi, x))
            every = data.breakpoint(sym, d, w, "any")
            rows.append((total / per_day if per_day else math.inf, total, sym, one, every))
        rows.sort()
        for days, total, sym, one, every in rows[:TOP]:
            o = f"{one[0]:.1f} ({one[1]:%Y-%m})" if one[1] else "> 30"
            print(
                f"{d}  {sym:6}  {o:23}  {f'{every:.1f}' if every < math.inf else '> 30':>18}  {days:.1f}; {total:,.0f}"
            )
        if not rows:
            print(f"{d}  -       none reaches with up to 30 days in every month")
    return 0


if __name__ == "__main__":
    sys.exit(main())
