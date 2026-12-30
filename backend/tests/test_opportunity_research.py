from concurrent.futures import Future
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from regimeshift.config import Settings, get_settings
from regimeshift.domain.contract_horizons import compare_horizons
from regimeshift.domain.models import PricePoint
from regimeshift.domain.mtf_scanner import (
    aggregate,
    align_event,
    consecutive_window,
    relative_volume,
    scan_frame,
)
from regimeshift.domain.opportunities import (
    TIMEFRAMES,
    FrameReading,
    ResearchBar,
    ResearchMap,
    Session,
    SignalEvent,
)
from regimeshift.services import opportunity_board as board_service

NY = ZoneInfo("America/New_York")


def session(day, hours=6.5):
    start = datetime.combine(day, datetime.min.time(), NY).replace(hour=9, minute=30)
    return Session(
        date=day, open=start.astimezone(UTC), close=(start + timedelta(hours=hours)).astimezone(UTC)
    )


def point(at, close=100, volume=1000):
    return PricePoint(
        timestamp=at,
        open=close - 0.1,
        high=close + 0.2,
        low=close - 0.2,
        close=close,
        volume=volume,
    )


def test_calendar_anchoring_dst_early_close_and_no_forming_candles():
    sessions = [
        session(date(2026, 3, 6)),
        session(date(2026, 3, 9)),
        session(date(2026, 11, 27), 3.5),
    ]
    points = [
        point(s.open + timedelta(minutes=i))
        for s in sessions
        for i in range(int((s.close - s.open).total_seconds() / 60))
    ]
    before = aggregate(points, sessions, "4h", now=sessions[0].open + timedelta(minutes=239))
    assert before == []
    bars = aggregate(points, sessions, "4h", now=sessions[-1].close)
    assert [b.start.hour for b in bars if b.full] == [14, 13]  # NY 09:30 across DST
    assert [b.minutes for b in bars] == [240, 150, 240, 150, 210]
    assert [b.full for b in bars] == [True, False, True, False, False]


def test_gaps_invalid_ohlc_and_duplicate_bars_do_not_fabricate_confirmation():
    s = session(date(2026, 10, 2))
    points = [point(s.open + timedelta(minutes=i)) for i in range(5) if i != 2]
    points += [points[0], point(s.open - timedelta(minutes=1))]
    points.append(point(s.open + timedelta(minutes=2)).model_copy(update={"high": 99}))
    bars = aggregate(points, [s], "5m", now=s.open + timedelta(minutes=5))
    assert len(bars) == 1 and not bars[0].full
    assert bars[0].volume == 4000


def test_rvol_compares_same_local_slot_and_requires_history():
    bars = []
    for i in range(12):
        s = session(date(2026, 3, 1) + timedelta(days=i))
        bars.append(
            ResearchBar(
                start=s.open,
                end=s.open + timedelta(minutes=5),
                session=s.date,
                minutes=5,
                open=100,
                high=101,
                low=99,
                close=100,
                volume=2000 if i == 11 else 1000,
            )
        )
    assert relative_volume(bars, 9, "5m") is None
    assert relative_volume(bars, 11, "5m") == 2
    assert relative_volume(bars, 11, "1D") is None


def test_signal_window_rejects_missing_intervals_but_allows_planned_session_tails():
    friday = session(date(2026, 10, 2))
    monday = session(date(2026, 10, 5))
    tuesday = session(date(2026, 10, 6))

    def bar(s):
        return ResearchBar(
            start=s.open,
            end=s.open + timedelta(hours=4),
            session=s.date,
            minutes=240,
            open=100,
            high=101,
            low=99,
            close=100,
            volume=1000,
        )

    assert consecutive_window([bar(friday), bar(monday)], [friday, monday, tuesday], "4h")
    assert not consecutive_window([bar(friday), bar(tuesday)], [friday, monday, tuesday], "4h")
    a = bar(friday).model_copy(update={"end": friday.open + timedelta(minutes=1), "minutes": 1})
    b = a.model_copy(
        update={"start": a.end + timedelta(minutes=1), "end": a.end + timedelta(minutes=2)}
    )
    assert not consecutive_window([a, b], [friday], "1m")


def signal(s, frame="5m", side="call"):
    end = s.open + timedelta(minutes=60)
    return SignalEvent(
        id="test-event",
        symbol="SPY",
        timeframe=frame,
        side=side,
        pattern="breakout",
        source_start=end - timedelta(minutes=5),
        source_end=end,
        confirmed_at=end,
        received_at=end,
        expires_at=end + timedelta(minutes=15),
        evidence=["closed"],
        trade_map=ResearchMap(
            trigger=100,
            invalidation=99,
            target_1=101,
            target_2=102,
            risk=1,
            risk_atr=1,
            obstacle=105,
            room_r=5,
            popup_qualified=True,
        ),
    )


def test_off_supporting_bias_is_not_a_conflicting_signal():
    s = session(date(2026, 10, 2))
    now = s.open + timedelta(minutes=61)
    frames = [
        FrameReading(timeframe=f, health="ready", bias="bullish", as_of=now) for f in TIMEFRAMES
    ]
    event = signal(s)
    align_event(event, frames, [event], [s], now)
    assert event.alignment == "aligned" and event.alert_ready_at == now
    # A bearish backdrop changes context without inventing an opposite setup.
    next(r for r in frames if r.timeframe == "30m").bias = "bearish"
    align_event(event, frames, [event], [s], now)
    assert event.alignment == "retracement_context"
    opposite = signal(s, "30m", "put")
    align_event(event, frames, [event, opposite], [s], now)
    assert event.alignment == "active_conflict" and event.alert_eligible is False
    assert event.alert_ready_at == now  # retain the original ready transition for audit


def test_unknown_anchor_and_old_session_context_cannot_alert():
    s = session(date(2026, 10, 2))
    now = s.open + timedelta(minutes=61)
    frames = [
        FrameReading(timeframe=f, health="ready", bias="bullish", as_of=s.open - timedelta(days=1))
        for f in TIMEFRAMES
    ]
    event = signal(s)
    align_event(event, frames, [event], [s], now)
    assert event.alert_ready_at is None
    next(r for r in frames if r.timeframe == "15m").health = "warming"
    align_event(event, frames, [event], [s], now)
    assert event.alignment == "waiting_for_context"


def test_closed_daily_breakout_has_stable_id_and_expiry_uses_exchange_calendar():
    start = date(2026, 6, 1)
    days = [
        start + timedelta(days=i) for i in range(110) if (start + timedelta(days=i)).weekday() < 5
    ]
    sessions = [session(d) for d in days]
    bars = [
        ResearchBar(
            start=s.open,
            end=s.close,
            session=s.date,
            minutes=390,
            open=100 + i * 0.1 - 0.1,
            high=100 + i * 0.1 + 0.2,
            low=100 + i * 0.1 - 0.2,
            close=100 + i * 0.1,
            volume=1000,
        )
        for i, s in enumerate(sessions[:65])
    ]
    last = bars[-1]
    last.close += 1
    last.high = last.close + 0.05
    last.volume = 2000
    reading, events = scan_frame("SPY", "1D", bars, sessions, last.end, [], bars, [])
    assert reading.state == "confirmed_call" and len(events) == 1
    assert events[0].confirmed_at == last.end
    assert events[0].expires_at == sessions[67].close
    _, again = scan_frame("SPY", "1D", bars, sessions, last.end, events, bars, [])
    assert [e.id for e in again] == [e.id for e in events]
    _, expired = scan_frame("SPY", "1D", bars, sessions, sessions[67].close, events, bars, [])
    assert expired[0].validity == "expired"


def test_discovery_uses_completed_daily_dollar_volume_and_etf_reserve():
    now = datetime(2026, 10, 2, 15, tzinfo=UTC)
    assets = [{"symbol": s, "name": s} for s in ("SPY", "NVDA", "LOW", "NEW")]
    daily = {
        s: [point(now - timedelta(days=21 - i), 100, v) for i in range(21)]
        for s, v in (("SPY", 2_000_000), ("NVDA", 4_000_000), ("LOW", 10))
    }
    # A huge forming daily print must not make an illiquid name qualify.
    daily["LOW"].append(point(now, 100, 100_000_000))
    result = board_service.select_universe(assets, daily, now, limit=1)
    assert result[0][0]["symbol"] == "SPY"


def test_cache_credential_isolation_and_inflight_coalescing(monkeypatch):
    class Pool:
        count = 0

        def submit(self, *args):
            self.count += 1
            return Future()

    pool = Pool()
    monkeypatch.setattr(board_service, "POOL", pool)
    monkeypatch.setattr(board_service, "STATES", {})
    a = Settings(
        _env_file=None,
        market_data_mode="demo",
        alpaca_api_key="fixture-a",
        alpaca_secret_key="fixture-secret-a",
    )
    b = a.model_copy(update={"alpaca_api_key": "fixture-b"})
    assert board_service.get_opportunity_board(a).status == "warming"
    assert board_service.get_opportunity_board(a).execution_eligible is False
    board_service.get_opportunity_board(b)
    assert pool.count == 2 and len(board_service.STATES) == 2
    assert "fixture-secret" not in repr(list(board_service.STATES))


def rows(now, dtes=(2, 7, 14, 21)):
    return [
        dict(
            symbol=f"SPY-{dte}-{strike}-{side}",
            side=side,
            expiration=now.date() + timedelta(days=dte),
            strike=strike,
            bid=1,
            ask=1.1,
            quote_at=now,
            bid_size=10,
            ask_size=10,
            iv=0.2,
            open_interest=500,
            open_interest_date=now.date(),
        )
        for dte in dtes
        for strike in (99, 101)
        for side in ("call", "put")
    ]


def test_horizons_reference_selection_does_not_chase_better_liquidity():
    now = datetime(2026, 10, 2, 15, tzinfo=UTC)
    contracts = rows(now)
    for row in contracts:
        if row["strike"] == 99:
            row.update(bid=2, ask=1, open_interest=0)
    result = compare_horizons("SPY", 100, contracts, now, "fixture")
    assert [b.dte for b in result.buckets] == [7, 14]
    assert all(b.strike == 99 for b in result.buckets)
    assert all(b.call.freshness == "invalid" and b.call.midpoint is None for b in result.buckets)
    assert result.execution_eligible is False and "managed exits are unchanged" in result.boundary


def test_horizons_stale_unknown_iv_and_partial_bucket_failure():
    now = datetime(2026, 10, 2, 15, tzinfo=UTC)
    contracts = rows(now)
    for row in contracts:
        row.update(quote_at=now - timedelta(seconds=31), iv=float("nan"), volume=None)
    result = compare_horizons(
        "SPY", 100, contracts, now, "fixture", errors={"8–21 DTE": "Provider unavailable"}
    )
    assert result.buckets[0].call.freshness == "stale"
    assert result.buckets[0].call.expiry_move is None and result.buckets[0].call.volume is None
    assert result.buckets[1].status == "unavailable"
    assert (
        compare_horizons("SPY", None, contracts, now, "fixture").buckets[0].status == "unavailable"
    )


def test_research_api_exposes_boundary_without_order_submission(monkeypatch):
    import regimeshift.main as main

    now = datetime(2026, 10, 2, 15, tzinfo=UTC)
    monkeypatch.setattr(
        main,
        "get_horizon_research",
        lambda settings, symbol: compare_horizons(symbol, 100, rows(now), now, "fixture"),
    )
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None, market_data_mode="demo"
    )
    try:
        client = TestClient(main.app)
        response = client.get("/api/v1/scanner/options-horizons?symbol=SPY")
        assert response.status_code == 200 and response.json()["execution_eligible"] is False
        assert client.get("/api/v1/scanner/options-horizons?symbol=NOTHERE").status_code == 422
        assert client.get("/api/v1/scanner/options-horizons?symbol=../bad").status_code == 422
    finally:
        main.app.dependency_overrides.clear()


def test_read_adapter_paper_calendar_and_complete_pagination(monkeypatch):
    import httpx

    from regimeshift.services.opportunity_data import AlpacaResearchData

    provider = AlpacaResearchData(
        Settings(
            _env_file=None,
            market_data_mode="alpaca",
            alpaca_api_key="fixture",
            alpaca_secret_key="fixture",
        )
    )
    provider.close()
    requests = []

    def respond(request):
        requests.append(request)
        if request.url.path.endswith("/assets"):
            return httpx.Response(
                200,
                json=[
                    {
                        "symbol": "SPY",
                        "tradable": True,
                        "attributes": ["has_options"],
                        "exchange": "ARCA",
                    },
                    {
                        "symbol": "OTC",
                        "tradable": True,
                        "attributes": ["has_options"],
                        "exchange": "OTC",
                    },
                ],
            )
        if request.url.path.endswith("/calendar"):
            return httpx.Response(
                200, json=[{"date": "2026-11-27", "open": "09:30", "close": "13:00"}]
            )
        token = request.url.params.get("page_token")
        return httpx.Response(
            200,
            json={
                "bars": {
                    "SPY": [
                        {
                            "t": "2026-11-27T14:31:00Z" if token else "2026-11-27T14:30:00Z",
                            "o": 100,
                            "h": 101,
                            "l": 99,
                            "c": 100,
                            "v": 100,
                        }
                    ]
                },
                "next_page_token": None if token else "page2",
            },
        )

    provider.paper = httpx.Client(
        base_url="https://paper-api.alpaca.markets/v2", transport=httpx.MockTransport(respond)
    )
    provider.data = httpx.Client(
        base_url="https://data.alpaca.markets/v2", transport=httpx.MockTransport(respond)
    )
    monkeypatch.setattr("regimeshift.services.opportunity_data.time.sleep", lambda delay: None)
    try:
        assert [row["symbol"] for row in provider.assets()] == ["SPY"]
        calendar = provider.calendar(date(2026, 11, 27), date(2026, 11, 27))
        assert calendar[0].close - calendar[0].open == timedelta(hours=3.5)
        assert calendar[0].open.hour == 14
        bars = provider.bars(["SPY"], "1Min", calendar[0].open, calendar[0].close)
        assert len(bars["SPY"]) == 2
        assert all(
            r.method == "GET" and r.url.host in ("paper-api.alpaca.markets", "data.alpaca.markets")
            for r in requests
        )
    finally:
        provider.close()


def test_repeated_page_token_fails_closed_instead_of_returning_partial_tape(monkeypatch):
    import pytest

    from regimeshift.services.opportunity_data import AlpacaResearchData

    provider = AlpacaResearchData.__new__(AlpacaResearchData)
    provider.data = object()
    calls = []

    def page(*args):
        calls.append(args)
        return {"bars": {}, "next_page_token": "same"}

    monkeypatch.setattr(provider, "_get", page)
    now = datetime.now(UTC)
    with pytest.raises(ValueError, match="Repeated research pagination"):
        provider.bars(["SPY"], "1Min", now - timedelta(days=1), now)
    assert len(calls) == 2


def test_horizon_jobs_release_capacity_after_timeout_and_preserve_timestamps(monkeypatch):
    from collections import OrderedDict

    import pytest

    from regimeshift.services import horizon_research

    class Pending(Future):
        def result(self, timeout=None):
            if not self.done():
                raise TimeoutError("Fixture HTTP waiter timed out")
            return super().result(timeout)

    class Pool:
        jobs = []

        def submit(self, *args):
            future = Pending()
            self.jobs.append(future)
            return future

    pool = Pool()
    monkeypatch.setattr(horizon_research, "POOL", pool)
    monkeypatch.setattr(horizon_research, "CACHE", OrderedDict())
    monkeypatch.setattr(horizon_research, "INFLIGHT", {})
    settings = Settings(_env_file=None, market_data_mode="demo")
    with pytest.raises(TimeoutError):
        horizon_research.get_horizon_research(settings, "SPY")
    assert len(horizon_research.INFLIGHT) == 1
    now = datetime(2026, 10, 2, 15, tzinfo=UTC)
    expected = compare_horizons("SPY", 100, [], now, "fixture")
    pool.jobs[0].set_result(expected)
    assert not horizon_research.INFLIGHT
    cached = horizon_research.get_horizon_research(settings, "SPY")
    assert cached.generated_at == now and len(pool.jobs) == 1
    cached.boundary = "caller mutation"
    assert horizon_research.get_horizon_research(settings, "SPY").boundary != cached.boundary
    with pytest.raises(TimeoutError):
        horizon_research.get_horizon_research(settings, "QQQ")
    pool.jobs[1].set_exception(ValueError("Fixture provider failed"))
    assert not horizon_research.INFLIGHT
    assert len(horizon_research.CACHE) == 1  # no fabricated evidence on provider failure


def test_price_volume_entries_mirror_call_put_and_reject_weak_volume_or_close():
    """Exercise entry conditions together using real EMA/ATR and volume history."""
    start = date(2026, 6, 1)
    days = [start + timedelta(days=i) for i in range(110)
            if (start + timedelta(days=i)).weekday() < 5]
    sessions = [session(d) for d in days]
    for side, sign in (("call", 1), ("put", -1)):
        for case in ("confirmed", "weak_volume", "weak_close"):
            bars = [ResearchBar(
                start=s.open, end=s.close, session=s.date, minutes=390,
                open=100 + sign*i*0.1 - sign*0.1,
                high=100 + sign*i*0.1 + 0.2,
                low=100 + sign*i*0.1 - 0.2,
                close=100 + sign*i*0.1, volume=1000,
            ) for i,s in enumerate(sessions[:65])]
            last = bars[-1]
            last.close += sign
            last.high = max(last.high, last.close + 0.05)
            last.low = min(last.low, last.close - 0.05)
            last.volume = 500 if case == "weak_volume" else 2000
            if case == "weak_close":
                if side == "call":
                    last.high = last.close + 3
                else:
                    last.low = last.close - 3
            reading, events = scan_frame("SPY", "1D", bars, sessions, last.end, [], bars, [])
            if case != "confirmed":
                assert not events, (side, case)
                continue
            assert len(events) == 1 and events[0].side == side
            event = events[0]
            assert event.confirmed_at == last.end and event.trade_map.trigger == last.close
            assert sign*(event.trade_map.trigger-event.trade_map.invalidation) > 0
            assert sign*(event.trade_map.target_1-event.trade_map.trigger) > 0
            assert sign*(event.trade_map.target_2-event.trade_map.target_1) > 0
            assert reading.rsi is None


def test_fixed_tenor_and_stale_guards():
    from regimeshift.domain.volatility_lens import lens

    now = datetime(2026, 12, 21, 16, tzinfo=UTC)
    result = compare_horizons("SPY", 100, rows(now), now, "fixture", underlying_at=now)
    closes = [(now.date() - timedelta(days=i), 100 + i) for i in range(21, 0, -1)]
    reading = lens(result, closes + [(now.date(), 1000)], now)
    assert abs(reading.iv_8d - 0.2) < 1e-9
    assert 0 < reading.realized_20d < 0.1
    assert reading.realized_through == closes[-1][0]
    assert lens(result, closes, now + timedelta(seconds=31)).iv_8d is None
    result.buckets[1].put.iv = 0.01
    assert lens(result, [], now).iv_8d is None
    result.buckets[1].call.bid_size = 0
    assert lens(result, [], now).back_iv is None
    assert result.execution_eligible is False


def test_derived_iv_history_isolated_by_day_symbol_and_time(tmp_path):
    import sqlite3

    from regimeshift.domain.opportunities import VolatilityLens
    from regimeshift.domain.volatility_lens import apply_history
    from regimeshift.services.iv_history import record_iv

    db = tmp_path / "iv.sqlite"
    now = datetime(2026, 12, 21, 16, tzinfo=UTC)
    for ticker, value, offset in [("XYZ", 0.3, 0), ("XYZ", 0.4, 3), ("XYZ", 0.2, 2),
                                  ("ABC", 0.4, 5), ("OTHER", 0.9, 36000)]:
        reading = VolatilityLens(iv_8d=value)
        record_iv(reading, ticker, now + timedelta(seconds=offset), db)
        assert reading.history_days <= 1 and reading.rank is None
    with sqlite3.connect(db) as con:
        assert con.execute("select ticker,iv from history order by ticker").fetchall() == [
            ("ABC", 0.4), ("XYZ", 0.4)]
    reading = VolatilityLens(iv_8d=0.3)
    apply_history(reading, [0.2] * 125 + [0.4] * 126)
    assert round(reading.rank, 3) == 0.5 and reading.percentile == 125 / 252
