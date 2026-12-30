"""Observed stock extended-hours range; never infer missing overnight prints."""

from datetime import datetime, time, timedelta

from regimeshift.domain.models import OvernightRange, PricePoint
from regimeshift.domain.scanner_diagnostics import NEW_YORK, aware


def observed_overnight_range(bars: list[PricePoint], now: datetime) -> OvernightRange:
    local = aware(now).astimezone(NEW_YORK)
    target = local.date()
    while target.weekday() >= 5:
        target += timedelta(days=1)
    regular_dates = {
        aware(b.timestamp).astimezone(NEW_YORK).date()
        for b in bars
        if aware(b.timestamp).astimezone(NEW_YORK).date() < target
        and time(9, 30) <= aware(b.timestamp).astimezone(NEW_YORK).time() < time(16)
    }
    note = (
        "Selected stock windows: postmarket 16:00–20:00 ET and premarket 04:00–09:30 ET. "
        "The range uses received IEX minute bars only; the venue/feed can cover fewer hours. "
        "Partial venue coverage, not a full overnight market range. "
        "No 20:00–04:00 feed or futures proxy. Holidays and missing prints are not inferred."
    )
    if not regular_dates:
        return OvernightRange(source="Alpaca IEX stock minute bars", note=note)
    previous = max(regular_dates)
    if (target - previous).days > 4:
        return OvernightRange(source="Alpaca IEX stock minute bars", note=note)
    start = datetime.combine(previous, time(16), NEW_YORK)
    end = min(local, datetime.combine(target, time(9, 30), NEW_YORK))
    selected = [
        b
        for b in bars
        if start <= aware(b.timestamp).astimezone(NEW_YORK)
        and aware(b.timestamp).astimezone(NEW_YORK) + timedelta(minutes=1) <= end
        and (
            (
                aware(b.timestamp).astimezone(NEW_YORK).date() == previous
                and time(16) <= aware(b.timestamp).astimezone(NEW_YORK).time() < time(20)
            )
            or (
                aware(b.timestamp).astimezone(NEW_YORK).date() == target
                and time(4) <= aware(b.timestamp).astimezone(NEW_YORK).time() < time(9, 30)
            )
        )
        and b.high is not None
        and b.low is not None
        and 0 < b.low <= b.high
    ]
    return OvernightRange(
        status="partial" if selected else "unavailable",
        source="Alpaca IEX stock minute bars",
        start=start,
        end=end,
        observed_at=max((b.timestamp for b in selected), default=None),
        high=max((b.high for b in selected), default=None),
        low=min((b.low for b in selected), default=None),
        bar_count=len(selected),
        note=note,
    )
