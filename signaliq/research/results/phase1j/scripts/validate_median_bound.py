#!/usr/bin/env python3
# ruff: noqa: E501
"""Self-check of the strict median bound on securities WITH daily data (read-only).

For every eligible security at every decision, the stored 63-session median (from daily bars)
must not exceed the bound computed from its monthly bars only (completeness_recheck.py's method).
Securities whose ticker changed inside the window are skipped (the monthly bars are per ticker).

    python research/results/phase1j/scripts/validate_median_bound.py DB
"""

import math
import sys
from collections import defaultdict

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from completeness_recheck import NEED, Data


def bound(data, sym, w):
    bars = data.monthly.get(sym, {})
    s = {x: (bars[x][0] * bars[x][2] if x in bars and bars[x][2] > 0 else 0.0) for x in w}
    lo, hi = 0.0, max(s.values() or [0.0]) + 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        ok = sum(min(w[x], math.floor(s[x] / mid + 1e-12)) for x in w) >= NEED if mid > 0 else True
        lo, hi = (mid, hi) if ok else (lo, mid)
    return lo


def main() -> int:
    import sqlite3
    from datetime import date

    data = Data(sys.argv[1])
    db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
    symbols = defaultdict(set)
    for sid, s, sym in db.execute("select security_id, session, symbol from security_bars"):
        symbols[sid].add((s, sym))
    checked = skipped = 0
    worst = (0.0, None)
    bad = defaultdict(list)
    for d, sid, med in db.execute(
        "select decision_session, security_id, median_dollar_volume from membership where eligible and median_dollar_volume > 0"
    ):
        dd = date.fromisoformat(str(d)[:10])
        w = data.window(dd)
        first = data.cal[data.ix[dd] - 62].isoformat()
        syms = {sym for s, sym in symbols[sid] if first <= s <= dd.isoformat()}
        if len(syms) != 1:
            skipped += 1
            continue
        b = bound(data, syms.pop(), w)
        checked += 1
        ratio = med / b if b else math.inf
        if ratio > worst[0]:
            worst = (ratio, (dd, sid))
        if med > b * (1 + 1e-9):
            bad[dd].append(sid)
    per_decision = {str(k): len(v) for k, v in sorted(bad.items())}
    print(
        f"eligible security-decisions checked: {checked}; skipped (ticker changed in the window): {skipped}"
    )
    print(
        f"stored median above the monthly-bar bound: {sum(map(len, bad.values()))} ({per_decision})"
    )
    print(f"highest stored median / bound: {worst[0]:.4f} at {worst[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
