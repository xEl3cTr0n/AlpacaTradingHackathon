from datetime import datetime
from zoneinfo import ZoneInfo

from regimeshift.domain.models import PricePoint
from regimeshift.domain.overnight import observed_overnight_range

NY = ZoneInfo("America/New_York")


def bar(day, hour, minute, high, low):
    return PricePoint(
        timestamp=datetime(2026, 10, day, hour, minute, tzinfo=NY),
        high=high,
        low=low,
        close=(high + low) / 2,
        volume=10,
    )


def test_observed_range_excludes_regular_session_uncovered_hours_and_forming_bar():
    bars = [
        bar(8, 15, 59, 110, 100),
        bar(8, 16, 0, 115, 95),
        bar(9, 4, 0, 120, 90),
        bar(9, 2, 0, 900, 1),
        bar(9, 9, 29, 800, 2),
        bar(9, 9, 30, 700, 3),
    ]
    result = observed_overnight_range(bars, datetime(2026, 10, 9, 9, 29, 20, tzinfo=NY))
    assert (result.high, result.low, result.bar_count) == (120, 90, 2)
    assert result.status == "partial"
    assert result.start.hour == 16 and result.start.day == 8
    assert "not a full overnight" in result.note


def test_missing_extended_hours_does_not_become_a_daily_or_synthetic_range():
    result = observed_overnight_range(
        [bar(8, 15, 59, 110, 100)], datetime(2026, 10, 9, 10, tzinfo=NY)
    )
    assert result.status == "unavailable"
    assert result.high is None and result.low is None and result.bar_count == 0
    assert observed_overnight_range([], datetime(2026, 10, 9, 10, tzinfo=NY)).high is None


def test_weekend_range_uses_observed_friday_postmarket_without_claiming_monday_premarket():
    result = observed_overnight_range(
        [bar(9, 15, 59, 110, 100), bar(9, 17, 0, 115, 95)], datetime(2026, 10, 10, 10, tzinfo=NY)
    )
    assert result.status == "partial" and result.bar_count == 1
    assert result.end.day == 10  # as of now, not a fabricated Monday observation
