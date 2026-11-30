#!/usr/bin/env python3
# ruff: noqa: E501
"""Review of the 47 non-common securities shown capable of entering the top 100 (read-only).

The original list (rationale revision 2) is reproduced and kept; a revised classification is
added beside it. Why defect days matter here: a known Alpaca defect only removes trades, so it can
make a stored median too LOW, never too high. A security's capability cannot be invented by a
defect, but the 100th member's median can be understated in a window that holds an unrepaired
defect day (2021-10-25, 2022-03-08). The repaired 2021-04-19 bars are Alpaca's own later revision
(provider-internal evidence). Classes:
- CONFIRMED on stored data: capable at >= 1 decision whose 63-session window holds none of those
  days (still Alpaca's data: not independent validation);
- CONDITIONAL: capable only at decisions whose window holds an unrepaired defect day or the repaired
  day;
- UNRESOLVED: neither;
plus independent support where stored: IEX exchange volume (a subset of all trades, so a strict
lower bound on consolidated volume; IEX's own feed, delivered through the same distributor) for
SPY and QQQ, dates up to 2024 only.

    python research/results/phase1m/scripts/critical_47_review.py OUT.tsv
"""

import sqlite3
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from app.data.validation import trading_days  # noqa: E402

UNREPAIRED = {date(2021, 10, 25), date(2022, 3, 8)}
REPAIRED = {date(2021, 4, 19)}


def main() -> int:
    db = sqlite3.connect(
        f"file:{ROOT / 'data/stage_1_1_hybrid/universe_stage.db'}?mode=ro", uri=True
    )
    iex = sqlite3.connect(f"file:{ROOT / 'data/signaliq.db'}?mode=ro", uri=True)
    cal = trading_days(date(2016, 1, 1), date(2024, 12, 31))
    ix = {d: i for i, d in enumerate(cal)}
    m100 = {
        date.fromisoformat(str(d)[:10]): v
        for d, v in db.execute(
            "select decision_session, min(median_dollar_volume) from membership where member = 1 group by decision_session"
        )
    }
    non = {
        sid: (t, s)
        for sid, t, s in db.execute(
            "select security_id, security_type, last_symbol from securities where security_type in ('adr', 'etf', 'unknown')"
        )
    }
    bars = defaultdict(dict)
    for sid, s, c, v in db.execute(
        f"select security_id, session, close, volume from security_bars where security_id in ({','.join(map(str, non))})"
    ):
        bars[sid][date.fromisoformat(s)] = (c, c * v)
    iexv = defaultdict(dict)
    for sym, ts, c, v in iex.execute(
        "select symbol, timestamp, close, volume from bars where symbol in ('SPY', 'QQQ') and timeframe = '1Day' and timestamp < '2025-01-01'"
    ):
        iexv[sym][date.fromisoformat(ts[:10])] = c * v
    rows = []
    for sid, (t, sym) in sorted(non.items(), key=lambda x: x[1][1]):
        b = bars[sid]
        capable, clean, cond = [], [], []
        for d in sorted(m100):
            w = cal[ix[d] - 62 : ix[d] + 1]
            if (
                d not in b
                or b[d][0] < 5
                or sum(1 for x in b if x <= d) < 126
                or sum(1 for s in w if s in b) < 50
            ):
                continue
            med = statistics.median(b[s][1] if s in b else 0.0 for s in w)
            if med < m100[d]:
                continue
            capable.append(d)
            (cond if set(w) & (UNREPAIRED | REPAIRED) else clean).append(d)
        if not capable:
            continue
        indep = "-"
        if sym in iexv:
            hits = [d for d in capable if sum(1 for s in cal[ix[d] - 62 : ix[d] + 1] if s in iexv[sym]) >= 50
                    and statistics.median(iexv[sym].get(s, 0.0) for s in cal[ix[d] - 62 : ix[d] + 1]) >= m100[d]]  # fmt: skip
            indep = (
                f"IEX-only volume reaches the 100th member at {len(hits)} of {len(capable)} capable decisions"
                if hits
                else "IEX-only volume below the 100th member at every capable decision (a lower bound: proves nothing either way)"
            )
        cls = (
            "CONFIRMED on stored data"
            if clean
            else (
                "CONDITIONAL (defect-affected or repaired windows only)" if cond else "UNRESOLVED"
            )
        )
        rows.append((sid, sym, t, len(capable), len(clean), len(cond), cls, indep))
    with open(sys.argv[1], "w") as f:
        f.write(
            "security_id\tsymbol\tour_type\tcapable_decisions\tclean_windows\tdefect_or_repaired_windows\trevised_class\tindependent_evidence\n"
        )
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")
    print(f"original list reproduced: {len(rows)} securities {dict(Counter(r[2] for r in rows))}")
    print("revised:", dict(Counter(r[6] for r in rows)))
    for r in rows:
        if not r[6].startswith("CONFIRMED") or r[7] != "-":
            print(
                f"   {r[1]:6} {r[2]:7} capable {r[3]}, clean {r[4]}, defect/repaired {r[5]}: {r[6]}; {r[7]}"
            )
    print(
        "independent volume evidence: only IEX exchange data for SPY and QQQ is stored; none for the other 45"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
