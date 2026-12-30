"""Causal, closed-bar research signals; no order or council dependencies."""

import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from statistics import median

from regimeshift.domain.models import PricePoint
from regimeshift.domain.opportunities import (
    MINUTES,
    TIMEFRAMES,
    FrameReading,
    Opportunity,
    ResearchBar,
    ResearchMap,
    Session,
    SignalEvent,
    Timeframe,
)
from regimeshift.domain.scanner import exponential_moving_average
from regimeshift.domain.scanner_diagnostics import NEW_YORK, aware, valid_ohlc
from regimeshift.domain.swings import swings
from regimeshift.domain.tactical import momentum

RVOL = dict(zip(TIMEFRAMES, (1.5, 1.2, 1.1, 1.1, 1.0, 1.0, 1.0, 1.0), strict=True))
ANCHORS = {"1m": ("5m", "15m"), "5m": ("15m",), "15m": ("30m", "1h"), "30m": ("1h",)}
BACKDROPS = {
    "1m": ("30m",),
    "5m": ("30m",),
    "15m": ("2h",),
    "30m": ("2h",),
    "1h": ("2h", "4h"),
    "2h": ("4h", "1D"),
    "4h": ("1D",),
    "1D": (),
}


def aggregate(
    points: list[PricePoint],
    sessions: list[Session],
    timeframe: Timeframe,
    source_minutes: int = 1,
    *,
    now: datetime,
) -> list[ResearchBar]:
    """Align to exchange open, reject invalid input and preserve real gaps."""
    return aggregate_frames(points, sessions, (timeframe,), source_minutes, now=now)[timeframe]


def aggregate_frames(
    points: list[PricePoint],
    sessions: list[Session],
    frames: tuple[Timeframe, ...],
    source_minutes: int,
    *,
    now: datetime,
) -> dict[Timeframe, list[ResearchBar]]:
    """Validate and align each source point once across all its output intervals."""
    days = {s.date: s for s in sessions}
    # Keep the last valid correction at each timestamp, just as a single frame does.
    unique = {aware(p.timestamp): p for p in points if valid_ohlc(p)}
    output = {frame: [] for frame in frames}
    groups = {frame: defaultdict(list) for frame in frames}
    for stamp in sorted(unique):
        session = days.get(stamp.astimezone(NEW_YORK).date())
        if not session:
            continue
        point = unique[stamp]
        if "1D" in groups and session.close <= now:
            groups["1D"][(session.date, 0)].append(point)
        if session.open <= stamp < session.close:
            seconds = (stamp - session.open).total_seconds()
            for frame in frames:
                if frame != "1D":
                    index = int(seconds // (MINUTES[frame] * 60))
                    groups[frame][(session.date, index)].append(point)

    step = timedelta(minutes=source_minutes)
    for frame, buckets in groups.items():
        width = timedelta(minutes=MINUTES[frame])
        for (day, index), group in buckets.items():
            session = days[day]
            start = session.open + index * width
            end = session.close if frame == "1D" else min(session.close, start + width)
            if end > now:
                continue
            duration = int((end - start).total_seconds() / 60)
            first, last = group[0], group[-1]
            complete = frame == "1D" or (
                duration == MINUTES[frame]
                and len(group) == duration // source_minutes
                and aware(first.timestamp) == start
                and aware(last.timestamp) + step == end
            )
            output[frame].append(
                ResearchBar(
                    start=start,
                    end=end,
                    session=day,
                    minutes=duration,
                    full=complete,
                    open=first.open,
                    high=first.high if len(group) == 1 else max(p.high for p in group),
                    low=first.low if len(group) == 1 else min(p.low for p in group),
                    close=last.close,
                    volume=first.volume if len(group) == 1 else sum(p.volume for p in group),
                )
            )
    return output


# The scan evaluates at most 32 bars, starting at index 59 after warm-up.
# Preserve that entire window and the full context used for obstacle levels.
SCAN_BARS = 32
WARMUP = 60
VolumeSlot = tuple[time, int] | None


@dataclass(frozen=True)
class IndicatorSeed:
    ema9: float
    ema21: float
    atr: float
    close: float
    volumes: dict[VolumeSlot, list[int]]


def wilder_atr(bars: list[ResearchBar], seed: IndicatorSeed | None = None) -> list[float | None]:
    result: list[float | None] = [None] * len(bars)
    if not bars:
        return result
    previous = seed.close if seed else bars[0].close
    last = seed.atr if seed else None
    initial = []
    for i, b in enumerate(bars):
        tr = max(b.high - b.low, abs(b.high - previous), abs(b.low - previous))
        previous = b.close
        if last is None:
            initial.append(tr)
            if len(initial) < 14:
                continue
            last = sum(initial) / 14
        else:
            last = (last * 13 + tr) / 14
        result[i] = last
    return result


def _slot(b: ResearchBar, frame: Timeframe) -> VolumeSlot:
    # Exchange-local slots survive daylight saving changes.
    return None if frame == "1D" else (b.start.astimezone(NEW_YORK).time(), b.minutes)


def prepare_history(
    bars: list[ResearchBar], frame: Timeframe
) -> tuple[list[ResearchBar], IndicatorSeed | None]:
    """Compact completed sessions. Retain all obstacle tapes and never split a session."""
    if frame not in ("1m", "5m", "15m"):
        return bars, None
    remaining = WARMUP + SCAN_BARS
    cut = len(bars)
    while cut and remaining:
        cut -= 1
        remaining -= bars[cut].full
    while cut and bars[cut - 1].session == bars[cut].session:
        cut -= 1
    prefix = [b for b in bars[:cut] if b.full]
    if len(prefix) < 14:
        return bars, None
    closes = [b.close for b in prefix]
    volumes = defaultdict(list)
    for b in prefix:
        volumes[_slot(b, frame)].append(b.volume)
    return bars[cut:], IndicatorSeed(
        exponential_moving_average(closes, 9)[-1],
        exponential_moving_average(closes, 21)[-1],
        wilder_atr(prefix)[-1],
        closes[-1],
        {slot: values[-20:] for slot, values in volumes.items()},
    )


def _relative_volumes(
    bars: list[ResearchBar], start: int, frame: Timeframe, seed: IndicatorSeed | None = None
) -> list[float | None]:
    """Build each requested slot once. Add today's samples only after the session ends."""
    result = [None] * len(bars)
    history = {_slot(b, frame): [] for b in bars[start:]}
    if seed:
        for slot in history:
            history[slot] = list(seed.volumes.get(slot, ()))
    minimum = 20 if frame == "1D" else 10
    pending = []
    for i, b in enumerate(bars):
        if i and bars[i - 1].session != b.session:
            for slot, volume in pending:
                history[slot].append(volume)
            pending.clear()
        slot = _slot(b, frame)
        if slot not in history:
            continue
        if i >= start and len(history[slot]) >= minimum:
            base = median(history[slot][-20:])
            result[i] = b.volume / base if base > 0 else None
        if b.full:
            pending.append((slot, b.volume))
    return result


def relative_volume(bars: list[ResearchBar], i: int, frame: Timeframe) -> float | None:
    return _relative_volumes(bars[: i + 1], i, frame)[i]


def structural_stop(bars: list[ResearchBar], i: int, call: bool, buffer: float) -> float:
    previous = bars[max(0, i - 30) : i]
    for j in range(len(previous) - 3, 1, -1):
        b = previous[j]
        window = previous[j - 2 : j] + previous[j + 1 : j + 3]
        if call and all(b.low < p.low for p in window):
            return b.low - buffer
        if not call and all(b.high > p.high for p in window):
            return b.high + buffer
    extreme = min(p.low for p in previous[-5:]) if call else max(p.high for p in previous[-5:])
    return extreme - buffer if call else extreme + buffer


def obstacle_levels(
    daily: list[ResearchBar], context: list[ResearchBar], at: datetime
) -> list[float]:
    known_daily = [b for b in daily if b.end < at]
    levels = [v for b in known_daily[-1:] for v in (b.high, b.low)]
    for minutes in {b.minutes for b in context}:
        known = [b for b in context if b.minutes == minutes and b.end < at and b.full][-40:]
        for i in range(2, len(known) - 2):
            b = known[i]
            window = known[i - 2 : i] + known[i + 1 : i + 3]
            if all(b.high > p.high for p in window):
                levels.append(b.high)
            if all(b.low < p.low for p in window):
                levels.append(b.low)
    return levels


def expiry(b: ResearchBar, frame: Timeframe, sessions: list[Session]) -> datetime:
    if frame == "1D":
        future = [s.close for s in sessions if s.date > b.session]
        # Adapter supplies future calendars; if absent, fail closed at this close.
        return future[2] if len(future) >= 3 else b.end
    close = next(s.close for s in sessions if s.date == b.session)
    return min(close, b.end + timedelta(minutes=3 * MINUTES[frame]))


def consecutive_window(bars: list[ResearchBar], sessions: list[Session], frame: Timeframe) -> bool:
    """Do not let omitted bars manufacture a breakout. Skip planned short tails."""
    by_date = {s.date: (i, s) for i, s in enumerate(sessions)}
    for previous, current in zip(bars[:-1], bars[1:], strict=True):
        if previous.session == current.session:
            if previous.end != current.start:
                return False
            continue
        old = by_date.get(previous.session)
        new = by_date.get(current.session)
        if not old or not new or new[0] != old[0] + 1 or current.start != new[1].open:
            return False
        minutes = int((old[1].close - old[1].open).total_seconds() / 60)
        last_full = (
            old[1].close
            if frame == "1D"
            else old[1].open + timedelta(minutes=minutes // MINUTES[frame] * MINUTES[frame])
        )
        if previous.end != last_full:
            return False
    return bool(bars) and all(b.full for b in bars)


def scan_frame(
    symbol: str,
    frame: Timeframe,
    bars: list[ResearchBar],
    sessions: list[Session],
    now: datetime,
    old_events: list[SignalEvent],
    daily: list[ResearchBar],
    context: list[ResearchBar],
    seed: IndicatorSeed | None = None,
) -> tuple[FrameReading, list[SignalEvent]]:
    reading = FrameReading(timeframe=frame)
    raw_bars = bars
    bars = [b for b in bars if b.full]
    events = {e.id: e.model_copy(deep=True) for e in old_events if e.timeframe == frame}
    if not bars:
        reading.health = "missing"
        reading.reason = "No completed regular-session bars"
        return reading, list(events.values())
    reading.as_of = bars[-1].end
    if len(bars) < WARMUP:
        reading.reason = f"Warming: {len(bars)}/{WARMUP} completed bars"
        return reading, list(events.values())
    closes = [b.close for b in bars]
    fast = exponential_moving_average(closes, 9, initial=seed.ema9 if seed else None)
    slow = exponential_moving_average(closes, 21, initial=seed.ema21 if seed else None)
    atrs = wilder_atr(bars, seed)
    newest_old = max((e.source_end for e in events.values()), default=None)
    start_index = max(WARMUP - 1, len(bars) - SCAN_BARS)
    volumes = _relative_volumes(bars, start_index, frame, seed)
    for i in range(start_index, len(bars)):
        b, atr = bars[i], atrs[i]
        if atr is None or not math.isfinite(atr) or atr <= 0:
            continue
        for event in events.values():
            if event.validity != "active" or b.end <= event.source_end:
                continue
            if b.end >= event.expires_at:
                event.validity, event.validity_reason = (
                    "expired",
                    "Three-bar window or session ended",
                )
            elif (
                b.low <= event.trade_map.invalidation
                if event.side == "call"
                else b.high >= event.trade_map.invalidation
            ):
                event.validity, event.validity_reason = (
                    "invalidated",
                    "Structural invalidation touched",
                )
            elif (
                b.high >= event.trade_map.target_2
                if event.side == "call"
                else b.low <= event.trade_map.target_2
            ):
                event.validity, event.validity_reason = "target_reached", "Target 2 touched"
            elif b.close < slow[i] if event.side == "call" else b.close > slow[i]:
                event.validity, event.validity_reason = "invalidated", "Completed close lost EMA21"
        gap = 0.15 if MINUTES[frame] <= 15 else 0.20
        bull = (
            fast[i] - slow[i] >= gap * atr
            and fast[i] - fast[i - 3] >= 0.1 * atr
            and b.close > slow[i]
        )
        bear = (
            slow[i] - fast[i] >= gap * atr
            and fast[i - 3] - fast[i] >= 0.1 * atr
            and b.close < slow[i]
        )
        bias = "bullish" if bull else "bearish" if bear else "neutral"
        rvol = volumes[i]
        if i == len(bars) - 1:
            reading = FrameReading(
                timeframe=frame,
                bias=bias,
                health="ready",
                as_of=b.end,
                ema_9=fast[i],
                ema_21=slow[i],
                atr=atr,
                rvol=rvol,
                reason="No fresh qualifying setup",
            )
            if rvol is None:
                reading.health, reading.reason = "warming", "Insufficient comparable RVOL samples"
        if not consecutive_window(bars[i - 20 : i + 1], sessions, frame):
            if i == len(bars) - 1:
                reading.health, reading.reason = (
                    "missing",
                    "Recent scheduled source interval missing",
                )
            continue
        if not (bull or bear):
            continue
        call = bull
        sign = 1 if call else -1
        prior_atr = atrs[i - 1]
        buffer = max(0.01, 0.10 * prior_atr)
        prior = bars[i - 20 : i]
        level = max(p.high for p in prior) + buffer if call else min(p.low for p in prior) - buffer
        breakout = b.close > level if call else b.close < level
        stop = structural_stop(bars, i, call, buffer)
        touch = any(
            bars[j].low <= fast[j] if call else bars[j].high >= fast[j] for j in range(i - 3, i)
        )
        reclaim_level = bars[i - 1].high + buffer if call else bars[i - 1].low - buffer
        reclaim = touch and (closes[i - 1] <= fast[i - 1] if call else closes[i - 1] >= fast[i - 1])
        reclaim = reclaim and (
            b.close > max(fast[i], reclaim_level) and b.low > stop
            if call
            else b.close < min(fast[i], reclaim_level) and b.high < stop
        )
        candidate_level = reclaim_level if touch else level
        if i == len(bars) - 1 and 0 <= sign * (candidate_level - b.close) <= 0.25 * prior_atr:
            reading.state = "developing_call" if call else "developing_put"
            reading.reason = "Near a frozen price trigger; not confirmed"
        fraction = (b.close - b.low) / (b.high - b.low) if b.high > b.low else 0.5
        strong_close = fraction >= 0.7 if call else fraction <= 0.3
        if not (breakout or reclaim) or not strong_close or rvol is None or rvol < RVOL[frame]:
            continue
        if newest_old and b.end <= newest_old:
            continue
        previous_event = max(events.values(), key=lambda e: e.source_end, default=None)
        if (
            previous_event
            and previous_event.side == ("call" if call else "put")
            and (
                previous_event.validity == "active"
                or b.end - previous_event.source_end < timedelta(minutes=3 * MINUTES[frame])
            )
        ):
            continue
        for event in events.values():
            if event.validity == "active":
                event.validity, event.validity_reason = "invalidated", "New opposite setup"
        trigger = b.close
        risk = sign * (trigger - stop)
        if risk <= 0 or min(stop, trigger + sign * 2 * risk) <= 0:
            continue
        levels = obstacle_levels(daily, context, b.start)
        obstacles = [v for v in levels if sign * (v - trigger) > 0]
        obstacle = min(obstacles, key=lambda v: abs(v - trigger)) if obstacles else None
        room = abs(obstacle - trigger) / risk if obstacle else None
        reasons = []
        if not 0.25 <= risk / atr <= 2:
            reasons.append("Structural risk outside 0.25–2 ATR")
        if not levels:
            reasons.append("Obstacle history unavailable")
        if room is not None and room < 1.5:
            reasons.append("Known obstacle before 1.5R")
        pattern = "breakout" if breakout else "reclaim"
        event = SignalEvent(
            id=f"{symbol}:{frame}:{'call' if call else 'put'}:{pattern}:{b.start.isoformat()}",
            symbol=symbol,
            timeframe=frame,
            side="call" if call else "put",
            pattern=pattern,
            source_start=b.start,
            source_end=b.end,
            confirmed_at=b.end,
            received_at=now,
            expires_at=expiry(b, frame, sessions),
            evidence=[
                f"Closed {frame} {pattern}",
                f"EMA9/21 {bias}",
                f"Directional close location {fraction:.0%} of candle range",
                f"Comparable-time RVOL {rvol:.2f}x",
            ],
            trade_map=ResearchMap(
                trigger=trigger,
                invalidation=stop,
                risk=risk,
                risk_atr=risk / atr,
                target_1=trigger + sign * risk,
                target_2=trigger + sign * 2 * risk,
                obstacle=obstacle,
                room_r=room,
                popup_qualified=not reasons,
                reasons=reasons,
            ),
        )
        events[event.id] = event
    for event in events.values():
        if event.validity == "active" and now >= event.expires_at:
            event.validity, event.validity_reason = "expired", "Research window expired"
    relevant_sessions = [s for s in sessions if s.open <= now]
    last_session = relevant_sessions[-1] if relevant_sessions else None
    if raw_bars and not raw_bars[-1].full:
        reading.health, reading.reason = (
            "missing",
            "Incomplete or truncated source bar; context only",
        )
    elif last_session and frame != "1D":
        # A previous completed higher interval remains current until its next close.
        elapsed = min(now, last_session.close) - last_session.open
        expected = last_session.open + timedelta(
            minutes=(int(elapsed.total_seconds() // 60) // MINUTES[frame]) * MINUTES[frame]
        )
        if expected > last_session.open and reading.as_of < expected:
            reading.health, reading.reason = (
                "stale",
                "Latest scheduled completed interval is missing",
            )
    if (
        frame != "1D"
        and reading.health == "ready"
        and bars[-1].end <= now
        and consecutive_window(bars[-16:], sessions, frame)
        and all(b.volume > 0 for b in bars[-16:])
    ):
        reading.pulse = momentum(closes[-16:])
    active = [e for e in events.values() if e.validity == "active"]
    if active and reading.health == "ready":
        latest = max(active, key=lambda e: e.source_end)
        reading.state = "confirmed_call" if latest.side == "call" else "confirmed_put"
        reading.event_id, reading.reason = (
            latest.id,
            "Local setup confirmed; alignment assessed separately",
        )
    return reading, sorted(events.values(), key=lambda e: e.source_end)[-40:]


def align_event(
    event: SignalEvent,
    frames: list[FrameReading],
    events: list[SignalEvent],
    sessions: list[Session],
    now: datetime,
) -> None:
    by_frame = {r.timeframe: r for r in frames}
    anchors = ANCHORS.get(event.timeframe, ())
    backdrops = BACKDROPS[event.timeframe]
    chain = (*anchors, *backdrops)
    desired = "bullish" if event.side == "call" else "bearish"
    if any(
        e.validity == "active" and e.side != event.side and e.timeframe in chain for e in events
    ):
        state = "active_conflict"
    elif any(by_frame[f].health != "ready" for f in chain) or any(
        by_frame[f].bias == "neutral" for f in anchors
    ):
        state = "waiting_for_context"
    elif any(by_frame[f].bias != desired for f in anchors):
        state = "countertrend_to_anchor"
    elif any(by_frame[f].bias not in (desired, "neutral") for f in backdrops):
        state = "retracement_context"
    else:
        state = "aligned" if anchors else "quiet_context"
    event.alignment, event.alignment_as_of = state, now
    session = next((s for s in sessions if s.open <= now < s.close), None)
    current_anchors = all(
        by_frame[f].as_of and session and by_frame[f].as_of > session.open for f in anchors
    )
    fresh = timedelta(0) <= now - event.confirmed_at <= timedelta(minutes=MINUTES[event.timeframe])
    local_ready = by_frame[event.timeframe].health == "ready"
    event.alert_eligible = bool(
        event.timeframe in ANCHORS
        and event.validity == "active"
        and local_ready
        and state in ("aligned", "retracement_context")
        and current_anchors
        and fresh
        and event.trade_map.popup_qualified
        and session.close - now >= timedelta(minutes=45)
    )
    if event.alert_eligible:
        event.alert_ready_at = event.alert_ready_at or now


def scan_symbol(
    symbol: str,
    name: str,
    tapes: dict[Timeframe, list[ResearchBar]],
    sessions: list[Session],
    now: datetime,
    old_events: list[SignalEvent] | None = None,
    average_dollar_volume: float = 0,
    *,
    seeds: dict[Timeframe, IndicatorSeed] | None = None,
) -> Opportunity:
    frames, events = [], []
    context = sorted(tapes.get("30m", []) + tapes.get("1h", []), key=lambda b: b.end)
    for frame in TIMEFRAMES:
        reading, found = scan_frame(
            symbol,
            frame,
            tapes.get(frame, []),
            sessions,
            now,
            old_events or [],
            tapes.get("1D", []),
            context,
            seeds.get(frame) if seeds else None,
        )
        frames.append(reading)
        events.extend(found)
    for event in events:
        align_event(event, frames, events, sessions, now)
    active = [
        e
        for e in events
        if e.validity == "active"
        and next(r for r in frames if r.timeframe == e.timeframe).health == "ready"
    ]
    active.sort(
        key=lambda e: (e.alert_ready_at is not None, e.confirmed_at, -MINUTES[e.timeframe]),
        reverse=True,
    )
    headline = active[0] if active else None
    desired = "bullish" if headline and headline.side == "call" else "bearish"
    return Opportunity(
        symbol=symbol,
        name=name,
        price=tapes.get("1m", [])[-1].close if tapes.get("1m") else None,
        average_dollar_volume=average_dollar_volume,
        frames=frames,
        swings=swings(tapes.get("1D", []), sessions, now),
        events=events,
        headline=headline.side if headline else None,
        headline_event_id=headline.id if headline else None,
        alignment=headline.alignment if headline else "off",
        active_aligned=sum(
            r.state == f"confirmed_{headline.side}" and r.health == "ready" for r in frames
        )
        if headline
        else 0,
        supporting=sum(
            r.state == "off" and r.health == "ready" and r.bias == desired for r in frames
        )
        if headline
        else 0,
        off=sum(r.state == "off" and r.health == "ready" for r in frames),
        unknown=sum(r.health != "ready" for r in frames),
    )
