#!/usr/bin/env python3
"""D4: the exact test for a systematic price or volume convention difference (rationale r4.1, s. 5).

Applied separately to close and to volume, on the 100 fixed random bars (R13):
- difference d = vendor - ours, per bar, same session, raw unadjusted values.
- a tie (no difference) is |d| <= $0.005 for close, d == 0 for volume. Ties and bars missing on
  either side are excluded; a missing bar is investigated on its own (R12, R15).
- (a) direction: exact binomial sign test, H0 P(d > 0) = 1/2, two-sided p = min(1, 2 P(X >= k)),
  k = the larger of the up and down counts, n = up + down. Applied only when n >= 20.
  Systematic when p < 0.01.
- (b) materiality: at least 5 bars beyond the screen tolerance (|d| / ours > 0.5% close, > 2%
  volume) in the same direction. A count rule, not a significance test.
Systematic if (a) or (b). No multiple-testing adjustment: a trigger never makes a FAIL, it only
demands documentation, and a missed convention could bias the universe.

    python research/results/phase1m/scripts/systematic_test.py   # prints the worked examples
"""

from math import comb

ALPHA = 0.01
MIN_N = 20
MIN_BREACHES = 5


def sign_test_p(up: int, down: int) -> float:
    n, k = up + down, max(up, down)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2**n)


def systematic(up: int, down: int, breach_up: int = 0, breach_down: int = 0) -> tuple[bool, str]:
    n = up + down
    if n >= MIN_N and (p := sign_test_p(up, down)) < ALPHA:
        return True, f"(a) direction: {max(up, down)} of {n}, p = {p:.4f}"
    if max(breach_up, breach_down) >= MIN_BREACHES:
        return True, f"(b) {max(breach_up, breach_down)} same-direction breaches"
    reason = f"p = {sign_test_p(up, down):.4f}" if n >= MIN_N else f"n = {n} < {MIN_N}"
    return False, f"not shown systematic ({reason})"


EXAMPLES = [  # (up, down, breach_up, breach_down, expected)
    (17, 3, 0, 0, True),  # n = 20: 17 of 20, p = 0.0026
    (16, 4, 0, 0, False),  # n = 20: 16 of 20, p = 0.0118
    (64, 36, 0, 0, True),  # n = 100: 64 of 100, p = 0.0066
    (63, 37, 0, 0, False),  # n = 100: 63 of 100, p = 0.0120
    (23, 7, 0, 0, True),  # 100 bars, 70 ties: n = 30, 23 of 30, p = 0.0052
    (10, 0, 0, 0, False),  # n = 10 < 20: investigated bar by bar, not tested
    (52, 48, 5, 0, True),  # direction balanced, but 5 breaches the same way
]


def main() -> int:
    for up, down, bu, bd, want in EXAMPLES:
        got, why = systematic(up, down, bu, bd)
        assert got == want, (up, down, bu, bd, why)
        print(f"up {up:3} down {down:3} breaches {bu}/{bd}: {'SYSTEMATIC' if got else 'no'}  {why}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
