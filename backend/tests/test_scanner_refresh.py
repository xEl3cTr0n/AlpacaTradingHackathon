"""The incremental research board must match a fresh scan on every update."""

from datetime import UTC, datetime, timedelta

from regimeshift.domain.mtf_scanner import aggregate, scan_symbol
from regimeshift.domain.opportunities import TIMEFRAMES, OpportunityBoard
from regimeshift.domain.tactical import MarketInputs, closes, tactical
from regimeshift.services import opportunity_board as board
from regimeshift.services.opportunity_data import DemoResearchData


class Replay(DemoResearchData):
    def assets(self):
        return [{"symbol": "TEST", "name": "Example"}]

    def bars(self, symbols, interval, start, end):
        data = super().bars(symbols, interval, start, end)
        for p in data["TEST"]:
            if interval == "1Min" and p.timestamp == datetime(2026, 3, 10, 18, 58, tzinfo=UTC):
                p.high = p.close = p.close + 6
                p.volume = 50000
        return data


def test_refresh_matches_full_replay_across_dst_breakout_correction_and_rollover(monkeypatch):
    now = datetime(2026, 3, 10, 18, 57, tzinfo=UTC)
    provider = Replay()
    state = board.BoardState(
        provider, OpportunityBoard(generated_at=now, evaluated_at=now, source=provider.source)
    )

    class Clock:
        @staticmethod
        def now(zone):
            return now.astimezone(zone)

    monkeypatch.setattr(board, "datetime", Clock)
    board.refresh(state)
    assert state.snapshot.status == "ready"
    assert state.history["TEST"]["1m"][1] is not None

    def verify(previous):
        tapes = {}
        for frame in TIMEFRAMES:
            if frame == "1D":
                raw, minutes = state.daily, 1
            elif frame in ("1m", "5m"):
                raw, minutes = state.minutes, 1
            else:
                raw, minutes = state.quarters, 15
            tapes[frame] = aggregate(raw["TEST"], state.sessions, frame, minutes, now=now)
        expected = scan_symbol(
            "TEST", "Example", tapes, state.sessions, now, previous, state.selected[0][1]
        )
        expected.tactical = tactical(
            closes(tapes["1D"], state.sessions), state.sessions, now, MarketInputs()
        )
        assert state.items["TEST"] == expected

    verify([])
    previous = state.items["TEST"].events
    now += timedelta(minutes=2)
    board.refresh(state)
    verify(previous)
    assert any(e.timeframe == "1m" and e.validity == "active" for e in state.items["TEST"].events)

    # A correction to an older session and a duplicate update must rebuild only
    # the affected source's history. Check the resulting scan against the raw tape.
    previous = state.items["TEST"].events
    old = state.minutes["TEST"][100]
    correction = old.model_copy(update={"high": old.high + 5, "volume": old.volume * 10})
    cached = state.history["TEST"]["15m"]
    original_seed = state.history["TEST"]["1m"][1]
    asset, adv = state.selected[0]
    state.items["TEST"] = board._scan_asset(state, asset, adv, [old, correction], [], now)
    assert state.history["TEST"]["15m"] is cached
    assert state.history["TEST"]["1m"][1] is not original_seed
    assert state.minutes["TEST"][100] == correction
    verify(previous)

    previous = state.items["TEST"].events
    now += timedelta(minutes=5)
    board.refresh(state)
    verify(previous)
    assert all(e.validity != "active" for e in state.items["TEST"].events if e.timeframe == "1m")

    now += timedelta(days=1)
    board.refresh(state)
    verify([])
    assert state.history["TEST"]["15m"] is not cached

    # A provider can initially return no minute history and backfill it on retry.
    minute_data = state.minutes.pop("TEST")
    state.history.clear()
    empty = board._scan_asset(state, asset, adv, [], [], now)
    assert empty.frames[0].health == "missing"
    restored = board._scan_asset(state, asset, adv, minute_data, [], now)
    assert restored.frames == state.items["TEST"].frames


def test_batched_refresh_reuses_history_and_never_merges_symbols(monkeypatch):
    from regimeshift.domain.models import PricePoint

    now = datetime(2026, 3, 10, 18, 57, tzinfo=UTC)
    requests = []

    class Multi(DemoResearchData):
        def assets(self):
            return [{"symbol": f"T{i}", "name": "Example"} for i in range(21)]

        def bars(self, symbols, interval, start, end):
            requests.append((interval, tuple(symbols)))
            if interval == "1Day":
                return super().bars(symbols, interval, start, end)
            return {
                s: [
                    PricePoint(
                        timestamp=end - timedelta(minutes=15),
                        open=100,
                        low=99,
                        high=130,
                        close=100 + int(s[1:]),
                        volume=500,
                    )
                ]
                for s in symbols
            }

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
    assert len(state.items) == 21 and not state.failures
    requests.clear()
    now += timedelta(minutes=1)
    board.refresh(state)
    assert [(interval, len(names)) for interval, names in requests] == [("1Min", 21), ("15Min", 21)]
    assert all(item.price == 100 + int(symbol[1:]) for symbol, item in state.items.items())
