"""Verify the Strategy A freeze record before any out-of-sample run.

Checks research/strategy_validation/strategy_a_freeze.json against independent sources:
the live code (parameters and rules version), git commit 5465885 (source files), the working
tree, the archive's SHA256SUMS and runs.json. Read-only. Exit code 0 only if every check passes.

    .venv/bin/python scripts/verify_strategy_a_freeze.py           # verify
    .venv/bin/python scripts/verify_strategy_a_freeze.py --self-test  # also run the tampers
"""

import copy
import hashlib
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "research/strategy_validation/strategy_a_freeze.json"
GIT_PREFIX = "signaliq/"  # the project sits in a subfolder of the git repository

Reader = Callable[[str], bytes]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_file(path: str) -> bytes:
    return (ROOT / path).read_bytes()


def git_show(path: str, commit: str) -> bytes:
    return subprocess.run(
        ["git", "show", f"{commit}:{GIT_PREFIX}{path}"], cwd=ROOT, capture_output=True, check=True
    ).stdout


def live_strategy() -> tuple[str, dict, str]:
    sys.path.insert(0, str(ROOT))
    from app.strategies.runner import build_strategy, parameters_hash

    strategy = build_strategy("momentum_breakout")
    parameters = strategy.parameters.to_dict()
    return strategy.version, parameters, parameters_hash(parameters)


def check(record: dict, read: Reader, show: Callable[[str, str], bytes], live: tuple) -> list[str]:
    failures: list[str] = []
    fail = failures.append
    commit, params = record["code_commit"], record["parameters"]

    # Parameters and rules version: record vs its own hash vs the live code.
    digest = sha(json.dumps(params, sort_keys=True).encode())
    if digest != record["parameters_hash"]:
        fail(f"recorded parameters hash to {digest}, not the recorded {record['parameters_hash']}")
    version, live_params, live_hash = live
    if version != record["rules_version"]:
        fail(f"live rules version {version} != recorded {record['rules_version']}")
    if live_params != params or live_hash != record["parameters_hash"]:
        fail(f"live default parameters differ from the record: {live_params}")

    # Source files: record vs commit 5465885 vs the working tree; no file added or removed.
    recorded = record["source_files_sha256_at_code_commit"]
    tree = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "app/strategies").glob("*.py"))
    if tree != sorted(recorded):
        fail(f"app/strategies files {tree} != recorded {sorted(recorded)}")
    for path, expected in recorded.items():
        try:
            at_commit = sha(show(path, commit))
        except subprocess.CalledProcessError:
            fail(f"{path}: not found at commit {commit}")
            at_commit = expected
        if at_commit != expected:
            fail(f"{path}: commit {commit} has {at_commit[:16]}, record says {expected[:16]}")
        try:
            now = sha(read(path))
        except FileNotFoundError:
            fail(f"{path}: missing from the working tree")
            continue
        if now != expected:
            fail(f"{path}: changed since {commit} ({now[:16]} != {expected[:16]})")

    # Archive: record vs SHA256SUMS vs the files themselves.
    archive = record["archive"]
    folder = archive["folder"]
    sums_bytes = read(f"{folder}/SHA256SUMS")
    if sha(sums_bytes) != archive["SHA256SUMS_sha256"]:
        fail("SHA256SUMS differs from the recorded checksum")
    sums = dict(reversed(line.split()) for line in sums_bytes.decode().splitlines() if line.strip())
    if sums != archive["files_sha256"]:
        fail("SHA256SUMS lists different files or checksums than the record")
    if len(archive["files_sha256"]) != 13:
        fail(f"record lists {len(archive['files_sha256'])} archive files, not 13")
    for name, expected in archive["files_sha256"].items():
        if sha(read(f"{folder}/{name}")) != expected:
            fail(f"archive file {name} changed")
    if sha(read(f"{folder}/README.md")) != archive["README_sha256"]:
        fail("archive README.md changed")

    # The archived runs used exactly the frozen strategy, data and results.
    backtest = record["original_backtest"]
    runs = json.loads(read(f"{folder}/runs.json"))
    expected_runs = {r["id"]: r for r in backtest["runs"]}
    if sorted(r["id"] for r in runs) != sorted(expected_runs):
        fail("runs.json holds different runs than the record")
    source = backtest["data_source"]
    for run in runs:
        want = expected_runs.get(run["id"], {})
        pairs = [
            ("strategy", record["strategy"]),
            ("strategy_version", record["rules_version"]),
            ("parameters", params),
            ("parameters_hash", record["parameters_hash"]),
            ("period_start", backtest["period_start"]),
            ("period_end", backtest["period_end"]),
            ("data_first_session", backtest["history_read_from"]),
            ("data_last_session", backtest["history_read_to"]),
            ("symbols", backtest["symbols"]),
            ("starting_equity", backtest["starting_equity"]),
            ("cost_scenario", want.get("cost_scenario")),
            ("slippage_bps", want.get("slippage_bps")),
            ("trades_total", want.get("trades_total")),
            ("result_fingerprint", want.get("result_fingerprint")),
        ] + [(key, source[key]) for key in ("source", "feed", "adjustment", "timeframe")]
        pairs += [
            ("bars_used", source["bars_used"]),
            ("data_fingerprint", source["data_fingerprint"]),
        ]
        for key, value in pairs:
            if run.get(key) != value:
                fail(f"run {run['id']}: {key} = {run.get(key)!r}, record says {value!r}")
    return failures


def self_test(record: dict, live: tuple) -> list[str]:
    """Each tamper must change something and must be caught."""
    problems: list[str] = []

    def tampered_reader(target: str) -> Reader:
        def read(path: str) -> bytes:
            data = read_file(path)
            return data + b"\n# tampered\n" if path == target else data

        return read

    def edit(change: Callable[[dict], None]) -> dict:
        copy_ = copy.deepcopy(record)
        change(copy_)
        return copy_

    first_source = next(iter(record["source_files_sha256_at_code_commit"]))
    first_archive = next(iter(record["archive"]["files_sha256"]))
    folder = record["archive"]["folder"]
    other_live = (live[0], {**live[1], "breakout_window": 56}, "0" * 64)
    cases = [
        (
            "parameter value",
            edit(lambda r: r["parameters"].update(breakout_window=56)),
            read_file,
            live,
        ),
        ("parameters hash", edit(lambda r: r.update(parameters_hash="0" * 64)), read_file, live),
        ("rules version", edit(lambda r: r.update(rules_version="1.1")), read_file, live),
        ("live code parameters", record, read_file, other_live),
        ("live code version", record, read_file, ("1.1", live[1], live[2])),
        ("code commit", edit(lambda r: r.update(code_commit="84f1347")), read_file, live),
        ("strategy source file", record, tampered_reader(first_source), live),
        ("archive file", record, tampered_reader(f"{folder}/{first_archive}"), live),
        ("SHA256SUMS", record, tampered_reader(f"{folder}/SHA256SUMS"), live),
        ("archive README", record, tampered_reader(f"{folder}/README.md"), live),
        (
            "result fingerprint",
            edit(lambda r: r["original_backtest"]["runs"][0].update(result_fingerprint="0")),
            read_file,
            live,
        ),
        (
            "data feed",
            edit(lambda r: r["original_backtest"]["data_source"].update(feed="sip")),
            read_file,
            live,
        ),
        (
            "backtest dates",
            edit(lambda r: r["original_backtest"].update(period_start="2021-05-01")),
            read_file,
            live,
        ),
        (
            "archive file list",
            edit(lambda r: r["archive"]["files_sha256"].pop(first_archive)),
            read_file,
            live,
        ),
    ]
    for name, rec, read, live_ in cases:
        if rec == record and read is read_file and live_ == live:
            problems.append(f"tamper '{name}' changed nothing")
        elif not check(rec, read, git_show, live_):
            problems.append(f"tamper '{name}' was not caught")
    return problems


def main() -> int:
    record = json.loads(RECORD.read_text())
    live = live_strategy()
    failures = check(record, read_file, git_show, live)
    for line in failures:
        print("FAIL", line)
    print(
        f"freeze record: {'PASS' if not failures else 'FAIL'} "
        f"(Strategy A {record['rules_version']}, parameters {record['parameters_hash'][:16]}, "
        f"code {record['code_commit']})"
    )
    if "--self-test" in sys.argv:
        problems = self_test(record, live)
        for line in problems:
            print("SELF-TEST FAIL", line)
        print(f"self-test: {'PASS' if not problems else 'FAIL'} (14 tampers)")
        failures += problems
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
