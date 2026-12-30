"""Read-only market data. Option prints are historical evidence, never a live gate."""

import math
from datetime import UTC, datetime, time
from pathlib import Path
from threading import Lock
from time import monotonic

import httpx

from regimeshift.config import ROOT_ENV, Settings
from regimeshift.domain.scanner_diagnostics import NEW_YORK as NY
from regimeshift.domain.spx_desk import (
    MIN,
    Desk,
    MapDay,
    conditions,
    evaluate,
    pressure,
    range_failure,
)
from regimeshift.services.index_data import aggregate_index_bars, get_index_chart

ROOT = ROOT_ENV.parent / ".research" / "spx-entry"
_lock = Lock()
_cached = None


def load_day(day, root: Path = ROOT):
    profile = MapDay.model_validate_json((root / f"{day}-desk.json").read_bytes())
    if profile.session != day:
        raise ValueError("Session mismatch")
    return profile


def historical_pair(settings, end, spot):
    strike = 5 * math.floor(spot / 5 + 0.5)
    symbols = [f"SPXW{end:%y%m%d}{right}{strike * 1000:08d}" for right in "CP"]
    response = httpx.get(
        "https://data.alpaca.markets/v1beta1/options/bars",
        headers={
            "APCA-API-KEY-ID": settings.alpaca_api_key,
            "APCA-API-SECRET-KEY": settings.alpaca_secret_key.get_secret_value(),
        },
        params={
            "symbols": ",".join(symbols),
            "start": (end - 5 * MIN).isoformat(),
            "end": (end - MIN).isoformat(),
            "timeframe": "1Min",
            "limit": 20,
        },
        timeout=5,
    )
    response.raise_for_status()
    payload = response.json()
    lanes = []
    for symbol in symbols:
        lane = {}
        for bar in payload["bars"][symbol]:
            t = datetime.fromisoformat(bar["t"]).astimezone(NY)
            if t in lane or not end - 5 * MIN <= t < end or t.second or t.microsecond:
                raise ValueError("Misaligned minutes")
            lane[t] = (float(bar["c"]), int(bar["v"]))
        lanes.append(lane)
    return pressure(end, strike, spot, *lanes)


def build(settings: Settings, now: datetime):
    desk = Desk(as_of=now, reason="Dated profile unavailable")
    local = now.astimezone(NY)
    try:
        desk.profile = load_day(local.date())
    except (OSError, ValueError):
        # Keep the dated setup blocked. Only the cash observation can run without it.
        if local.weekday() >= 5 or not time(10, 5) <= local.time() < time(14, 56):
            return desk
    if desk.profile:
        desk.nearest = min(
            desk.profile.nodes, key=lambda n: abs(n.strike - desk.profile.reference)
        ).strike
    if not time(9, 30) <= local.time() < time(16):
        return evaluate(desk, [], [], [])
    if settings.market_data_mode != "alpaca" or settings.index_data_mode != "yahoo_research":
        desk.reason = "Research feeds disabled"
        return desk
    try:
        cash = get_index_chart(settings, "SPX", "1Min", 600).bars
        three, ends = aggregate_index_bars(cash, 3, 1, now)
        five, _ = aggregate_index_bars(cash, 5, 1, ends[-1])
    except (httpx.HTTPError, KeyError, ValueError, IndexError, TypeError, TimeoutError):
        desk.reason = "Cash history unavailable"
        return desk
    try:
        ndx = get_index_chart(settings, "NDX", "1Min", 600).bars
        peer, _ = aggregate_index_bars(ndx, 3, 1, ends[-1])
    except (httpx.HTTPError, KeyError, ValueError, IndexError, TypeError, TimeoutError):
        ndx = []
        peer = []
    desk.range_failure = range_failure(cash, ndx, now)
    if desk.profile is None:
        if desk.range_failure and now - ends[-1] < 4 * MIN:
            desk.risk = conditions(three)
        return desk
    evaluate(desk, three, five, peer)
    # Query only a completed historical pair at the same cash minute, never a stale quote.
    end = local.replace(second=0, microsecond=0) - 16 * MIN
    prices = {b.timestamp + MIN: b.close for b in cash}
    if settings.alpaca_configured and end.time() >= time(9, 35) and end in prices:
        try:
            desk.premium = historical_pair(settings, end, prices[end])
            desk.tape_status = "Delayed SPXW trades · unsigned volume"
        except (httpx.HTTPError, KeyError, ValueError, TypeError, TimeoutError):
            desk.tape_status = "Incomplete or unavailable SPXW minutes"
    return desk


def get_desk(settings: Settings) -> Desk:
    global _cached
    with _lock:
        now = datetime.now(UTC)
        local = now.astimezone(NY)
        key = (
            local.date(),
            local.hour,
            local.minute,
            settings.market_data_mode,
            settings.index_data_mode,
            settings.alpaca_configured,
        )
        if _cached and _cached[0] == key and monotonic() - _cached[1] < 45:
            return _cached[2]
        result = build(settings, now)
        _cached = (key, monotonic(), result)
        return result
