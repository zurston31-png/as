"""Membership decisions labelled uncertain (reviewed label file), for every report that shows
membership. A label is shown only while it matches the data it is printed with; otherwise the
report says the uncertainty must be recomputed, and a missing file says the uncertainty is unknown.
"""

import csv
from pathlib import Path

UNCERTAIN = (
    Path(__file__).resolve().parents[2]
    / "research"
    / "results"
    / "phase1g"
    / "uncertain_decisions.tsv"
)
#: The 100th member's median at every decision; run with the report's own database handle.
HUNDREDTH_SQL = (
    "select decision_session, min(median_dollar_volume) from membership "
    "where member = 1 group by decision_session"
)


def load_labels(path: Path = UNCERTAIN) -> list[dict] | None:
    if not path.exists():
        return None
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def lines(stored: dict[str, float], rows: list[dict] | None) -> list[str]:
    """Report lines for the labelled decisions, given each decision's stored 100th-member median."""
    if rows is None:
        return [f"  Uncertain decisions: label file {UNCERTAIN.name} missing; uncertainty unknown"]
    out = [
        "  Uncertain decisions (bars of 2021-10-25 / 2022-03-08 that lost trades; stored "
        f"membership kept, no replacement chosen; {UNCERTAIN.name}): "
        f"{len({r['decision'] for r in rows})}"
    ]
    for r in rows:
        here = stored.get(r["decision"])
        if here is None:
            continue
        if f"{here:,.0f}" != r["stored_100th_median"]:
            out.append(
                f"    {r['decision']}: LABEL DOES NOT MATCH THIS RUN (100th member median "
                f"{here:,.0f} here, {r['stored_100th_median']} in the label file): recompute it"
            )
            continue
        out.append(
            f"    {r['decision']}: UNCERTAIN. 100th member {r['stored_100th_member']} kept; "
            f"{r['possible_entrant']} enters if its {r['unrepaired_session']} dollar volume was "
            f"above {r['entrant_dollar_volume_needed_above']} "
            f"(stored {r['entrant_dollar_volume_stored']}; {r['found_by']})"
        )
    return out


def report_lines(hundredth_rows) -> list[str]:
    """``hundredth_rows``: the result of HUNDREDTH_SQL on the report's database."""
    return lines({str(d)[:10]: v for d, v in hundredth_rows}, load_labels())
