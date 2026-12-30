"""Read-only quote cache; two upstream jobs, independent of all execution paths."""

import sqlite3
from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Lock
from time import monotonic

from regimeshift.config import Settings
from regimeshift.domain.opportunities import HorizonComparison
from regimeshift.domain.volatility_lens import lens
from regimeshift.services.iv_history import record_iv
from regimeshift.services.live_tape import get_live_tick
from regimeshift.services.opportunity_board import LOCK as BOARD_LOCK, STATES, credential_key
from regimeshift.services.opportunity_data import NY
from regimeshift.services.options_data import build_options_provider

POOL = ThreadPoolExecutor(max_workers=2, thread_name_prefix="horizon-research")
LOCK = Lock()
CACHE: OrderedDict[tuple[str, str], tuple[float, HorizonComparison]] = OrderedDict()
INFLIGHT: dict[tuple[str, str], Future] = {}


def _load(settings: Settings, symbol: str) -> HorizonComparison:
    tick = get_live_tick(settings, symbol)
    result = build_options_provider(settings).get_research_horizons(
        symbol, tick.price, datetime.now(UTC)
    )
    result.underlying_at = tick.as_of
    if settings.market_data_mode.lower() == "alpaca":
        now = datetime.now(UTC)
        # A missing session must never silently substitute an older close.
        today = now.astimezone(NY).date()
        with BOARD_LOCK:
            state = STATES.get(credential_key(settings))
            dates = [s.date for s in state.sessions if s.date < today][-21:] if state else []
            prices = (
                {p.timestamp.astimezone(NY).date(): p.close for p in state.daily.get(symbol, [])}
                if state
                else {}
            )
        closes = []
        if dates and (today - dates[-1]).days <= 5:
            for day in reversed(dates):
                if day not in prices:
                    break
                closes.append((day, prices[day]))
        result.volatility = lens(result, closes, now)
        try:
            record_iv(result.volatility, symbol, now)
        except (OSError, sqlite3.Error):
            result.volatility.note += " · IV history unavailable"
    return result


def _complete(key: tuple[str, str], future: Future) -> None:
    """Release capacity even when every waiting HTTP request has timed out."""
    try:
        result = future.result()
    except Exception:
        result = None
    with LOCK:
        if INFLIGHT.get(key) is future:
            INFLIGHT.pop(key, None)
        if result is not None:
            CACHE[key] = (monotonic(), result)
            CACHE.move_to_end(key)
            while len(CACHE) > 128:
                CACHE.popitem(last=False)


def get_horizon_research(settings: Settings, symbol: str) -> HorizonComparison:
    key = (credential_key(settings), symbol)
    with LOCK:
        cached = CACHE.get(key)
        if cached and monotonic() - cached[0] < 30:
            CACHE.move_to_end(key)
            return cached[1].model_copy(deep=True)
        future = INFLIGHT.get(key)
        created = future is None
        if future is None:
            if len(INFLIGHT) >= 24:
                raise ValueError("Options research capacity reached")
            future = POOL.submit(_load, settings, symbol)
            INFLIGHT[key] = future
    if created:
        # Register outside LOCK: an already-finished Future invokes immediately.
        future.add_done_callback(lambda completed: _complete(key, completed))
    return future.result(timeout=45).model_copy(deep=True)
