from datetime import UTC, datetime, timedelta

from regimeshift.domain.models import PricePoint
from regimeshift.domain.opportunities import Session, VolatilityLens
from regimeshift.domain.session_context import session_context
from regimeshift.services.iv_history import record_iv


def test_session_area_and_pressure_exclude_forming_and_gaps():
    start = datetime(2026, 12, 21, 14, 30, tzinfo=UTC)
    sessions, points = [], []
    for i in range(2):
        opened = start + timedelta(days=i)
        sessions.append(
            Session(date=opened.date(), open=opened, close=opened + timedelta(minutes=15))
        )
        for m in range(15):
            price = 100 + m
            points.append(
                PricePoint(
                    timestamp=opened + timedelta(minutes=m),
                    open=price,
                    close=price + (1 if m < 5 else -1),
                    high=price + 1,
                    low=price - 1,
                    volume=10 if m < 10 else 1000,
                )
            )
    now = sessions[-1].open + timedelta(minutes=10, seconds=30)
    report = session_context("XYZ", "fixture", points, sessions, now)
    assert report.estimated_delta == 0 and report.divergence == "Price up · delta down"
    assert report.prior_area.val <= report.prior_area.poc <= report.prior_area.vah
    assert session_context("XYZ", "fixture", points[1:], sessions, now).prior_area is None
    assert (
        session_context("XYZ", "fixture", points[:17] + points[18:], sessions, now).estimated_delta
        is None
    )
    assert (
        session_context("XYZ", "fixture", points[:-2], sessions, sessions[-1].close).as_of is None
    )


def test_saved_iv_count_outside_hours_never_substitutes_old_quote(tmp_path):
    path = tmp_path / "iv.sqlite"
    now = datetime(2026, 12, 21, 16, tzinfo=UTC)
    record_iv(VolatilityLens(iv_8d=0.22), "XXX", now, path)
    reading = VolatilityLens()
    record_iv(reading, "XXX", now + timedelta(hours=6), path)
    assert reading.history_days == 1 and reading.history_start == reading.history_end == now.date()
    assert reading.iv_8d is None and reading.rank is None
