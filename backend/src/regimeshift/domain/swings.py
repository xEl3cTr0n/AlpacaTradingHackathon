"""Directional research on completed daily candles, independent of order execution."""

from datetime import datetime, timedelta
from math import isfinite

from regimeshift.domain.opportunities import ResearchBar, Session, SwingReading

# Range in prior sessions, then shorter lookback for local invalidation.
WINDOWS = (("days", 5, 2), ("weeks", 15, 5), ("months", 63, 21), ("position", 126, 42))


def swings(bars: list[ResearchBar], sessions: list[Session], now: datetime) -> list[SwingReading]:
    """Replay as of now. Ignore all later candles and reject calendar gaps."""
    completed = sorted((s for s in sessions if s.close <= now), key=lambda s: s.close)
    tape = {b.session: b for b in bars if b.end <= now}
    latest = max((b.end for b in tape.values()), default=None)
    readings = []
    for horizon, lookback, local in WINDOWS:
        base = dict(horizon=horizon, lookback=lookback, as_of=latest)
        window = completed[-lookback - 1 :]
        if not window or not tape:
            readings.append(
                SwingReading(**base, health="missing", reason="No completed daily history")
            )
            continue
        if latest != window[-1].close or now - latest > timedelta(days=7):
            readings.append(
                SwingReading(**base, health="stale", reason="Last session close unverified")
            )
            continue
        sample = [tape.get(s.date) for s in window]
        if len(window) != lookback + 1 or any(
            not b
            or not b.full
            or b.start != s.open
            or b.end != s.close
            or b.volume <= 0
            or not all(isfinite(p) and p > 0 for p in (b.low, b.high, b.open, b.close))
            or not b.low <= min(b.open, b.close) <= max(b.open, b.close) <= b.high
            for b, s in zip(sample, window, strict=True)
        ):
            readings.append(
                SwingReading(
                    **base,
                    health="missing",
                    reason=f"Need {lookback + 1} consecutive daily candles",
                )
            )
            continue
        prior, close = sample[:-1], sample[-1].close
        high, low = max(b.high for b in prior), min(b.low for b in prior)
        change = (close / prior[0].close - 1) * 100
        result = SwingReading(
            **base,
            health="ready",
            close=close,
            change_pct=round(change, 3),
            state="wait",
            reason="No breakout or aligned trend near a range edge",
        )
        rising = close > max(prior[0].close, prior[-local].close)
        falling = close < min(prior[0].close, prior[-local].close)
        margin = (high - low) / 4
        up = close > high or (high > low and rising and close >= high - margin)
        down = close < low or (high > low and falling and close <= low + margin)
        if up or down:
            result.direction = "bullish" if up else "bearish"
            result.trigger = high if up else low
            result.invalidation = (
                min(b.low for b in sample[-local:]) if up else max(b.high for b in sample[-local:])
            )
            edge = f"{lookback}-session {'high' if up else 'low'}"
            if close > high or close < low:
                result.state = "breakout"
                result.reason = f"Daily close {'above' if up else 'below'} the prior {edge}"
            else:
                result.state = "watch"
                result.reason = f"Trend near the {edge}. Await a daily close beyond it"
        readings.append(result)
    return readings
