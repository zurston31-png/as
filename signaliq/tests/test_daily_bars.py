from datetime import date

from app.universe.daily_bars import RawBar, SplitEvent, adjust, usable, validate

RULES = {
    "vendor_ratio_tolerance": 0.002,
    "event_ratio_tolerance": 0.001,
    "max_move_at_event": 0.40,
    "exceptions": {"vendor_ratio": {}, "move_at_event": {}},
}
D1, D2, D3 = date(2024, 6, 6), date(2024, 6, 7), date(2024, 6, 10)


def bar(day, close, factor, vendor=None):
    return RawBar(day, close, close * 1.01, close * 0.99, close, 100, factor, vendor)


def split_series(vendor_scale=1.0):
    # A 10-for-1 split on D3: raw prices fall tenfold, the factor steps from 10 to 1.
    return [
        bar(D1, 1200.0, 10.0, 120.0 * vendor_scale),
        bar(D2, 1210.0, 10.0, 121.0 * vendor_scale),
        bar(D3, 122.0, 1.0, 122.0 * vendor_scale),
    ]


EVENT = [SplitEvent(D3, 10.0, "consistent")]


def test_adjust_divides_prices_and_multiplies_volume():
    adjusted = adjust(bar(D1, 1200.0, 10.0))
    assert (adjusted.open, adjusted.close, adjusted.volume) == (120.0, 120.0, 1000)
    assert round(adjusted.high, 6) == 121.2


def test_clean_split_passes_even_with_a_constant_vendor_offset():
    assert validate(1, split_series(), EVENT, RULES) == []
    assert validate(1, split_series(vendor_scale=0.25), EVENT, RULES) == []


def test_missing_wrong_or_unexpected_steps_are_caught():
    assert validate(1, split_series(), [], RULES)  # step without an event
    assert validate(1, split_series(), [SplitEvent(D3, 5.0, "consistent")], RULES)  # wrong ratio
    assert validate(1, split_series(), [SplitEvent(D3, 10.0, "contradicted")], RULES)
    flat = [bar(D1, 120.0, 1.0, 120.0), bar(D2, 121.0, 1.0, 121.0), bar(D3, 122.0, 1.0, 122.0)]
    assert validate(1, flat, EVENT, RULES)  # event without a step


def test_vendor_drift_and_big_moves_are_caught_unless_registered():
    drifting = split_series()
    drifting[0] = bar(D1, 1200.0, 10.0, 60.0)
    assert any("Alpaca" in p for p in validate(1, drifting, EVENT, RULES))
    unadjusted = [bar(D1, 100.0, 1.0, 100.0), bar(D2, 50.0, 1.0, 50.0)]
    events = [SplitEvent(D2, 0.5, "contradicted")]
    assert any("moves" in p for p in validate(7, unadjusted, events, RULES))
    registered = {**RULES, "exceptions": {"vendor_ratio": {}, "move_at_event": {f"7|{D2}": "x"}}}
    assert validate(7, unadjusted, events, registered) == []


def test_usable_keeps_only_the_unbroken_run_of_trading_days():
    days = [date(2024, 6, 3), date(2024, 6, 5), date(2024, 6, 6), date(2024, 6, 8)]  # gap, Saturday
    bars = [adjust(bar(day, 10.0, 1.0)) for day in days]
    used, excluded = usable(bars)
    assert [b.session for b in used] == [date(2024, 6, 5), date(2024, 6, 6)]
    assert excluded == [date(2024, 6, 3), date(2024, 6, 8)]
