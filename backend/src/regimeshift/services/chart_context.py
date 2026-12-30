"""Ticker-keyed read-only overlays. No council, risk approval, or order adapter."""

import hashlib
from collections import OrderedDict
from concurrent.futures import Future
from datetime import UTC, datetime, timedelta
from threading import Lock
from time import monotonic

from regimeshift.config import Settings
from regimeshift.domain.models import ChartContextSnapshot, OvernightRange
from regimeshift.domain.overnight import observed_overnight_range
from regimeshift.domain.scanner_diagnostics import NEW_YORK, aware
from regimeshift.domain.swing import SwingEngine
from regimeshift.services.index_data import get_index_chart, get_index_level, is_cash_index
from regimeshift.services.market_data import build_market_data_provider
from regimeshift.services.options_data import build_options_provider
from regimeshift.services.workbook_gex import read_workbook_gex, workbook_revision

_cache: OrderedDict[tuple[str, str, str], tuple[float, ChartContextSnapshot]] = OrderedDict()
_inflight: dict[tuple[str, str, str], Future[ChartContextSnapshot]] = {}
_lock = Lock()
CACHE_SECONDS = 60
MAX_CACHE_KEYS = 64


def build_chart_context(settings: Settings, symbol: str) -> ChartContextSnapshot:
    now = datetime.now(UTC)
    if is_cash_index(symbol):
        workbook = None
        notes = [
            "Cash-index prices use an informational Yahoo feed with delayed/unverified timing. "
            "This feed does not authorize scanner alerts, council reviews or orders.",
            "Index GEX requires a separate matching option chain or the saved SPX workbook; "
            "none is inferred from price candles.",
        ]
        spot = spot_as_of = swing = swing_as_of = structural = iv_levels = None
        if settings.index_data_mode == "yahoo_research":
            try:
                tick = get_index_level(settings, symbol)
                spot, spot_as_of = tick.price, tick.as_of
                notes.append(tick.source)
            except Exception:
                notes.append("Index level unavailable; no ETF or demo price is substituted.")
            try:
                completed = get_index_chart(settings, symbol, "1Day", 60).bars
                if now - aware(completed[-1].timestamp) > timedelta(days=4):
                    raise ValueError("Daily index history is stale")
                swing = SwingEngine().assess(completed)
                swing_as_of = completed[-1].timestamp
                from regimeshift.domain.levels import (
                    calculate_iv_levels,
                    calculate_structural_levels,
                )

                structural = calculate_structural_levels(completed)
                structural.session_vwap = None
                iv_levels = calculate_iv_levels(
                    spot or completed[-1].close, None, daily_bars=completed
                )
            except Exception:
                notes.append(
                    "Daily index structure unavailable; workbook levels remain independent."
                )
        if symbol == "SPX" and settings.professor_gex_workbook:
            try:
                workbook = read_workbook_gex(settings.professor_gex_workbook, now)
            except Exception:
                notes.append(
                    "Saved workbook profile unavailable or invalid. RunGammaProfile "
                    "successfully and Save the repair copy, then refresh overlays."
                )
        elif symbol == "SPX":
            notes.append("Local professor workbook bridge is disabled.")
        else:
            notes.append("The professor workbook applies only to SPX.")
        return ChartContextSnapshot(
            symbol=symbol,
            generated_at=now,
            status="partial" if workbook or swing or spot else "unavailable",
            underlying_price=spot,
            spot_as_of=spot_as_of,
            swing=swing,
            swing_as_of=swing_as_of,
            structural_levels=structural,
            iv_levels=iv_levels,
            workbook_gex=workbook,
            notes=notes,
            overnight=OvernightRange(
                source=f"No {symbol} overnight feed connected",
                note="The daily SPX/SPXW workbook contains option snapshots, "
                "not overnight OHLC. No ES/SPY proxy is substituted.",
            ),
        )
    market = build_market_data_provider(settings)
    notes = [
        "Read-only overlays; changing ticker does not run the council or place orders.",
        "GEX is a signed calls-minus-puts positioning proxy, not observed dealer inventory.",
        "Options Greek/OI timestamps are not verified; retrieved-at is not quote freshness.",
        "Alpaca GEX sample: up to 45 DTE, strikes within ±15% of spot; "
        "hedge wall is not zero gamma.",
    ]
    swing = micro = spot = spot_as_of = swing_as_of = None
    try:
        bars = market.get_chart_history(symbol, "1Day", 60)
        completed = sorted(
            (
                bar
                for bar in bars
                if aware(bar.timestamp).astimezone(NEW_YORK).date()
                < now.astimezone(NEW_YORK).date()
            ),
            key=lambda bar: bar.timestamp,
        )
        if not completed or now - aware(completed[-1].timestamp) > timedelta(days=4):
            raise ValueError("Daily history is stale or missing")
        swing = SwingEngine().assess(completed)
        swing_as_of = completed[-1].timestamp
    except Exception:
        notes.append("Swing levels unavailable: daily history is missing, stale, or insufficient.")
    try:
        tick = market.get_live_tick(symbol)
        if tick.symbol.upper() != symbol:
            raise ValueError("Spot ticker mismatch")
        age = now - aware(tick.as_of)
        if age > timedelta(days=4) or age < -timedelta(seconds=60):
            raise ValueError("Spot timestamp is invalid or stale")
        spot, spot_as_of = tick.price, tick.as_of
        micro = build_options_provider(settings).get_assessment(symbol, spot)
        if micro.underlying_symbol.upper() != symbol or micro.status == "unavailable":
            micro = None
            notes.append(
                "GEX unavailable: matching option Greeks and open interest are insufficient."
            )
    except Exception:
        micro = None
        notes.append(
            "GEX unavailable: spot or option data request failed. No prior ticker is substituted."
        )
    volume_profile = None
    structural = None
    try:
        if completed:
            from regimeshift.domain.levels import (
                calculate_structural_levels,
                calculate_volume_profile,
            )

            volume_profile = calculate_volume_profile(completed)
            structural = calculate_structural_levels(completed)
    except Exception:
        notes.append("Volume profile or structural levels calculation failed.")

    iv_levels = None
    if spot and micro and micro.average_iv:
        try:
            from regimeshift.domain.levels import calculate_iv_levels

            iv_levels = calculate_iv_levels(
                spot, micro.average_iv, dte=7, daily_bars=completed if completed else None
            )
        except Exception:
            notes.append("IV levels calculation failed.")

    overnight = OvernightRange(
        source="No extended-hours feed connected",
        note="Overnight range requires actual extended-hours bars.",
    )
    if settings.market_data_mode.lower() == "alpaca":
        try:
            overnight = observed_overnight_range(
                market.get_chart_history(symbol, "1Min", 2000), now
            )
        except Exception:
            notes.append("Observed extended-hours range unavailable; no range is invented.")

    status = (
        "available"
        if swing is not None and micro is not None
        else "partial"
        if swing is not None or micro is not None
        else "unavailable"
    )
    return ChartContextSnapshot(
        symbol=symbol,
        generated_at=now,
        status=status,
        underlying_price=spot,
        spot_as_of=spot_as_of,
        swing=swing,
        swing_as_of=swing_as_of,
        options_microstructure=micro,
        iv_levels=iv_levels,
        volume_profile=volume_profile,
        structural_levels=structural,
        overnight=overnight,
        notes=notes,
    )


def get_chart_context(settings: Settings, symbol: str) -> ChartContextSnapshot:
    symbol = symbol.upper()
    if symbol == "SPXW":
        symbol = "SPX"
    # Credentials never enter a response or a disk cache. Scope by entitlement
    # so a demo/other-account response cannot be reused for this viewer.
    identity = hashlib.sha256(
        f"{settings.alpaca_api_key}:{settings.alpaca_secret_key.get_secret_value()}".encode()
    ).hexdigest()
    if is_cash_index(symbol):
        identity += settings.index_data_mode
    # A saved workbook change invalidates the context immediately, including failures.
    if symbol == "SPX":
        identity += hashlib.sha256(settings.professor_gex_workbook.encode()).hexdigest()
        identity += workbook_revision(settings.professor_gex_workbook)
    key = (settings.market_data_mode.lower(), identity, symbol)
    with _lock:
        cached = _cache.get(key)
        if cached and monotonic() - cached[0] < CACHE_SECONDS:
            _cache.move_to_end(key)
            return cached[1].model_copy(deep=True)
        future = _inflight.get(key)
        owner = future is None
        if owner:
            if len(_inflight) >= 16:
                raise TimeoutError("Chart context capacity reached")
            future = Future()
            _inflight[key] = future
    if not owner:
        return future.result(timeout=30).model_copy(deep=True)
    try:
        result = build_chart_context(settings, symbol)
        with _lock:
            _cache[key] = (monotonic(), result)
            _cache.move_to_end(key)
            while len(_cache) > MAX_CACHE_KEYS:
                _cache.popitem(last=False)
        future.set_result(result)
        return result.model_copy(deep=True)
    except Exception as error:
        future.set_exception(error)
        raise
    finally:
        with _lock:
            _inflight.pop(key, None)
