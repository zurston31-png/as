#!/usr/bin/env python3
"""Run the registered Strategy A validation: tests T1 and T2.

Follows research/strategy_validation/validation_protocol.md exactly. Before anything runs it
checks the protocol registration, the Strategy A freeze, a clean git tree, the dataset checksums
and the split adjustment; any failure stops the run. Databases are opened read-only.

    .venv/bin/python scripts/run_strategy_a_validation.py --validate-only   # checks only
    .venv/bin/python scripts/run_strategy_a_validation.py                   # checks, then runs

Writes research/strategy_validation/results/<stamp>/ (report.md, run_log.json: metrics and
fingerprints, no market data) and data/strategy_validation/<stamp>/ (trades, signals and equity
CSVs; gitignored).
"""

import argparse
import csv
import hashlib
import json
import math
import platform
import sqlite3
import statistics
import subprocess
import sys
from dataclasses import asdict
from datetime import UTC, date, datetime
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.strategies.assumptions import buy_fill, sell_fill
from app.strategies.audit import (
    SESSIONS_PER_YEAR,
    EquityView,
    TradeView,
    concentration,
    drawdown,
    risk_adjusted,
    symbol_breakdown,
    trade_statistics,
)
from app.strategies.runner import build_strategy, parameters_hash
from app.strategies.simulator import REASON_NO_FREE_SLOT, simulate
from app.universe import daily_bars

SV = ROOT / "research/strategy_validation"
PROTOCOL = SV / "validation_protocol.json"
REGISTRATION = SV / "protocol_registration.txt"
CLEAN_PATHS = ["app", "scripts", "tests", "research/strategy_validation"]


class Stop(RuntimeError):
    """A pre-run check failed; nothing was simulated."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1 << 22):
            digest.update(chunk)
    return digest.hexdigest()


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout


def environment() -> dict:
    packages = {d.metadata["Name"]: d.version for d in metadata.distributions()}
    return {
        "python": sys.version,
        "platform": platform.platform(),
        "sqlite": sqlite3.sqlite_version,
        "packages": dict(sorted(packages.items(), key=lambda kv: kv[0].lower())),
    }


def pre_run_checks(protocol: dict) -> dict:
    """Registration, freeze, clean tree and dataset checksums. Raises Stop on any failure."""
    for line in REGISTRATION.read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            expected, path = line.split(maxsplit=1)
            if sha256_file(ROOT / path) != expected:
                raise Stop(f"{path} changed since registration")
    verifier = subprocess.run(
        [sys.executable, "scripts/verify_strategy_a_freeze.py", "--self-test"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if verifier.returncode:
        raise Stop(f"freeze verification failed:\n{verifier.stdout}{verifier.stderr}")
    dirty = git("status", "--porcelain", "--", *CLEAN_PATHS).strip()
    if dirty:
        raise Stop(f"uncommitted changes; commit before running:\n{dirty}")
    checksums = {}
    for name, dataset in protocol["datasets"].items():
        actual = sha256_file(ROOT / dataset["path"])
        if actual != dataset["sha256"]:
            raise Stop(f"{name} dataset checksum {actual} != registered {dataset['sha256']}")
        checksums[name] = actual
    return {
        "registration": "verified",
        "freeze_verifier": verifier.stdout.strip().splitlines(),
        "git_commit": git("rev-parse", "HEAD").strip(),
        "dataset_sha256": checksums,
    }


# ----------------------------------------------------------------------------- metrics


def curve_metrics(start_equity: float, curve: list[EquityView], invested: list[float]) -> dict:
    first, last = curve[0].session, curve[-1].session
    annual, volatility, sharpe = risk_adjusted(start_equity, curve, first, last)
    previous = [start_equity] + [p.equity for p in curve[:-1]]
    returns = [p.equity / b - 1.0 for p, b in zip(curve, previous, strict=True)]
    downside = math.sqrt(statistics.fmean(min(r, 0.0) ** 2 for r in returns))
    sortino = (
        statistics.fmean(returns) / downside * math.sqrt(SESSIONS_PER_YEAR) if downside else None
    )
    dd = drawdown(start_equity, curve)
    return {
        "first_session": first.isoformat(),
        "last_session": last.isoformat(),
        "sessions": len(curve),
        "total_return": curve[-1].equity / start_equity - 1.0,
        "annualised_return": annual,
        "annualised_volatility": volatility,
        "sharpe": sharpe,
        "sortino": sortino,
        "max_drawdown": dd.max_drawdown,
        "max_drawdown_peak": dd.peak_session.isoformat() if dd.peak_session else None,
        "max_drawdown_trough": dd.trough_session.isoformat() if dd.trough_session else None,
        "time_with_a_position": statistics.fmean(1.0 if p.open_positions else 0.0 for p in curve),
        "average_fraction_invested": statistics.fmean(invested),
    }


def buy_and_hold(bars: dict, sessions: list[date], equity: float, slippage_bps: float) -> dict:
    """Equal amounts bought at each symbol's first open in the window, held to the end."""
    windows = {
        s: [b for b in items if sessions[0] <= b.session <= sessions[-1]]
        for s, items in bars.items()
    }
    windows = {s: w for s, w in windows.items() if w}
    allocation = equity / len(windows)
    shares = {s: allocation / w[0].open for s, w in windows.items()}
    close_on = {s: {b.session: b.close for b in w} for s, w in windows.items()}
    starts = {s: w[0].session for s, w in windows.items()}
    last_close: dict[str, float] = {}
    curve, invested = [], []
    for day in sessions:
        for s in windows:
            if day in close_on[s]:
                last_close[s] = close_on[s][day]
        held = math.fsum(shares[s] * last_close[s] for s in last_close)
        idle = allocation * sum(1 for s in windows if starts[s] > day)
        curve.append(EquityView(day, held + idle, len(last_close)))
        invested.append(held / (held + idle))
    after_costs = math.fsum(
        allocation * sell_fill(w[-1].close, slippage_bps) / buy_fill(w[0].open, slippage_bps)
        for w in windows.values()
    )
    metrics = curve_metrics(equity, curve, invested)
    metrics["total_return_after_costs"] = after_costs / equity - 1.0
    metrics["symbols"] = len(windows)
    return metrics


def trade_views(result) -> list[TradeView]:
    return [
        TradeView(
            i + 1,
            t.symbol,
            t.entry_session,
            t.exit_session,
            t.shares,
            t.entry_price,
            t.exit_price,
            t.exit_reason,
            t.sessions_held,
            t.gross_pnl,
            t.slippage_cost,
            t.net_pnl,
            t.risk_amount,
            t.r_multiple,
        )
        for i, t in enumerate(result.trades)
    ]


def strategy_metrics(result, symbols: list[str]) -> dict:
    views = trade_views(result)
    stats = trade_statistics(views)
    rows = symbol_breakdown(views, result.starting_equity, symbols)
    conc = concentration(views, rows)
    curve = [EquityView(p.session, p.equity, p.open_positions) for p in result.equity]
    invested = [p.positions_value / p.equity for p in result.equity]
    metrics = curve_metrics(result.starting_equity, curve, invested)
    metrics.update(
        net_profit=result.ending_equity - result.starting_equity,
        trades=stats.trades,
        win_rate=stats.win_rate,
        profit_factor=stats.profit_factor,
        expectancy_r=stats.expectancy_r,
        exits_by_reason=stats.exits_by_reason,
        best_symbol=conc.best_symbol,
        best_symbol_share_of_net_profit=conc.best_symbol_share_of_net_profit,
        top_five_trades_share_of_net_profit=conc.top_five_trades_share_of_net_profit,
        symbols_traded=sum(1 for r in rows if r.trades),
        per_symbol=[
            {"symbol": r.symbol, "trades": r.trades, "net_profit": r.net_profit}
            for r in rows
            if r.trades
        ],
        signals=len(result.signals),
        signals_skipped_no_free_slot=sum(
            1 for s in result.signals if s.reason == REASON_NO_FREE_SLOT
        ),
        result_fingerprint=result.fingerprint(),
    )
    return metrics


def delisting_report(result, data, members: dict, sessions: list[date]) -> list[dict]:
    affected = []
    for t in result.trades:
        member = members.get(t.symbol)
        last_bar = data.bars[t.symbol][-1].session if data.bars.get(t.symbol) else None
        if (
            member is None
            or member.status != "ended"
            or last_bar is None
            or t.exit_session <= last_bar
        ):
            continue
        tied = [d for d in sessions if last_bar < d <= t.exit_session]
        value = member.assumed_exit_value
        affected.append(
            {
                "symbol": t.symbol,
                "last_trading_session": last_bar.isoformat(),
                "exit_session": t.exit_session.isoformat(),
                "sessions_capital_tied_up": len(tied),
                "capital_tied_up": t.shares * t.exit_reference_price,
                "net_pnl": t.net_pnl,
                "signals_skipped_no_free_slot_meanwhile": sum(
                    1
                    for s in result.signals
                    if s.reason == REASON_NO_FREE_SLOT
                    and last_bar <= s.signal_session < t.exit_session
                ),
                "indication_only_difference_at_recorded_exit_value": (
                    t.shares * (value - t.exit_reference_price) if value is not None else None
                ),
            }
        )
    return affected


def evaluate_gates(by_scenario: dict, gates: dict) -> dict:
    base = by_scenario[gates["trade_count_scenario"]]
    risk = by_scenario[gates["drawdown_and_concentration_scenario"]]
    share = risk["best_symbol_share_of_net_profit"]
    checks = {
        "closed_trades": {"value": base["trades"], "passed": base["trades"] >= gates["min_trades"]},
        **{
            f"net_profit_positive_{name}": {
                "value": by_scenario[name]["net_profit"],
                "passed": by_scenario[name]["net_profit"] > 0,
            }
            for name in gates["net_profit_positive_in"]
        },
        "max_drawdown": {
            "value": risk["max_drawdown"],
            "passed": risk["max_drawdown"] <= gates["max_drawdown"],
        },
        "single_stock_share": {
            "value": share,
            # No net profit means no share to measure; the net-profit gate already fails.
            "passed": share is not None and share <= gates["max_single_stock_share_of_net_profit"],
        },
    }
    if not checks["closed_trades"]["passed"]:
        outcome = "INSUFFICIENT EVIDENCE"
    elif all(c["passed"] for c in checks.values()):
        outcome = "PASS"
    else:
        outcome = "FAIL"
    return {"outcome": outcome, "checks": checks}


# ----------------------------------------------------------------------------- running


def write_csvs(folder: Path, stem: str, result) -> None:
    for name, rows in (
        ("trades", result.trades),
        ("signals", result.signals),
        ("equity", result.equity),
    ):
        dicts = [asdict(r) for r in rows]
        with (folder / f"{stem}_{name}.csv").open("w", newline="") as handle:
            if dicts:
                writer = csv.DictWriter(handle, fieldnames=list(dicts[0]))
                writer.writeheader()
                writer.writerows(
                    {
                        k: json.dumps(v, sort_keys=True) if isinstance(v, dict) else v
                        for k, v in d.items()
                    }
                    for d in dicts
                )


def run_test(
    name: str, test: dict, protocol: dict, conns: dict, strategy, out: Path | None
) -> dict:
    rules = protocol["split_validation"]
    decision, start = date.fromisoformat(test["decision"]), date.fromisoformat(test["period_start"])
    history_from, end = (
        date.fromisoformat(test["history_from"]),
        date.fromisoformat(test["period_end"]),
    )
    found = daily_bars.members(conns[protocol["members_from"]], decision)
    members = {m.symbol: m for m in found}
    benchmark = protocol["benchmark_symbol"]
    labels = {m.security_id: m.symbol for m in found}
    labels[daily_bars.security_id_of(conns["primary"], benchmark)] = benchmark

    loaded, validation = {}, {}
    windows = {"full": end}
    if "untouched_period_end" in test:
        windows["untouched"] = date.fromisoformat(test["untouched_period_end"])
    for dataset, conn in conns.items():
        for window, window_end in windows.items():
            data, problems = daily_bars.load(conn, labels, history_from, window_end, rules)
            if problems:
                raise Stop(f"{name} {dataset} split validation failed: {problems}")
            loaded[dataset, window] = data
            validation[f"{dataset}/{window}"] = {
                "securities": len(labels),
                "bars": data.bar_count,
                "data_fingerprint": data.fingerprint,
                "excluded_bars": {s: len(v) for s, v in data.excluded.items() if v},
                "first_usable_after_period_start": sorted(
                    s for s, b in data.bars.items() if not b or b[0].session > start
                ),
            }
    report = {
        "test": name,
        "kind": test["kind"],
        "decision": test["decision"],
        "members": len(found),
        "split_validation": validation,
        "runs": {},
    }
    if out is None:
        return report

    all_symbols = sorted(members)
    without = [s for s in all_symbols if s not in protocol["original_symbols"]]
    runs = {
        "primary": ("primary", "full", all_symbols),
        "without_original_8": ("primary", "full", without),
    }
    if "untouched" in windows:
        runs["untouched_window"] = ("primary", "untouched", all_symbols)
    runs["stage_1_1_sensitivity"] = ("sensitivity", "full", all_symbols)

    for run_name, (dataset, window, symbols) in runs.items():
        data = loaded[dataset, window]
        bars = {s: data.bars[s] for s in symbols}
        entry = {
            "dataset": dataset,
            "window": window,
            "symbols": len(symbols),
            "data_fingerprint": data.fingerprint,
            "scenarios": {},
        }
        for scenario, slippage in protocol["cost_scenarios"].items():
            result = simulate(
                strategy,
                bars,
                period_start=start,
                period_end=windows[window],
                starting_equity=protocol["starting_equity"],
                slippage_bps=slippage,
            )
            entry["scenarios"][scenario] = strategy_metrics(result, symbols)
            write_csvs(out, f"{name}_{run_name}_{scenario}", result)
            if scenario == "base":
                sessions = [p.session for p in result.equity]
                entry["delisting"] = delisting_report(result, data, members, sessions)
                entry["rtx_trades"] = [
                    {
                        "entry": t.entry_session.isoformat(),
                        "exit": t.exit_session.isoformat(),
                        "net_pnl": t.net_pnl,
                    }
                    for t in result.trades
                    if t.symbol == "RTX"
                ]
                base_slippage = slippage
                entry["benchmarks"] = {
                    "equal_weight_same_members": buy_and_hold(
                        bars, sessions, protocol["starting_equity"], base_slippage
                    ),
                    benchmark: buy_and_hold(
                        {benchmark: data.bars[benchmark]},
                        sessions,
                        protocol["starting_equity"],
                        base_slippage,
                    ),
                }
        if run_name == "primary":
            entry["gates"] = evaluate_gates(entry["scenarios"], protocol["gates"])
            # Reproducibility: reload the data and rerun the base scenario from scratch.
            again, _ = daily_bars.load(conns[dataset], labels, history_from, windows[window], rules)
            repeat = simulate(
                strategy,
                {s: again.bars[s] for s in symbols},
                period_start=start,
                period_end=windows[window],
                starting_equity=protocol["starting_equity"],
                slippage_bps=protocol["cost_scenarios"]["base"],
            )
            entry["reproduced"] = (
                repeat.fingerprint() == entry["scenarios"]["base"]["result_fingerprint"]
            )
        report["runs"][run_name] = entry
    report["outcome"] = report["runs"]["primary"]["gates"]["outcome"]
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--validate-only", action="store_true", help="checks only, no simulation")
    args = parser.parse_args()
    protocol = json.loads(PROTOCOL.read_text())
    started = datetime.now(UTC)
    try:
        checks = pre_run_checks(protocol)
        freeze = json.loads((ROOT / protocol["freeze_record"]).read_text())
        strategy = build_strategy("momentum_breakout")
        frozen = parameters_hash(strategy.parameters.to_dict())
        if (strategy.version, frozen) != (freeze["rules_version"], freeze["parameters_hash"]):
            raise Stop("strategy does not match the freeze record")
        conns = {
            n: daily_bars.connect_read_only(ROOT / d["path"])
            for n, d in protocol["datasets"].items()
        }
        stamp = started.strftime("%Y%m%dT%H%M%SZ")
        out = None if args.validate_only else ROOT / "data/strategy_validation" / stamp
        if out:
            out.mkdir(parents=True)
        tests = {
            n: run_test(n, t, protocol, conns, strategy, out) for n, t in protocol["tests"].items()
        }
    except Stop as exc:
        print(f"STOPPED: {exc}")
        return 1
    log = {
        "protocol_version": protocol["version"],
        "started_utc": started.isoformat(),
        "finished_utc": datetime.now(UTC).isoformat(),
        "mode": "validate-only" if args.validate_only else "run",
        "checks": checks,
        "strategy": {"name": strategy.name, "version": strategy.version, "parameters_hash": frozen},
        "environment": environment(),
        "tests": tests,
    }
    if args.validate_only:
        print(json.dumps({k: log[k] for k in ("checks", "tests")}, indent=1))
        return 0
    results = SV / "results" / stamp
    results.mkdir(parents=True)
    (results / "run_log.json").write_text(json.dumps(log, indent=1, default=str) + "\n")
    (out / "run_log.json").write_text(json.dumps(log, indent=1, default=str) + "\n")
    for name, test in tests.items():
        print(f"{name}: {test['outcome']} (reproduced: {test['runs']['primary']['reproduced']})")
    print(f"log: {results / 'run_log.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
