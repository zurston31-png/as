#!/usr/bin/env python3
# ruff: noqa: E501
"""Phase 1j: strict completeness recheck of all 59 decisions (stored data only, read-only).

Strict median bound (replaces the 2 x mean bound for this recheck). A 63-session median of at
least T needs at least 32 sessions with close x volume >= T. In calendar month k the window holds
w_k sessions, and the dollar volume of those sessions is at most S_k = monthly high x monthly
volume. So month k holds at most min(w_k, floor(S_k / T)) such sessions, and the median can reach
the N-th member's value T only if those caps add up to 32 or more.

Allowance for a defective day: S_k is raised by A average days of month k (S_k x A / n_k, n_k =
sessions in month k), for the defect months 2021-04, 2021-10 and 2022-03 ("known"), or for every
month in the window ("any": one undetected lost day in every month, which is stricter than one).

Eligibility tests, strict on stored monthly bars:
- price: every decision is the last session of its month, and Alpaca's monthly close equals the
  last daily close (57,837 of 57,837 ticker-months, Phase 1i). A monthly close below $5 means no
  close of at least $5 on the decision day;
- history: 126 real sessions need at least 126 sessions in calendar months with a trade, counting
  months of every earlier ticker of the same security (renames in Alpaca's stored corporate-action
  pool), since history follows the security.
No ticker is excluded for its type: tickers without daily data have no stored type evidence.

    python research/results/phase1j/scripts/completeness_recheck.py DB
"""

import contextlib
import json
import math
import sqlite3
import sys
import zlib
from collections import defaultdict
from datetime import date

WINDOW, NEED, MIN_PRICE, MIN_HISTORY = 63, 32, 5.0, 126
DEFECT_MONTHS = {
    date(2021, 4, 1): "2021-04-19",
    date(2021, 10, 1): "2021-10-25",
    date(2022, 3, 1): "2022-03-08",
}
ALLOWANCES = [9, 10, 12, 15]
MAX_A = 30.0
THIN = {"2020-01-31": "VRSN", "2022-02-28": "CFLT"}


def month_of(d: date) -> date:
    return date(d.year, d.month, 1)


class Data:
    def __init__(self, path: str):
        db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        self.monthly = defaultdict(dict)
        for sym, m, high, close, vol, trades in db.execute(
            "select symbol, month, high, close, volume, trade_count from monthly_bars"
        ):
            self.monthly[sym][date.fromisoformat(str(m)[:10])] = (high, close, vol, trades or 0)
        self.cal = [
            date.fromisoformat(s)
            for (s,) in db.execute("select distinct session from security_bars order by 1")
        ]
        self.ix = {c: i for i, c in enumerate(self.cal)}
        self.n = defaultdict(int)
        for c in self.cal:
            self.n[month_of(c)] += 1
        self.thr = {
            date.fromisoformat(str(d)[:10]): v
            for d, v in db.execute(
                "select decision_session, min(median_dollar_volume) from membership where member group by decision_session"
            )
        }
        self.left = [
            s
            for (s,) in db.execute("select symbol from candidates where selection = 'not_selected'")
        ]
        self.renamed_from = defaultdict(list)  # new symbol -> [(old symbol, date)]
        for (resp,) in db.execute(
            "select response from external_responses where source = 'alpaca_pool'"
        ):
            body = resp if isinstance(resp, bytes) else resp.encode()
            with contextlib.suppress(zlib.error):
                body = zlib.decompress(body)
            for a in json.loads(body):
                if (
                    a.get("action_type") == "name_change"
                    and a.get("old_symbol")
                    and a.get("new_symbol")
                ):
                    self.renamed_from[a["new_symbol"]].append(
                        (a["old_symbol"], a.get("process_date") or a.get("ex_date"))
                    )

    def window(self, d: date) -> dict[date, int]:
        w = defaultdict(int)
        for c in self.cal[self.ix[d] - WINDOW + 1 : self.ix[d] + 1]:
            w[month_of(c)] += 1
        return dict(w)

    def history_cap(self, sym: str, m0: date, seen=None) -> int:
        seen = seen or set()
        months = {
            x for x, v in self.monthly.get(sym, {}).items() if x <= m0 and v[2] > 0 and v[3] > 0
        }
        for old, _ in self.renamed_from.get(sym, []):
            if old not in seen:
                seen.add(old)
                months |= {
                    x
                    for x, v in self.monthly.get(old, {}).items()
                    if x <= m0 and v[2] > 0 and v[3] > 0
                }
        return sum(self.n[x] for x in months)

    def count(self, sym: str, w: dict[date, int], t: float, a_known: float, a_any: float) -> int:
        bars, total = self.monthly.get(sym, {}), 0
        for x, wk in w.items():
            b = bars.get(x)
            if b is None or b[2] <= 0:
                continue
            a = max(a_any, a_known if x in DEFECT_MONTHS else 0.0)
            s = b[0] * b[2] * (1 + a / self.n[x])
            total += min(wk, math.floor(s / t + 1e-12))
        return total

    def eligibility(self, sym: str, d: date) -> str | None:
        m0 = month_of(d)
        now = self.monthly.get(sym, {}).get(m0)
        if now is None or now[2] <= 0:
            return "no trade in the decision month"
        if now[1] < MIN_PRICE:
            return f"close {now[1]:.2f} < $5"
        cap = self.history_cap(sym, m0)
        if cap < MIN_HISTORY:
            return f"at most {cap} sessions of history"
        return None

    def breakpoint(self, sym: str, d: date, w: dict[date, int], kind: str) -> float:
        """Smallest allowance (up to MAX_A) at which the ticker reaches; inf if none."""
        t = self.thr[d]
        f = (
            (lambda a: self.count(sym, w, t, a, 0.0))
            if kind == "known"
            else (lambda a: self.count(sym, w, t, 0.0, a))
        )
        if f(MAX_A) < NEED:
            return math.inf
        lo, hi = 0.0, MAX_A
        if f(0.0) >= NEED:
            return 0.0
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if f(mid) >= NEED else (mid, hi)
        return hi


def main() -> int:
    data = Data(sys.argv[1])
    out = print
    out(
        f"Strict completeness recheck of {sys.argv[1]}: {len(data.left)} tickers without daily data, {len(data.thr)} decisions"
    )
    out(
        f"renames in the stored corporate-action pool: {sum(map(len, data.renamed_from.values()))}\n"
    )

    # Per decision, every eligible-or-unknown ticker's breakpoints (known-defect and any-month allowances).
    rows = {}
    for d in sorted(data.thr):
        w = data.window(d)
        dm = [x for x in w if x in DEFECT_MONTHS]
        t = data.thr[d]
        reach0, known, anym = [], [], []
        for sym in data.left:
            bars = data.monthly.get(sym, {})
            hv = sum(
                bars[x][0] * bars[x][2] * (1 + MAX_A / data.n[x])
                for x in w
                if x in bars and bars[x][2] > 0
            )
            if hv < NEED * t:
                continue  # cannot reach even with MAX_A in every month
            bk = data.breakpoint(sym, d, w, "known") if dm else math.inf
            ba = data.breakpoint(sym, d, w, "any")
            if bk == math.inf and ba == math.inf:
                continue
            why = data.eligibility(sym, d)
            if bk == 0.0:
                assert (
                    2 * sum(bars[x][0] * bars[x][2] for x in w if x in bars) / WINDOW >= t
                )  # strict bound is tighter than 2 x mean
                reach0.append((sym, why))
            if bk < math.inf:
                known.append((bk, sym, why))
            if ba < math.inf:
                anym.append((ba, sym, why))
        rows[d] = (dm, reach0, sorted(known), sorted(anym))

    out(
        "== 1. Sensitivity of the known-defect allowance (decisions whose window touches a defect month)"
    )
    out(
        "   every ticker that can reach the 100th member at that allowance; [NEW] = not reaching at the previous allowance\n"
    )
    prev = defaultdict(set)
    for a in ALLOWANCES:
        out(f"-- allowance {a} average days")
        for d, (dm, _, known, _) in rows.items():
            if not dm:
                continue
            hit = [(b, s, why) for b, s, why in known if b <= a]
            names = {s for _, s, _ in hit}
            listing = (
                "; ".join(
                    f"{s} (from {b:.1f} days; {'ELIGIBLE on stored data' if why is None else 'ineligible: ' + why}){' [NEW]' if s not in prev[d] else ''}"
                    for b, s, why in hit
                )
                or "none"
            )
            out(f"   {d} ({', '.join(DEFECT_MONTHS[x] for x in dm)}): {listing}")
            prev[d] = names
        out("")

    out(
        "== 2. Every decision: strict bound with no allowance, first eligible ticker under each allowance"
    )
    out(
        "decision    defect months       reach at 0   first eligible (known-defect allowance)   first eligible (one lost day in every month)"
    )
    for d, (dm, reach0, known, anym) in rows.items():
        r0 = [s for s, why in reach0 if why is None]
        fk = next(((b, s) for b, s, why in known if why is None), None)
        fa = next(((b, s) for b, s, why in anym if why is None), None)
        out(
            f"{d}  {', '.join(DEFECT_MONTHS[x] for x in dm) or '-':18}  {len(r0):10}   "
            f"{(f'{fk[1]} at {fk[0]:.1f} days' if fk else ('none up to 30 days' if dm else 'n/a')):40}  {f'{fa[1]} at {fa[0]:.1f} days' if fa else 'none up to 30 days'}"
        )

    out("\n== 3. VRSN and CFLT: what the median would need")
    for ds, sym in THIN.items():
        d = date.fromisoformat(ds)
        w, t, bars = data.window(d), data.thr[d], data.monthly[sym]
        out(
            f"-- {sym} at {ds}: 100th member's median {t:,.0f}; the median needs >= {NEED} of {WINDOW} sessions with dollar volume >= that"
        )
        total = 0
        for x in sorted(w):
            b = bars.get(x)
            s = b[0] * b[2] if b else 0.0
            cap = min(w[x], math.floor(s / t + 1e-12))
            total += cap
            out(
                f"   {x:%Y-%m}: {w[x]:2} window sessions; most dollar volume possible {s:,.0f} = {s / t:.2f} x the cutoff -> at most {cap} sessions at or above it"
            )
        lo, hi = 0.0, t * 2
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (
                (mid, hi)
                if sum(
                    min(
                        w[x],
                        math.floor((bars[x][0] * bars[x][2] if x in bars else 0) / mid + 1e-12),
                    )
                    for x in w
                )
                >= NEED
                else (lo, mid)
            )
        out(f"   sessions that can reach the cutoff: at most {total} of the {NEED} needed")
        out(
            f"   strict upper bound on the median: {lo:,.0f} = {lo / t:.3f} x the cutoff (gap {t - lo:,.0f})"
        )
        out(
            f"   first allowance that makes it reach: known-defect n/a (no defect month); one lost day in every month: {data.breakpoint(sym, d, w, 'any'):.1f} average days"
        )
        why = data.eligibility(sym, d)
        out(f"   eligibility tests: {'passes (price and history)' if why is None else why}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
