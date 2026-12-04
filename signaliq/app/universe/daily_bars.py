"""Split-adjusted daily bars from a research database, for validating a frozen strategy.

Read-only: the database is opened with ``mode=ro&immutable=1`` and nothing is written. The only
transformation is the split adjustment Strategy A was tested with: open, high, low and close
divided by the bar's ``split_factor``, volume multiplied by it. The adjustment is validated
against Alpaca's own adjusted close and against the ``split_checks`` events before any bar is
used (see research/strategy_validation/validation_protocol.md, section 4).
"""

import math
import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from itertools import pairwise
from pathlib import Path

from app.data.validation import is_trading_day, summarise_session_coverage
from app.strategies.data import DailyBar, DailyData, fingerprint_bars

CONSISTENT = "consistent"


@dataclass(frozen=True)
class Member:
    security_id: int
    symbol: str
    status: str
    last_trade_session: date
    assumed_exit_value: float | None


@dataclass(frozen=True)
class RawBar:
    session: date
    open: float
    high: float
    low: float
    close: float
    volume: int
    split_factor: float
    vendor_adjusted_close: float | None


@dataclass(frozen=True)
class SplitEvent:
    ex_date: date
    ratio: float
    verdict: str


def connect_read_only(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)


def members(conn: sqlite3.Connection, decision: date) -> list[Member]:
    rows = conn.execute(
        "select s.security_id, s.last_symbol, s.status, s.last_trade_session, s.assumed_exit_value"
        " from membership m join securities s using (security_id)"
        " where m.member = 1 and m.decision_session = ? order by s.last_symbol",
        (decision.isoformat(),),
    ).fetchall()
    found = [Member(r[0], r[1], r[2], date.fromisoformat(r[3]), r[4]) for r in rows]
    if len({m.symbol for m in found}) != len(found):
        raise ValueError(f"symbols of the {decision} members are not unique")
    return found


def security_id_of(conn: sqlite3.Connection, symbol: str) -> int:
    rows = conn.execute("select security_id from securities where last_symbol = ?", (symbol,))
    ids = [r[0] for r in rows]
    if len(ids) != 1:
        raise ValueError(f"{symbol}: {len(ids)} securities, expected 1")
    return ids[0]


def raw_bars(
    conn: sqlite3.Connection, security_ids: list[int], start: date, end: date
) -> dict[int, list[RawBar]]:
    found: dict[int, list[RawBar]] = {sid: [] for sid in security_ids}
    marks = ",".join("?" * len(security_ids))
    rows = conn.execute(
        "select security_id, session, open, high, low, close, volume, split_factor,"
        f" alpaca_adjusted_close from security_bars where security_id in ({marks})"
        " and session between ? and ? order by security_id, session",
        (*security_ids, start.isoformat(), end.isoformat()),
    )
    for sid, session, *values in rows:
        found[sid].append(RawBar(date.fromisoformat(session), *values))
    return found


def split_events(conn: sqlite3.Connection, security_ids: list[int]) -> dict[int, list[SplitEvent]]:
    found: dict[int, list[SplitEvent]] = defaultdict(list)
    marks = ",".join("?" * len(security_ids))
    rows = conn.execute(
        "select security_id, ex_date, ratio, verdict from split_checks"
        f" where security_id in ({marks})",
        security_ids,
    )
    for sid, ex_date, ratio, verdict in rows:
        found[sid].append(SplitEvent(date.fromisoformat(ex_date), ratio, verdict))
    return found


def adjust(bar: RawBar) -> DailyBar:
    f = bar.split_factor
    return DailyBar(
        bar.session,
        bar.open / f,
        bar.high / f,
        bar.low / f,
        bar.close / f,
        round(bar.volume * f),
    )


def usable(bars: list[DailyBar]) -> tuple[list[DailyBar], list[date]]:
    """The frozen selection rule of app.strategies.data.load_daily_bars, applied unchanged."""
    coverage = summarise_session_coverage(bar.session for bar in bars)
    used = (
        [b for b in bars if b.session >= coverage.gap_free_from and is_trading_day(b.session)]
        if coverage is not None
        else []
    )
    kept = {bar.session for bar in used}
    return used, [bar.session for bar in bars if bar.session not in kept]


def validate(
    sid: int,
    bars: list[RawBar],
    events: list[SplitEvent],
    rules: dict,
) -> list[str]:
    """Problems with the split adjustment of one security; empty means valid."""
    problems: list[str] = []
    exceptions = rules["exceptions"]
    if not bars:
        return problems
    if any(not (b.split_factor and b.split_factor > 0) for b in bars):
        problems.append(f"{sid}: split_factor missing or not positive")
        return problems

    # 1. Vendor cross-check: constant ratio to Alpaca's own adjusted close.
    ratios = [
        b.close / b.split_factor / b.vendor_adjusted_close for b in bars if b.vendor_adjusted_close
    ]
    if ratios and str(sid) not in exceptions["vendor_ratio"]:
        spread = max(ratios) / min(ratios) - 1.0
        if spread > rules["vendor_ratio_tolerance"]:
            problems.append(f"{sid}: adjusted close / Alpaca adjusted close varies by {spread:.4%}")

    # 2. Event cross-check: factor steps == consistent split_checks events in the bars read.
    steps = {
        cur.session: prev.split_factor / cur.split_factor
        for prev, cur in pairwise(bars)
        if prev.split_factor != cur.split_factor
    }
    first, last = bars[0].session, bars[-1].session
    in_range = [e for e in events if first < e.ex_date <= last]
    expected = {e.ex_date: e.ratio for e in in_range if e.verdict == CONSISTENT}
    tolerance = rules["event_ratio_tolerance"]
    for day, ratio in steps.items():
        want = expected.get(day)
        if want is None:
            problems.append(f"{sid}: split_factor steps on {day} with no consistent split event")
        elif abs(ratio / want - 1.0) > tolerance:
            problems.append(f"{sid}: step on {day} has ratio {ratio:g}, event says {want:g}")
    for day in expected.keys() - steps.keys():
        problems.append(f"{sid}: consistent split event on {day} has no split_factor step")

    # 3. Continuity on every event and step date.
    by_day = {b.session: i for i, b in enumerate(bars)}
    for day in sorted(steps.keys() | {e.ex_date for e in in_range}):
        i = by_day.get(day)
        if not i:
            continue
        before, now = bars[i - 1], bars[i]
        move = (now.close / now.split_factor) / (before.close / before.split_factor) - 1.0
        if (
            abs(move) >= rules["max_move_at_event"]
            and f"{sid}|{day}" not in exceptions["move_at_event"]
        ):
            problems.append(f"{sid}: adjusted close moves {move:+.1%} on {day}")
    return problems


def load(
    conn: sqlite3.Connection,
    labels: dict[int, str],
    start: date,
    end: date,
    rules: dict,
) -> tuple[DailyData, list[str]]:
    """Validated, split-adjusted, usable bars for ``labels`` (security_id -> symbol)."""
    ids = sorted(labels)
    raw = raw_bars(conn, ids, start, end)
    events = split_events(conn, ids)
    problems = [p for sid in ids for p in validate(sid, raw[sid], events.get(sid, []), rules)]
    bars: dict[str, list[DailyBar]] = {}
    excluded: dict[str, list[date]] = {}
    for sid in ids:
        bars[labels[sid]], excluded[labels[sid]] = usable([adjust(b) for b in raw[sid]])
    data = DailyData(
        bars=bars,
        excluded=excluded,
        source="alpaca",
        feed="sip",
        adjustment="split (split_factor)",
        fingerprint=fingerprint_bars(bars),
    )
    assert all(math.isfinite(b.close) for items in bars.values() for b in items)
    return data, problems
