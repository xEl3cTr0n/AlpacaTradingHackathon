from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from regimeshift.domain.models import PricePoint
from regimeshift.domain.spx_desk import (
    MIN,
    NY,
    Desk,
    MapDay,
    Node,
    evaluate,
    modeled_gamma,
    pressure,
    range_failure,
    regime,
)
from regimeshift.services import spx_desk as service
from regimeshift.services.spx_desk import load_day

OPEN = datetime(2026, 12, 23, 9, 30, tzinfo=NY)
DAY = OPEN.date()


def profile():
    return MapDay(
        source=DAY - timedelta(days=1),
        session=DAY,
        reference=7300,
        net_m=50,
        nodes=[
            Node(
                strike=7300 + 5 * i,
                gex_m=20,
                call_oi=500,
                put_oi=100,
                call_iv=0.20,
                put_iv=0.20,
                high_oi=False,
            )
            for i in range(10)
        ],
    )


def bar(minute, value):
    return PricePoint(
        timestamp=OPEN + minute * MIN,
        open=value,
        high=value + 1,
        low=value - 1,
        close=value,
        volume=0,
    )


def test_date_and_gamma(tmp_path):
    p = profile()
    n = p.nodes[0]
    assert modeled_gamma(n, 7300, OPEN, DAY) > 0
    assert modeled_gamma(n, 7300, OPEN.replace(hour=16), DAY) is None
    assert modeled_gamma(n.model_copy(update={"put_iv": 0}), 7300, OPEN, DAY) is None
    (tmp_path / "2026-12-24-desk.json").write_text(p.model_dump_json())
    with pytest.raises(ValueError):
        load_day(DAY + timedelta(days=1), tmp_path)
    with pytest.raises(ValueError):
        MapDay.model_validate({**p.model_dump(), "source": DAY})
    assert evaluate(Desk(as_of=OPEN, reason=""), [], [], []).state == "NO TRADE"


def test_pair_quality():
    calls = {OPEN + i * MIN: (10 + i, 20) for i in range(5)}
    puts = {OPEN + i * MIN: (14 - i, 20) for i in range(5)}
    end = OPEN + 5 * MIN
    assert pressure(end, 7300, 7304, calls, puts).evidence == "call"
    assert pressure(end, 7300, 7296, puts, calls).evidence == "put"
    assert pressure(end, 7300, 7320, calls, puts).evidence == "unreliable"
    puts[OPEN + 4 * MIN] = (10, 1)
    assert pressure(end, 7300, 7304, calls, puts).evidence == "unreliable"
    del puts[OPEN]
    with pytest.raises(KeyError):
        pressure(end, 7300, 7304, calls, puts)


def test_setup_chronology():
    three = [bar(3 * i, 7330 - i) for i in range(29)]
    three.append(bar(87, 7302).model_copy(update={"low": 7299.5, "high": 7303, "close": 7302.5}))
    peer = [bar(3 * i, 20000 + i) for i in range(32)]
    five = [bar(5 * i, 7305) for i in range(19)]

    def read(n, bars, other):
        return evaluate(
            Desk(as_of=OPEN + n * MIN, reason="", profile=profile()), three, bars, other
        )

    assert read(90, five[:18], peer).state == "WATCH"
    assert read(90, five[:18], []).state == "NO TRADE"
    assert read(96, five[:18], peer).state == "NO TRADE"
    three.extend([bar(90, 7303), bar(93, 7304)])
    assert read(96, five, peer).state == "BREAK"
    three[-1].low = 7299
    assert read(96, five, peer).state == "NO TRADE"


def test_range_is_descriptive_and_gap_sensitive():
    bars = [bar(i * 3, 7300) for i in range(70)]
    end = OPEN + 210 * MIN
    assert regime(bars, end) == "Quiet afternoon"
    assert regime(bars[1:], end) == "Incomplete"
    bars[-2:] = [bar(204, 7303), bar(207, 7302)]
    assert regime(bars, end) == "Above 30m range"


def failed_range(mid, direction=1):
    rows = [bar(i, mid) for i in range(67)]
    rows[60] = bar(60, mid + 2 * direction)
    return rows


@pytest.mark.parametrize(("direction", "boundary"), [(1, "high"), (-1, "low")])
def test_range_failure_uses_completed_aligned_minutes(direction, boundary):
    cash, peer = failed_range(7300, direction), failed_range(22000, direction)
    at = OPEN + 62 * MIN
    assert range_failure(cash, peer, at - timedelta(seconds=1)) is None
    event = range_failure(cash, peer, at)
    assert event.at == event.checked_through == at
    assert event.boundary == boundary
    assert event.spx_level == 7300 + direction
    assert event.ndx_level == 22000 + direction
    assert event.spx_extreme == 7300 + 3 * direction
    assert range_failure(cash, peer, at + 4 * MIN).at == at
    assert range_failure(cash, peer, at + 5 * MIN) is None
    assert range_failure(cash, peer[:62], at + 2 * MIN) is None
    assert range_failure(cash, peer[1:], at) is None
    assert range_failure(cash, peer[:40] + peer[41:], at) is None
    assert range_failure(cash, failed_range(22000, -direction), at) is None
    cash[62] = bar(62, 7300 + 4 * direction)
    assert range_failure(cash, peer, at) == event
    assert range_failure(cash, peer, at + MIN) is None


def test_range_failure_requires_the_peer_to_break_its_prior_bar():
    cash, peer = failed_range(7300), failed_range(22000)
    peer[60].low = 21999
    assert range_failure(cash, peer, OPEN + 62 * MIN) is None


def test_missing_profile_allows_context_only(monkeypatch):
    def missing(day):
        raise FileNotFoundError

    def chart(settings, symbol, timeframe, limit):
        return SimpleNamespace(bars=failed_range(7300 if symbol == "SPX" else 22000)[:62])

    monkeypatch.setattr(service, "load_day", missing)
    monkeypatch.setattr(service, "get_index_chart", chart)
    monkeypatch.setattr(service, "historical_pair", lambda *_: pytest.fail("Unexpected tape pull"))
    settings = SimpleNamespace(
        market_data_mode="alpaca", index_data_mode="yahoo_research", alpaca_configured=True
    )
    desk = service.build(settings, OPEN + 62 * MIN)
    assert desk.range_failure.boundary == "high"
    assert desk.state == "NO TRADE" and desk.reason == "Dated profile unavailable"
    assert desk.side is desk.trigger is desk.profile is desk.premium is None
    settings.index_data_mode = "disabled"
    assert service.build(settings, OPEN + 62 * MIN).range_failure is None
