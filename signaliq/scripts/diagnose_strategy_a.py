#!/usr/bin/env python3
"""Read-only diagnostics of Strategy A validation run 20261204T122726Z (approved 2026-12-05).

Never replaces the registered result. Re-simulates the frozen strategy exactly as in the run (and
checks every fingerprint against the run log), then measures:

1. how much of the profit depends on the best trades;
2. the original 8 hand-picked stocks against the other 92;
3. TWTR delisting sensitivity (SEPARATELY LABELLED): a copy of the frozen simulator with one
   added rule, built by patching its source at one anchor, so the change is exactly that rule;
4. what dividend data exists (accounting check only; nothing is added to either side);
5. results by market regime (SPY above or below its 200-session average) and by calendar year,
   against SPY, the equal-weight basket, and both held at Strategy A's own invested fraction.

    .venv/bin/python scripts/diagnose_strategy_a.py

Writes research/strategy_validation/diagnostics/2026-12-05/diagnostics.json.
"""

import importlib.util
import inspect
import json
import math
import sys
from datetime import date
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.strategies import simulator
from app.strategies.indicators import sma
from app.universe import daily_bars

_spec = importlib.util.spec_from_file_location(
    "harness", ROOT / "scripts/run_strategy_a_validation.py"
)
harness = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(harness)

RUN = "20261204T122726Z"
SV = ROOT / "research/strategy_validation"
OUT = SV / "diagnostics/2026-12-05"

ANCHOR = "        # The period ends here: nothing is carried out of it.\n"
DELISTING_RULE = """\
        # SENSITIVITY ONLY (not Strategy A): sell a stock at the close of its last trading session.
        if not is_last:
            for symbol in sorted(positions):
                bar = bar_on[symbol].get(session)
                if bar is not None and DELISTING_SESSIONS.get(symbol) == session:
                    close_position(positions[symbol], session, number, bar.close, "delisted")
"""


def delisting_simulator(delisting_sessions: dict[str, date]):
    """The frozen simulate() with DELISTING_RULE inserted once, before the period-end exits."""
    source = inspect.getsource(simulator.simulate)
    assert source.count(ANCHOR) == 1, "anchor not found exactly once in the frozen simulator"
    namespace = dict(vars(simulator), DELISTING_SESSIONS=delisting_sessions)
    exec(
        compile(source.replace(ANCHOR, DELISTING_RULE + ANCHOR), "<sensitivity>", "exec"), namespace
    )
    return namespace["simulate"]


def outlier_profile(trades) -> dict:
    pnl = sorted((t.net_pnl for t in trades), reverse=True)
    total = math.fsum(pnl)
    r = sorted(t.r_multiple for t in trades)
    losers = -math.fsum(p for p in pnl if p < 0)
    return {
        "trades": len(pnl),
        "net_profit": total,
        "net_without_best": {k: total - math.fsum(pnl[:k]) for k in (1, 3, 5, 10)},
        "profit_factor_without_best_5": (
            math.fsum(p for p in pnl[5:] if p > 0) / losers if losers else None
        ),
        "median_trade": pnl[len(pnl) // 2] if pnl else None,
        "median_r": r[len(r) // 2] if r else None,
        "trades_at_or_above_3r": sum(1 for x in r if x >= 3),
        "trades_at_or_below_minus_1r": sum(1 for x in r if x <= -1),
        "best_trades_needed_for_all_profit": next(
            (k for k in range(1, len(pnl) + 1) if math.fsum(pnl[:k]) >= total), None
        ),
    }


def group_profile(trades, symbols: set[str]) -> dict:
    items = [t for t in trades if t.symbol in symbols]
    net = math.fsum(t.net_pnl for t in items)
    return {
        "trades": len(items),
        "net_profit": net,
        "win_rate": sum(1 for t in items if t.net_pnl > 0) / len(items) if items else None,
        "mean_r": math.fsum(t.r_multiple for t in items) / len(items) if items else None,
    }


def compound(returns: list[float]) -> float:
    return math.prod(1.0 + r for r in returns) - 1.0


def equal_weight_values(bars: dict, sessions: list[date], equity: float) -> dict[date, float]:
    """Daily value of the harness's equal-weight benchmark (same construction, no costs)."""
    windows = {
        s: [b for b in items if sessions[0] <= b.session <= sessions[-1]]
        for s, items in bars.items()
    }
    windows = {s: w for s, w in windows.items() if w}
    allocation = equity / len(windows)
    close_on = {s: {b.session: b.close for b in w} for s, w in windows.items()}
    last: dict[str, float] = {}
    values = {}
    for day in sessions:
        for s in windows:
            if day in close_on[s]:
                last[s] = close_on[s][day]
        held = math.fsum(allocation / windows[s][0].open * last[s] for s in last)
        values[day] = held + allocation * sum(1 for w in windows.values() if w[0].session > day)
    return values


def regimes(result, spy: list, ew: dict[date, float]) -> dict:
    """Daily returns grouped by the SPY regime known at the previous close, and by year.

    "Exposure-matched" benchmarks hold SPY (or the equal-weight basket) at Strategy A's own
    invested fraction from the previous close, the rest in cash: the return of the same exposure
    without Strategy A's stock selection.
    """
    closes = [b.close for b in spy]
    average = dict(zip((b.session for b in spy), sma(closes, 200), strict=True))
    spy_close = {b.session: b.close for b in spy}
    names = (
        "strategy",
        "spy",
        "equal_weight",
        "spy_exposure_matched",
        "equal_weight_exposure_matched",
    )
    groups: dict[str, dict[str, list[float]]] = {}
    for before, now in pairwise(result.equity):
        trend = average.get(before.session)
        regime = (
            "unknown" if trend is None else ("up" if spy_close[before.session] > trend else "down")
        )
        invested = before.positions_value / before.equity
        spy_r = spy_close[now.session] / spy_close[before.session] - 1.0
        ew_r = ew[now.session] / ew[before.session] - 1.0
        daily = (now.equity / before.equity - 1.0, spy_r, ew_r, invested * spy_r, invested * ew_r)
        for key in (f"spy_{regime}", f"year_{now.session.year}", "whole_period"):
            group = groups.setdefault(key, {name: [] for name in (*names, "invested")})
            for name, value in zip(names, daily, strict=True):
                group[name].append(value)
            group["invested"].append(invested)
    return {
        key: {
            "sessions": len(g["strategy"]),
            **{f"{name}_return": compound(g[name]) for name in names},
            "average_invested": sum(g["invested"]) / len(g["invested"]),
        }
        for key, g in sorted(groups.items())
    }


def dividend_data(conn) -> dict:
    types = [r[0] for r in conn.execute("select distinct action_type from corporate_actions")]
    # AAPL went ex-dividend on 2023-08-11; a dividend-adjusted series would change before it.
    aapl = conn.execute(
        "select count(*), sum(close = alpaca_adjusted_close) from security_bars"
        " where symbol = 'AAPL' and session between '2023-08-01' and '2023-08-10'"
    ).fetchone()
    return {
        "corporate_action_types": sorted(types),
        "cash_dividends_stored": any("dividend" in t for t in types),
        "aapl_bars_before_ex_dividend_equal_to_alpaca_adjusted_close": f"{aapl[1]} of {aapl[0]}",
    }


def main() -> int:
    protocol = json.loads(harness.PROTOCOL.read_text())
    log = json.loads((SV / "results" / RUN / "run_log.json").read_text())
    checks = harness.pre_run_checks(protocol)
    strategy = harness.build_strategy("momentum_breakout")
    conn = daily_bars.connect_read_only(ROOT / protocol["datasets"]["primary"]["path"])
    rules, equity = protocol["split_validation"], protocol["starting_equity"]
    report = {"run": RUN, "checks": checks, "dividends": dividend_data(conn), "tests": {}}

    for name, test in protocol["tests"].items():
        start, end = (
            date.fromisoformat(test["period_start"]),
            date.fromisoformat(test["period_end"]),
        )
        found = daily_bars.members(conn, date.fromisoformat(test["decision"]))
        labels = {m.security_id: m.symbol for m in found}
        labels[daily_bars.security_id_of(conn, "SPY")] = "SPY"
        data, problems = daily_bars.load(
            conn, labels, date.fromisoformat(test["history_from"]), end, rules
        )
        logged = log["tests"][name]["runs"]
        assert not problems, problems
        assert data.fingerprint == logged["primary"]["data_fingerprint"]

        everyone = sorted(m.symbol for m in found)
        original = set(protocol["original_symbols"])
        universes = {
            "primary": everyone,
            "without_original_8": [s for s in everyone if s not in original],
        }
        delisted = {
            m.symbol: data.bars[m.symbol][-1].session
            for m in found
            if m.status == "ended" and data.bars[m.symbol] and data.bars[m.symbol][-1].session < end
        }
        patched, identity = delisting_simulator(delisted), delisting_simulator({})
        out = {"delisting_sessions": {s: d.isoformat() for s, d in delisted.items()}}
        for run_name, symbols in universes.items():
            bars = {s: data.bars[s] for s in symbols}
            frozen, sensitivity = {}, {}
            for scenario, slippage in protocol["cost_scenarios"].items():
                args = {
                    "period_start": start,
                    "period_end": end,
                    "starting_equity": equity,
                    "slippage_bps": slippage,
                }
                result = simulator.simulate(strategy, bars, **args)
                expected = logged[run_name]["scenarios"][scenario]["result_fingerprint"]
                assert result.fingerprint() == expected, (
                    f"{name} {run_name} {scenario} differs from the run"
                )
                assert identity(strategy, bars, **args).fingerprint() == expected, (
                    "patch changed more"
                )
                frozen[scenario] = result
                sensitivity[scenario] = harness.strategy_metrics(
                    patched(strategy, bars, **args), symbols
                )
            base = frozen["base"].trades
            out[run_name] = {
                "outliers": outlier_profile(base),
                "delisting_sensitivity": {
                    "label": "SENSITIVITY ONLY: delisted stocks sold at their last close;"
                    " not Strategy A's result",
                    "scenarios": sensitivity,
                    "gates": harness.evaluate_gates(sensitivity, protocol["gates"]),
                },
            }
            if run_name == "primary":
                out[run_name]["original_8"] = group_profile(base, original)
                out[run_name]["other_92"] = group_profile(base, set(everyone) - original)
            # Regimes for both universes; the equal-weight basket is the run's own stocks.
            sessions = [p.session for p in frozen["base"].equity]
            ew = equal_weight_values(bars, sessions, equity)
            check = harness.buy_and_hold(bars, sessions, equity, 0.0)["total_return"]
            assert abs(ew[sessions[-1]] / equity - 1.0 - check) < 1e-9, "equal weight differs"
            out[run_name]["regimes"] = regimes(frozen["base"], data.bars["SPY"], ew)
        report["tests"][name] = out

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "diagnostics.json").write_text(json.dumps(report, indent=1, default=str) + "\n")
    print(f"written: {OUT / 'diagnostics.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
