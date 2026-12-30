"""Demand-driven, credential-isolated snapshots; bounded background warm-up."""

import hashlib
import threading
import time
from bisect import bisect_left
from collections import deque
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from statistics import mean

from regimeshift.config import Settings
from regimeshift.domain.models import PricePoint
from regimeshift.domain.mtf_scanner import (
    IndicatorSeed,
    aggregate,
    aggregate_frames,
    prepare_history,
    scan_symbol,
)
from regimeshift.domain.opportunities import (
    TIMEFRAMES,
    FrameReading,
    Opportunity,
    OpportunityBoard,
    ResearchBar,
    SwingSnapshot,
    Timeframe,
)
from regimeshift.domain.swings import swings
from regimeshift.domain.tactical import MarketInputs, closes, tactical
from regimeshift.services.opportunity_data import (
    ETF_RESERVES,
    NY,
    AlpacaResearchData,
    ResearchDataProvider,
    build_research_data,
)
from regimeshift.services.tactical_market import load_market

POOL = ThreadPoolExecutor(max_workers=2, thread_name_prefix="research-board")
LOCK = threading.RLock()


def credential_key(settings: Settings) -> str:
    value = ":".join(
        (
            settings.market_data_mode,
            settings.alpaca_api_key,
            settings.alpaca_secret_key.get_secret_value(),
        )
    )
    return hashlib.sha256(value.encode()).hexdigest()


def select_universe(
    assets: list[dict],
    daily: dict[str, list[PricePoint]],
    now: datetime,
    limit: int = 100,
    *,
    min_dollar_volume: float = 100_000_000,
) -> list[tuple[dict, float]]:
    qualified = []
    for asset in assets:
        points = [
            p
            for p in daily.get(asset["symbol"], [])
            if p.timestamp.astimezone(NY).date() < now.astimezone(NY).date()
        ]
        if len(points) < 20 or points[-1].close < 5:
            continue
        adv = mean(p.close * p.volume for p in points[-20:])
        if adv >= min_dollar_volume:
            qualified.append((asset, adv))
    qualified.sort(key=lambda row: (-row[1], row[0]["symbol"]))
    reserved = [row for row in qualified if row[0]["symbol"] in ETF_RESERVES]
    chosen = (reserved + [row for row in qualified if row not in reserved])[:limit]
    return sorted(chosen, key=lambda row: (-row[1], row[0]["symbol"]))


@dataclass
class BoardState:
    provider: ResearchDataProvider
    snapshot: OpportunityBoard
    last_demand: float = field(default_factory=time.monotonic)
    future: Future | None = None
    updated: float = 0
    session_date: object = None
    selected: list = field(default_factory=list)
    sessions: list = field(default_factory=list)
    daily: dict = field(default_factory=dict)
    daily_through: datetime | None = None
    market: MarketInputs = field(default_factory=MarketInputs)
    market_retry: float = float("inf")
    minutes: dict = field(default_factory=dict)
    quarters: dict = field(default_factory=dict)
    history: dict[str, dict[Timeframe, tuple[list[ResearchBar], IndicatorSeed | None]]] = field(
        default_factory=dict
    )
    items: dict = field(default_factory=dict)
    failures: dict = field(default_factory=dict)
    retry_after: float = 0


STATES: dict[str, BoardState] = {}


def _timestamp(p: PricePoint) -> datetime:
    return p.timestamp


def merge_points(previous: list[PricePoint], incoming: list[PricePoint]) -> list[PricePoint]:
    """Previous is already sorted and unique. Reconcile only the overlapping tail."""
    if not incoming:
        return previous
    cut = bisect_left(previous, min(p.timestamp for p in incoming), key=_timestamp)
    merged = {p.timestamp: p for p in previous[cut:]}
    merged.update({p.timestamp: p for p in incoming})
    return previous[:cut] + [merged[t] for t in sorted(merged)]


def _scan_asset(
    state: BoardState,
    asset: dict,
    adv: float,
    minute_updates: list[PricePoint],
    quarter_updates: list[PricePoint],
    now: datetime,
) -> Opportunity:
    symbol = asset["symbol"]
    midnight = now.astimezone(NY).replace(hour=0, minute=0, second=0, microsecond=0)
    history = state.history.setdefault(symbol, {})
    tapes = {"1D": aggregate(state.daily[symbol], state.sessions, "1D", now=now)}
    seeds = {}
    for store, updates, source, frames in (
        (state.minutes, minute_updates, 1, ("1m", "5m")),
        (state.quarters, quarter_updates, 15, ("15m", "30m", "1h", "2h", "4h")),
    ):
        previous = store.get(symbol, [])
        points = merge_points(previous, updates)
        cut = bisect_left(points, midnight, key=_timestamp)
        # Near the open, overlapping requests may repeat the previous close.
        # Invalidate all affected intervals together before publishing corrections.
        if any(f in history for f in frames) and any(p.timestamp < midnight for p in updates):
            old_cut = bisect_left(previous, midnight, key=_timestamp)
            if old_cut != cut or previous[:old_cut] != points[:cut]:
                for frame in frames:
                    history.pop(frame, None)
        store[symbol] = points
        if any(frame not in history for frame in frames):
            past = aggregate_frames(points[:cut], state.sessions, frames, source, now=midnight)
            for frame in frames:
                history[frame] = prepare_history(past.pop(frame), frame)
        today = aggregate_frames(points[cut:], state.sessions, frames, source, now=now)
        for frame in frames:
            prior, seed = history[frame]
            if seed:
                seeds[frame] = seed
            tapes[frame] = prior + today[frame]
    item = scan_symbol(
        symbol,
        asset["name"],
        tapes,
        state.sessions,
        now,
        state.items[symbol].events,
        adv,
        seeds=seeds,
    )
    item.tactical = state.items[symbol].tactical
    return item


def publish(state: BoardState, now: datetime, warming: bool = False):
    with LOCK:
        opportunities = [item.model_copy(deep=True) for item in state.items.values()]
        opportunities.sort(
            key=lambda o: (o.headline is not None, o.active_aligned, o.average_dollar_volume),
            reverse=True,
        )
        state.snapshot = OpportunityBoard(
            generated_at=now,
            evaluated_at=now,
            source=state.provider.source,
            session_open=any(s.open <= now < s.close for s in state.sessions),
            status="warming" if warming else "partial" if state.failures else "ready",
            discovered_count=state.snapshot.discovered_count,
            selected_count=len(state.selected),
            warmed_count=sum(any(f.health == "ready" for f in o.frames) for o in opportunities),
            unavailable_count=len(state.failures),
            opportunities=opportunities,
            notes=[
                "Research only · no order authorization",
                "At most 100 liquid optionable names; not whole-market coverage",
                "has_options is a discovery hint; listed contract evidence is verified separately",
                "Demand-driven while visible; no unattended scanner",
                "Thresholds are unvalidated research defaults; OFF is distinct from unknown",
            ]
            + (
                ["Some tapes failed; original timestamps retained and data health marked"]
                if state.failures
                else []
            ),
        )


def _prefetch(state, batches, fetch):
    """Bound queued responses and keep all board mutations on the refresh thread."""
    pending = deque()
    batches = iter(batches)
    with ThreadPoolExecutor(max_workers=3, thread_name_prefix="research-data") as pool:
        while True:
            if time.monotonic() - state.last_demand > 300:
                for _, job in pending:
                    job.cancel()
                return
            while len(pending) < 3:
                batch = next(batches, None)
                if batch is None:
                    break
                pending.append((batch, pool.submit(fetch, batch)))
            if not pending:
                return
            yield pending.popleft()


def _fetch_tapes(state, batch, now):
    symbols = [a["symbol"] for a, _ in batch]
    warm = not all(state.minutes.get(s) and state.quarters.get(s) for s in symbols)
    minute_start = (
        now - timedelta(days=36)
        if warm
        else min(state.minutes[s][-1].timestamp for s in symbols) - timedelta(minutes=2)
    )
    quarter_start = (
        now - timedelta(days=110)
        if warm
        else min(state.quarters[s][-1].timestamp for s in symbols) - timedelta(minutes=30)
    )
    return (
        state.provider.bars(symbols, "1Min", minute_start, now),
        state.provider.bars(symbols, "15Min", quarter_start, now),
    )


def _load_daily(state: BoardState, assets: list[dict], now: datetime, days: int):
    # A forming daily print received in the morning must never become a close
    # merely because the exchange has since closed.
    end = _latest_close(state.sessions, now)
    if end is None:
        raise ValueError("Missing exchange calendar")

    def fetch_daily(batch):
        return state.provider.bars(
            [a["symbol"] for a in batch], "1Day", now - timedelta(days=days), end
        )

    groups = (assets[i : i + 200] for i in range(0, len(assets), 200))
    for _, job in _prefetch(state, groups, fetch_daily):
        state.daily.update(job.result())


def _latest_close(sessions, now):
    return max((s.close for s in sessions if s.close <= now), default=None)


def _publish_swings(state: BoardState, now: datetime):
    # Daily inputs are shared across tickers and reused by subsequent intraday passes.
    end = _latest_close(state.sessions, now)
    state.market = load_market(state.provider, state.sessions, now)
    state.market_retry = float("inf")
    if (
        end
        and isinstance(state.provider, AlpacaResearchData)
        and (
            end.date() not in state.market.vix
            or end.date() not in state.market.rvx
            or not state.market.regimes.get(end.date())
            or all(x is None for x in state.market.regimes[end.date()].breadth.values())
        )
    ):
        state.market_retry = time.monotonic() + 300
    for symbol, item in state.items.items():
        daily = aggregate(state.daily.get(symbol, []), state.sessions, "1D", now=now)
        item.swings = swings(daily, state.sessions, now)
        item.tactical = tactical(closes(daily, state.sessions), state.sessions, now, state.market)
    state.daily_through = _latest_close(state.sessions, now)


def refresh(state: BoardState, daily_only: bool = False):
    now = datetime.now(UTC)
    try:
        new_session = state.session_date != now.astimezone(NY).date()
        if new_session:
            assets = state.provider.assets()
            state.updated = 0
            state.history.clear()
            state.sessions = state.provider.calendar(
                (now - timedelta(days=210)).date(), (now + timedelta(days=14)).date()
            )
            state.daily, state.minutes, state.quarters, state.items, state.failures = (
                {},
                {},
                {},
                {},
                {},
            )
            state.snapshot.discovered_count = len(assets)

            # Ranking only consumes 20 prior daily bars. Preserve the old window
            # for thin tapes, then fetch full histories for finalists alone.
            broad = len(assets) > 200
            _load_daily(state, assets, now, 45 if broad else 205)
            if time.monotonic() - state.last_demand > 300:
                return
            if broad:
                sparse = [a for a in assets if len(state.daily.get(a["symbol"], [])) <= 21]
                _load_daily(state, sparse, now, 205)
                if time.monotonic() - state.last_demand > 300:
                    return
            state.selected = select_universe(assets, state.daily, now)
            if broad:
                extended = {a["symbol"] for a in sparse}
                _load_daily(
                    state, [a for a, _ in state.selected if a["symbol"] not in extended], now, 205
                )
                if time.monotonic() - state.last_demand > 300:
                    return
            state.items = {
                a["symbol"]: Opportunity(
                    symbol=a["symbol"],
                    name=a["name"],
                    average_dollar_volume=adv,
                    frames=[FrameReading(timeframe=f) for f in TIMEFRAMES],
                )
                for a, adv in state.selected
            }
            _publish_swings(state, now)
            if not daily_only:
                publish(state, now, warming=True)
            state.session_date = now.astimezone(NY).date()
        elif state.daily_through != _latest_close(state.sessions, now):
            _load_daily(state, [a for a, _ in state.selected], now, 205)
            if time.monotonic() - state.last_demand > 300:
                return
            _publish_swings(state, now)
        elif time.monotonic() >= state.market_retry:
            _publish_swings(state, now)
        if daily_only:
            # Preserve the actual intraday clock when changing session or refreshing daily.
            state.updated = 0
            for item in state.items.values():
                item.events = []
                item.headline = item.headline_event_id = None
                item.frames = [FrameReading(timeframe=f) for f in TIMEFRAMES]
            publish(state, now)
            return
        # Start two leaders early so a full page of history need not finish
        # before the first usable results appear. Coalesce short refreshes.
        complete = all(
            state.minutes.get(a["symbol"]) and state.quarters.get(a["symbol"])
            for a, _ in state.selected
        )
        if (
            complete
            and state.selected
            and all(
                max(store[a["symbol"]][-1].timestamp for a, _ in state.selected)
                - min(store[a["symbol"]][-1].timestamp for a, _ in state.selected)
                <= timedelta(hours=1)
                for store in (state.minutes, state.quarters)
            )
        ):
            batches = [state.selected]
        else:
            first = 2 if new_session and len(state.selected) > 10 else 0
            batches = [state.selected[:first]] if first else []
            batches.extend(
                state.selected[i : i + 10] for i in range(first, len(state.selected), 10)
            )
        processed = 0
        for batch, job in _prefetch(state, batches, lambda group: _fetch_tapes(state, group, now)):
            for asset, adv in batch:
                symbol = asset["symbol"]
                try:
                    minute_data, quarter_data = job.result()
                    state.items[symbol] = _scan_asset(
                        state,
                        asset,
                        adv,
                        minute_data.get(symbol, []),
                        quarter_data.get(symbol, []),
                        now,
                    )
                    state.failures.pop(symbol, None)
                except Exception:
                    state.failures[symbol] = "Research tape refresh unavailable"
                    for reading in state.items[symbol].frames:
                        reading.health, reading.reason = (
                            "stale",
                            "Research tape refresh unavailable",
                        )
                    for event in state.items[symbol].events:
                        event.alert_eligible = False
            processed += len(batch)
            if processed < len(state.selected):
                publish(state, now, warming=new_session)
        if processed < len(state.selected):
            return
        state.updated = time.monotonic()
        publish(state, now)
    except Exception:
        with LOCK:
            state.retry_after = time.monotonic() + 30
            state.snapshot.status = "unavailable"
            state.snapshot.notes = ["Research data unavailable; retrying with bounded backoff"]


def get_opportunity_board(settings: Settings, daily_only: bool = False) -> OpportunityBoard:
    now, key = datetime.now(UTC), credential_key(settings)
    with LOCK:
        state = STATES.get(key)
        if state is None:
            if len(STATES) >= 8:
                idle = [
                    k
                    for k, s in STATES.items()
                    if time.monotonic() - s.last_demand > 300
                    and (s.future is None or s.future.done())
                ]
                if not idle:
                    raise ValueError("Research scanner capacity reached")
                removed = STATES.pop(idle[0])
                if hasattr(removed.provider, "close"):
                    removed.provider.close()
            provider = build_research_data(settings)
            state = BoardState(
                provider=provider,
                snapshot=OpportunityBoard(
                    generated_at=now, evaluated_at=now, source=provider.source
                ),
            )
            STATES[key] = state
        resumed = time.monotonic() - state.last_demand > 300
        state.last_demand = time.monotonic()
        if resumed:
            state.snapshot.status = "warming"
            for item in state.items.values():
                for event in item.events:
                    event.alert_eligible = False
        session_open = any(s.open <= now < s.close for s in state.sessions)
        latest_close = _latest_close(state.sessions, now)
        needs_refresh = (
            (not daily_only and (session_open or not state.updated))
            or latest_close != state.daily_through
            or time.monotonic() >= state.market_retry
            or state.session_date != now.astimezone(NY).date()
            or resumed
            or state.snapshot.status in ("warming", "unavailable")
        )
        if (
            needs_refresh
            and (state.future is None or state.future.done())
            and time.monotonic() >= state.retry_after
            and (time.monotonic() - state.updated >= 15 or resumed)
        ):
            state.future = POOL.submit(refresh, state, daily_only)
            if not daily_only and not state.updated:
                state.snapshot.status = "warming"
        result = state.snapshot.model_copy(deep=True)
        result.session_open = session_open
        for item in result.opportunities:
            if item.tactical and (
                item.tactical.as_of != latest_close or now - item.tactical.as_of > timedelta(days=7)
            ):
                item.tactical = None
            if latest_close and any(
                s.health == "ready" and s.as_of != latest_close for s in item.swings
            ):
                item.swings = [
                    s.model_copy(
                        update={
                            "state": "unavailable",
                            "health": "stale",
                            "direction": "neutral",
                            "trigger": None,
                            "invalidation": None,
                            "change_pct": None,
                            "close": None,
                            "reason": "Waiting for the latest daily close",
                        }
                    )
                    for s in item.swings
                ]
            for event in item.events:
                if event.validity == "active" and now >= event.expires_at:
                    event.validity, event.validity_reason = "expired", "Research window expired"
                    event.alert_eligible = False
            for reading in item.frames:
                if reading.event_id and not any(
                    e.id == reading.event_id and e.validity == "active" for e in item.events
                ):
                    reading.state, reading.event_id = "off", None
            if not any(
                e.id == item.headline_event_id
                and e.validity == "active"
                and any(r.timeframe == e.timeframe and r.health == "ready" for r in item.frames)
                for e in item.events
            ):
                item.headline, item.headline_event_id, item.active_aligned = None, None, 0
                item.alignment = "off"
            desired = "bullish" if item.headline == "call" else "bearish"
            item.active_aligned = (
                sum(
                    r.state == f"confirmed_{item.headline}" and r.health == "ready"
                    for r in item.frames
                )
                if item.headline
                else 0
            )
            item.supporting = (
                sum(
                    r.state == "off" and r.health == "ready" and r.bias == desired
                    for r in item.frames
                )
                if item.headline
                else 0
            )
            item.off = sum(r.state == "off" and r.health == "ready" for r in item.frames)
            item.unknown = sum(r.health != "ready" for r in item.frames)
        return result


def get_swing_snapshot(settings: Settings, symbol: str) -> SwingSnapshot:
    """One equity or ETF, even outside the liquidity-ranked board."""
    now = datetime.now(UTC)
    with LOCK:
        state = STATES.get(credential_key(settings))
        sessions = list(state.sessions) if state else []
        daily = list(state.daily.get(symbol, [])) if state else []
        source = state.provider.source if state else ""
        market = (
            state.market
            if state and state.daily_through and state.daily_through == _latest_close(sessions, now)
            else None
        )
    bars = aggregate(daily, sessions, "1D", now=now)
    if len(bars) < 127 or bars[-1].end != _latest_close(sessions, now) or market is None:
        provider = build_research_data(settings)
        try:
            source = provider.source
            start = now - timedelta(days=205)
            sessions = provider.calendar(start.date(), now.date())
            end = _latest_close(sessions, now)
            if not end:
                raise ValueError("Missing exchange calendar")
            data = provider.bars([symbol], "1Day", start, end)
            bars = aggregate(data.get(symbol, []), sessions, "1D", now=now)
            if market is None:
                market = load_market(provider, sessions, now)
        finally:
            if hasattr(provider, "close"):
                provider.close()
    return SwingSnapshot(
        symbol=symbol,
        source=source,
        generated_at=now,
        as_of=bars[-1].end if bars else None,
        swings=swings(bars, sessions, now),
        tactical=tactical(closes(bars, sessions), sessions, now, market),
    )


def research_symbol_allowed(settings: Settings, symbol: str) -> bool:
    with LOCK:
        state = STATES.get(credential_key(settings))
        return bool(state and (symbol in state.items or symbol in state.daily))


def research_chart(settings: Settings, symbol: str, timeframe: str, limit: int):
    """Calendar-anchored, completed RTH bars matching the research scanner."""
    names = dict(
        zip(
            ("1Min", "5Min", "15Min", "30Min", "60Min", "120Min", "240Min", "1Day"),
            TIMEFRAMES,
            strict=True,
        )
    )
    frame = names[timeframe]
    now = datetime.now(UTC)
    with LOCK:
        state = STATES.get(credential_key(settings))
        points = (
            list(
                (
                    state.daily
                    if frame == "1D"
                    else state.minutes
                    if frame in ("1m", "5m")
                    else state.quarters
                ).get(symbol, [])
            )
            if state
            else []
        )
        sessions = list(state.sessions) if state else []
    source = state.provider.source if state else "Research bars"
    if not points or (
        frame == "1D" and len(points) < limit and state and symbol not in state.items
    ):
        provider = build_research_data(settings)
        source = provider.source
        days = 900 if frame == "1D" else 36 if frame in ("1m", "5m") else 180
        start = now - timedelta(days=days)
        try:
            sessions = provider.calendar(start.date(), (now + timedelta(days=1)).date())
            points = provider.bars(
                [symbol],
                "1Day" if frame == "1D" else "1Min" if frame in ("1m", "5m") else "15Min",
                start,
                now,
            ).get(symbol, [])
        finally:
            if hasattr(provider, "close"):
                provider.close()
    aggregated = aggregate(
        points, sessions, frame, 1 if frame in ("1m", "5m", "1D") else 15, now=now
    )[-limit:]
    return (
        [
            PricePoint(
                timestamp=b.start,
                open=b.open,
                high=b.high,
                low=b.low,
                close=b.close,
                volume=b.volume,
            )
            for b in aggregated
        ],
        [b.end for b in aggregated],
        source + " · completed regular-session bars",
    )
