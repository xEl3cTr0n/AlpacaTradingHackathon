"""Closed-session value and an explicitly unsigned-feed volume approximation."""

from datetime import datetime, timedelta

from pydantic import BaseModel

from regimeshift.domain.levels import calculate_volume_profile
from regimeshift.domain.models import PricePoint, VolumeProfileLevels
from regimeshift.domain.mtf_scanner import aggregate
from regimeshift.domain.opportunities import Session


class SessionContext(BaseModel):
    symbol: str
    source: str
    session: str | None = None
    prior: str | None = None
    prior_area: VolumeProfileLevels | None = None
    as_of: datetime | None = None
    estimated_delta: int | None = None
    divergence: str | None = None
    reason: str = "Waiting for two sessions of scanner data"
    research_only: bool = True


def session_context(
    symbol: str, source: str, points: list[PricePoint], sessions: list[Session], now: datetime
) -> SessionContext:
    result = SessionContext(symbol=symbol, source=source)
    recent = [s for s in sessions if s.open <= now][-2:]
    if len(recent) < 2:
        return result
    prior, current = recent
    result.prior, result.session = str(prior.date), str(current.date)
    tape = [p for p in points if prior.open <= p.timestamp < current.close]
    previous = aggregate([p for p in tape if p.timestamp < prior.close], [prior], "5m", now=now)
    if len(previous) * timedelta(minutes=5) == prior.close - prior.open and all(
        b.full and b.volume > 0 for b in previous
    ):
        result.prior_area = calculate_volume_profile(
            [
                PricePoint(
                    timestamp=b.start, high=b.high, low=b.low, close=b.close, volume=b.volume
                )
                for b in previous
            ]
        )
    minutes = aggregate(tape, [current], "1m", now=now)
    result.reason = "Incomplete minute history. Pressure unavailable."
    if not minutes or any(
        not b.full or b.volume <= 0 or b.start != current.open + timedelta(minutes=i)
        for i, b in enumerate(minutes)
    ):
        return result
    latest = minutes[-1]
    if min(now, current.close) - latest.end >= timedelta(minutes=2) or (
        now >= current.close and latest.end != current.close
    ):
        return result
    result.as_of = latest.end
    # Sign by minute candle, with unchanged dojis carrying the last direction.
    sign = total = 0
    running = []
    for i, b in enumerate(minutes):
        diff = b.close - b.open or (b.close - minutes[i - 1].close if i else 0)
        sign = 1 if diff > 0 else -1 if diff < 0 else sign
        total += sign * b.volume
        running.append(total)
    result.estimated_delta = total
    result.reason = "Need two completed five-minute windows to compare"
    end = len(minutes) // 5 * 5
    if end >= 10:
        a, b = minutes[end - 6].close, minutes[end - 1].close
        change = running[end - 1] - running[end - 6]
        result.divergence = (
            "Price up · delta down"
            if b > a and change < 0
            else "Price down · delta up"
            if b < a and change > 0
            else "No divergence"
        )
        result.reason = "Last two completed five-minute closes"
    return result
