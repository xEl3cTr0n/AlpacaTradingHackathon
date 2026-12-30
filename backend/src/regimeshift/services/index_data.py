"""Informational cash-index values. This is NOT a market/execution provider.

Yahoo's public chart endpoint is unofficial and can be delayed/rate limited.
Never pass this adapter into the scanner, council, risk gate or order adapters.
"""

import math
from concurrent.futures import Future
from datetime import UTC, datetime, time, timedelta
from threading import Lock
from time import monotonic
from urllib.parse import quote

import httpx

from regimeshift.config import Settings
from regimeshift.domain.models import ChartSnapshot, LiveMarketTick, PricePoint
from regimeshift.domain.scanner_diagnostics import NEW_YORK

INDEX_SYMBOLS = {"SPX": "^GSPC", "VIX": "^VIX", "NDX": "^NDX", "DJI": "^DJI", "RUT": "^RUT"}
INDEX_ONLY = {*INDEX_SYMBOLS, "XSP", "DJX"}
SOURCE = "Yahoo Finance cash index · delayed/unverified timing · informational only"
_cache: dict[tuple[str, str], tuple[float, dict]] = {}
_inflight: dict[tuple[str, str], Future] = {}
_lock = Lock()


def normalize_index(symbol: str) -> str:
    return "SPX" if symbol.upper() == "SPXW" else symbol.upper()


def is_cash_index(symbol: str) -> bool:
    return normalize_index(symbol) in INDEX_ONLY


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def validate_payload(payload: dict, symbol: str) -> dict:
    chart = payload.get("chart") or {}
    results = chart.get("result") or []
    if chart.get("error") or len(results) != 1:
        raise ValueError("Index provider returned no matching data")
    result = results[0]
    meta = result.get("meta") or {}
    if meta.get("symbol") != INDEX_SYMBOLS[symbol] or meta.get("instrumentType") != "INDEX":
        raise ValueError("Index provider identity mismatch; no stock/ETF substitution")
    if meta.get("currency") != "USD":
        raise ValueError("Unexpected index units")
    return result


def _download(symbol: str, interval: str) -> dict:
    response = httpx.get(
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        + quote(INDEX_SYMBOLS[symbol], safe=""),
        params={"interval": interval, "range": {"1m": "7d", "5m": "60d", "1d": "2y"}[interval]},
        headers={"User-Agent": "RegimeShiftResearch/0.1"},
        timeout=15,
    )
    response.raise_for_status()
    return validate_payload(response.json(), symbol)


def _read(settings: Settings, symbol: str, interval: str) -> dict:
    if settings.index_data_mode != "yahoo_research":
        raise ValueError("Informational index feed is disabled")
    if symbol not in INDEX_SYMBOLS:
        raise ValueError("No matching cash-index feed configured for this symbol")
    key = (symbol, interval)
    with _lock:
        cached = _cache.get(key)
        if cached and monotonic() - cached[0] < 60:
            return cached[1]
        future = _inflight.get(key)
        owner = future is None
        if owner:
            future = Future()
            _inflight[key] = future
    if not owner:
        return future.result(timeout=20)
    try:
        data = _download(symbol, interval)
        data["_received_at"] = datetime.now(UTC)
        with _lock:
            _cache[key] = (monotonic(), data)
        future.set_result(data)
        return data
    except Exception as error:
        # Expired data is never re-stamped or silently served after a failure.
        with _lock:
            _cache.pop(key, None)
        future.set_exception(error)
        raise
    finally:
        with _lock:
            _inflight.pop(key, None)


def parse_bars(result: dict, interval: str, now: datetime) -> list[PricePoint]:
    times = result.get("timestamp") or []
    quotes = (result.get("indicators") or {}).get("quote") or []
    if len(quotes) != 1:
        raise ValueError("Missing index OHLC")
    columns = quotes[0]
    if any(len(columns.get(k, [])) != len(times) for k in ("open", "high", "low", "close")):
        raise ValueError("Index OHLC arrays do not match timestamps")
    output = {}
    for i, raw in enumerate(times):
        stamp = _number(raw)
        if stamp is None:
            continue
        ts = datetime.fromtimestamp(stamp, UTC)
        opened, high, low, closed = [
            _number(columns[k][i]) for k in ("open", "high", "low", "close")
        ]
        if (
            any(v is None or v <= 0 for v in (opened, high, low, closed))
            or not low <= min(opened, closed) <= max(opened, closed) <= high
        ):
            continue
        local = ts.astimezone(NEW_YORK)
        # Skip quote-only tail points (e.g. 16:00) and nonregular index updates.
        if (
            ts > now
            or local.weekday() >= 5
            or (interval != "1d" and not time(9, 30) <= local.time() < time(16))
        ):
            continue
        if ts in output:
            raise ValueError("Duplicate index bar timestamp")
        output[ts] = PricePoint(
            timestamp=ts, open=opened, high=high, low=low, close=closed, volume=0
        )
    if not output:
        raise ValueError("No valid cash-index candles available")
    return [output[t] for t in sorted(output)]


def aggregate_index_bars(bars: list[PricePoint], minutes: int, base: int, now: datetime):
    """Session-open aligned; discard incomplete/gapped buckets, preserve short final bars."""
    groups = {}
    for bar in bars:
        day = bar.timestamp.astimezone(NEW_YORK).date()
        opened = datetime.combine(day, time(9, 30), NEW_YORK)
        closed = datetime.combine(day, time(16), NEW_YORK)
        offset = int((bar.timestamp - opened).total_seconds() // 60)
        start = opened + timedelta(minutes=(offset // minutes) * minutes)
        end = min(start + timedelta(minutes=minutes), closed)
        groups.setdefault((start, end), []).append(bar)
    output, ends = [], []
    for (start, end), rows in sorted(groups.items()):
        expected = [
            start + timedelta(minutes=i)
            for i in range(0, int((end - start).total_seconds() / 60), base)
        ]
        if [r.timestamp for r in rows] != expected or end > now:
            continue
        output.append(
            PricePoint(
                timestamp=start,
                open=rows[0].open,
                high=max(r.high for r in rows),
                low=min(r.low for r in rows),
                close=rows[-1].close,
                volume=0,
            )
        )
        ends.append(end)
    return output, ends


def get_index_chart(settings: Settings, symbol: str, timeframe: str, limit: int) -> ChartSnapshot:
    symbol = normalize_index(symbol)
    now = datetime.now(UTC)
    interval = "1d" if timeframe == "1Day" else "1m" if timeframe == "1Min" else "5m"
    result = _read(settings, symbol, interval)
    # Cached provisional candles do not become completed merely as wall time passes.
    cutoff = min(now, result.get("_received_at", now))
    bars = parse_bars(result, interval, cutoff)
    if interval == "1d":
        bars = [
            b
            for b in bars
            if b.timestamp.astimezone(NEW_YORK).date() < now.astimezone(NEW_YORK).date()
        ]
        ends = [
            datetime.combine(b.timestamp.astimezone(NEW_YORK).date(), time(16), NEW_YORK)
            for b in bars
        ]
    else:
        minutes = int(timeframe.removesuffix("Min"))
        bars, ends = aggregate_index_bars(bars, minutes, 1 if interval == "1m" else 5, cutoff)
    if not bars:
        raise ValueError("No completed index candles available for this timeframe")
    return ChartSnapshot(
        symbol=symbol,
        timeframe=timeframe,
        generated_at=now,
        source=SOURCE,
        bars=bars[-limit:],
        bar_ends=ends[-limit:],
        asset_class="index",
        volume_available=False,
        informational_only=True,
        notes=[
            "Actual cash-index values, not an ETF or rescaled futures proxy.",
            "Unofficial public endpoint; delivery timing/continuity are unverified.",
            "No cash-index trade volume: volume studies and entry alerts are disabled.",
            "History uses the received window; missing candles are not fabricated.",
        ],
    )


def get_index_level(settings: Settings, symbol: str) -> LiveMarketTick:
    symbol = normalize_index(symbol)
    meta = _read(settings, symbol, "5m")["meta"]
    price, stamp = _number(meta.get("regularMarketPrice")), _number(meta.get("regularMarketTime"))
    now = datetime.now(UTC)
    if price is None or price <= 0 or stamp is None:
        raise ValueError("Index level/timestamp unavailable")
    as_of = datetime.fromtimestamp(stamp, UTC)
    if as_of > now + timedelta(seconds=60) or now - as_of > timedelta(days=4):
        raise ValueError("Index level is stale or has an invalid timestamp")
    return LiveMarketTick(
        symbol=symbol,
        as_of=as_of,
        price=price,
        source=SOURCE,
        kind="index_level",
        informational_only=True,
    )
