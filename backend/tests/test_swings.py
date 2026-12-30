"""Closed-daily swing research and cost of populating the board."""

from datetime import UTC, date, datetime, timedelta

from fastapi.testclient import TestClient

from regimeshift import main
from regimeshift.config import Settings
from regimeshift.domain.opportunities import OpportunityBoard, ResearchBar
from regimeshift.domain.swings import swings
from regimeshift.services import opportunity_board as board
from regimeshift.services.opportunity_data import DemoResearchData


def tape(sign=1):
    sessions = DemoResearchData().calendar(date(2026, 1, 1), date(2026, 8, 1))
    bars = []
    for i, s in enumerate(sessions):
        price = 200 + sign * i
        bars.append(
            ResearchBar(
                start=s.open,
                end=s.close,
                session=s.date,
                minutes=390,
                open=price,
                high=price + 0.5,
                low=price - 0.5,
                close=price,
                volume=100,
            )
        )
    return sessions, bars


def test_breakout_excludes_future_and_latest_candle_from_trigger():
    for sign, direction in [(1, "bullish"), (-1, "bearish")]:
        sessions, bars = tape(sign)
        now = sessions[-2].close
        readings = swings(bars, sessions, now)
        assert readings == swings(bars[:-1], sessions[:-1], now)
        for read, look, stop in zip(readings, (5, 15, 63, 126), (2, 5, 21, 42), strict=True):
            assert read.state == "breakout" and read.direction == direction
            assert read.as_of == now and read.lookback == look
            assert read.trigger == bars[-3].close + sign * 0.5
            assert read.invalidation == bars[-stop - 1].close - sign * 0.5
            assert sign * read.change_pct > 0
            assert read.research_only


def test_missing_and_stale_windows_suppress_direction():
    sessions, bars = tape()
    now = sessions[-1].close
    bars[-12].volume = 0
    readings = swings(bars, sessions, now)
    assert [s.health for s in readings] == ["ready", "missing", "missing", "missing"]
    for series in [bars[:-1], bars[:-3] + bars[-2:]]:
        for read in swings(series, sessions, now):
            assert read.state == "unavailable" and read.direction == "neutral"
            assert read.trigger is None and read.invalidation is None
            assert read.health == ("stale" if series[-1].end < now else "missing")


def test_watch_requires_trend_near_boundary_without_confirmed_break():
    sessions, bars = tape()
    last = bars[-1]
    last.close = bars[-2].high
    assert swings(bars, sessions, last.end)[0].state == "watch"
    last.low = last.close = bars[-3].close
    assert swings(bars, sessions, last.end)[0].state == "wait"


def test_swing_route_read_only_outside_ranked_names():
    main.app.dependency_overrides[main.get_settings] = lambda: Settings(
        _env_file=None, market_data_mode="demo"
    )
    try:
        with TestClient(main.app) as client:
            path = "/api/v1/scanner/swings?symbol="
            out = client.get(path + "brk.b").json()
            assert out["symbol"] == "BRK.B" and out["source"].startswith("Synthetic")
            assert out["research_only"] and not out["execution_eligible"]
            assert len(out["swings"]) == 4 and out["as_of"]
            for ticker in ("SPX", "../test", ".."):
                assert client.get(path + ticker).status_code == 422
    finally:
        main.app.dependency_overrides.clear()


def test_short_rank_fetch_full_finalists_and_refresh_after_close(monkeypatch):
    now = datetime(2026, 3, 10, 18, 57, tzinfo=UTC)
    calls = []

    class Multi(DemoResearchData):
        def assets(self):
            return [{"symbol": f"T{i}", "name": "Example"} for i in range(230)]

        def bars(self, symbols, interval, start, end):
            if interval != "1Day":
                return {s: [] for s in symbols}
            calls.append((len(symbols), (now - start).days, end))
            return super().bars(symbols, interval, start, end)

    class Clock:
        @staticmethod
        def now(zone):
            return now.astimezone(zone)

    monkeypatch.setattr(board, "datetime", Clock)
    provider = Multi()
    state = board.BoardState(
        provider, OpportunityBoard(generated_at=now, evaluated_at=now, source=provider.source)
    )
    board.refresh(state)
    assert sorted((n, d) for n, d, _ in calls) == [(30, 45), (100, 205), (200, 45)]
    assert len(state.items) == 100
    assert all(e < now and e.date() < now.date() for _, _, e in calls)
    old_close = state.daily_through
    now += timedelta(hours=2)
    monkeypatch.setattr(board, "STATES", {})
    settings = Settings(_env_file=None, market_data_mode="demo")
    board.STATES[board.credential_key(settings)] = state
    from concurrent.futures import Future

    state.future = Future()
    stale = board.get_opportunity_board(settings)
    assert stale.opportunities[0].swings[0].health == "stale"
    board.refresh(state)
    assert state.daily_through > old_close
    assert state.snapshot.opportunities[0].swings[0].as_of == state.daily_through


def test_swing_mode_defer_intraday_until_requested():
    now = datetime.now(UTC)
    intervals = []

    class Traced(DemoResearchData):
        def assets(self):
            return [{"symbol": "SPY", "name": "Example"}]

        def bars(self, symbols, interval, start, end):
            intervals.append(interval)
            if interval != "1Day":
                return {s: [] for s in symbols}
            return super().bars(symbols, interval, start, end)

    provider = Traced()
    state = board.BoardState(
        provider, OpportunityBoard(generated_at=now, evaluated_at=now, source=provider.source)
    )
    board.refresh(state, daily_only=True)
    assert intervals == ["1Day"] and not state.updated
    assert state.snapshot.status == "ready" and state.snapshot.opportunities[0].swings
    board.refresh(state)
    assert "1Min" in intervals and "15Min" in intervals and state.updated
