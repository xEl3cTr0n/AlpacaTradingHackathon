from datetime import date, timedelta
from math import sqrt
from statistics import mean, stdev

import pytest

from regimeshift.domain.opportunities import BasketRegime, OpportunityBoard
from regimeshift.domain.tactical import (
    MEMBERS,
    MarketInputs,
    momentum,
    regime_series,
    tactical,
)
from regimeshift.services import opportunity_board as board
from regimeshift.services import tactical_market as market_data
from regimeshift.services.opportunity_data import AlpacaResearchData, DemoResearchData


def fixture():
    ss = DemoResearchData().calendar(date(2026, 1, 1), date(2026, 5, 1))
    dates = [s.date for s in ss]
    px = {d: 100 + i for i, d in enumerate(dates)}
    index = {d: 40 - i / 10 for i, d in enumerate(dates)}
    return ss, dates, px, index


def test_sheet_math_and_no_future_data():
    ss, dates, px, iv = fixture()
    raw = [x + (i % 4) * 0.8 for i, x in enumerate(px.values())]
    px = dict(zip(dates, raw, strict=True))
    m = MarketInputs(iv, iv, {dates[-2]: BasketRegime(leader="Reflation")})
    t = tactical(px, ss, ss[-2].close, m)
    p = raw[:-1]
    v = list(iv.values())[:-1]
    returns = [p[i] / p[i - 1] - 1 for i in range(1, len(p))]

    def hv(n, k=0):
        end = len(returns) - k
        return stdev(returns[end - n : end]) * sqrt(252) * 100

    def gap(n, period):
        return mean(v[-1 - i] - hv(n, i) for i in range(period))

    assert t.dma_spread == pytest.approx(
        mean(mean(p[i - 5 : i]) - mean(p[i - 21 : i]) for i in range(len(p) - 4, len(p) + 1))
    )
    assert t.hv_63_minus_21 == pytest.approx(hv(63) - hv(21))
    assert t.vix_z == pytest.approx((v[-1] - mean(v[-21:])) / stdev(v[-21:]))
    assert t.vix_gap_5 == pytest.approx(gap(5, 5))
    assert t.rvx_gap_21 == pytest.approx(gap(21, 21))
    assert t.rvx_gap_50 == pytest.approx(gap(21, 50))
    totals = [sum(tactical(px, ss, s.close, m).votes.values()) for s in ss[-6:-1]]
    assert t.score_5 == mean(totals)
    px[dates[-1]] = iv[dates[-1]] = 1e8
    assert tactical(px, ss, ss[-2].close, m) == t
    assert not t.execution_eligible and t.research_only


def test_regime_switch_and_exit_do_not_create_short():
    ss, d, p, iv = fixture()
    q = {d[-2]: BasketRegime(leader="Reflation"), d[-1]: BasketRegime(leader="Deflation")}
    m = MarketInputs(iv, iv, q)
    prior = tactical(p, ss, ss[-2].close, m)
    assert prior.condition == "long" and not prior.new_condition
    result = tactical(p, ss, ss[-1].close, m)
    assert result.condition == "exit" and result.new_condition
    assert result.rsi_21 == 100 and result.score_5 == 5
    q[d[-2]] = q[d[-1]]
    assert not tactical(p, ss, ss[-1].close, m).new_condition


def test_holes_never_count_as_no_or_get_interpolated():
    ss, d, p, iv = fixture()
    rvx = iv.copy()
    del iv[d[-3]]
    del rvx[d[-31]]
    m = MarketInputs(iv, rvx, {d[-1]: BasketRegime(leader="Reflation")})
    t = tactical(p, ss, ss[-1].close, m)
    assert t.votes == {"rsi": True, "vcf": True, "dma": True, "vrp": None, "iv_z": None}
    assert t.condition == "unavailable" and t.score_5 is None
    assert t.rvx_gap_21 is not None and t.rvx_gap_50 is None and t.rvx_cross_50 is None
    del p[d[-60]]
    assert tactical(p, ss, ss[-1].close, m) is None
    assert tactical(p, ss, ss[-1].close + timedelta(days=8), m) is None


def test_fast_slow_timing_and_basket_quorums():
    _, d, p, iv = fixture()
    down = {day: 300 - val for day, val in p.items()}
    assert momentum(list(p.values())).bias == "bullish"
    assert momentum(list(down.values()), True).bias == "bearish"
    assert momentum([10] * 34).bias == "neutral"
    names = {s: down for s in MEMBERS}
    assert regime_series(d, names, iv)[d[-1]].leader is None
    names.update(NVDA=p, IWO=p)
    del names["QQEW"]
    last = regime_series(d, names, iv)[d[-1]]
    assert last.leader == "Disinflation" and last.missing == ["QQEW"]
    assert last.breadth["Disinflation"] == 1
    del names["NVDA"]
    assert regime_series(d, names, iv)[d[-1]].leader is None
    assert regime_series(d[:51], names, iv) == {}


def test_cboe_joins_exact_dates_and_does_not_publish_a_forming_close(monkeypatch):
    ss, d, p, iv = fixture()
    assert market_data.parse_history(
        "\ufeffDATE,CLOSE\n01/02/2026,12.5\n01/05/2026,nan\nbad,0"
    ) == {date(2026, 1, 2): 12.5}

    class Offline(AlpacaResearchData):
        def __init__(self):
            self.count = 0

        def bars(self, symbols, *args):
            assert set(symbols) == set(MEMBERS)
            self.count += 1
            raise ValueError("Missing basket")

    monkeypatch.setattr(market_data, "index_history", lambda *_: iv)
    provider = Offline()
    m = market_data.load_market(provider, ss, ss[-1].close)
    assert d[-1] not in m.vix
    m = market_data.load_market(provider, ss, ss[-1].close + timedelta(hours=1))
    assert m.vix[d[-1]] == iv[d[-1]] and provider.count == 2
    t = tactical(p, ss, ss[-1].close, m)
    assert t.score_5 == 5 and t.condition == "unavailable"


def test_daily_model_survives_intraday_refresh_and_isolated_demo(monkeypatch):
    provider = DemoResearchData()
    monkeypatch.setattr(provider, "assets", lambda: [{"symbol": "CVX", "name": "Test"}])
    monkeypatch.setattr(market_data, "index_history", lambda *_: pytest.fail("No network in demo"))
    ss, _, _, _ = fixture()
    now = ss[-1].close
    state = board.BoardState(
        provider, OpportunityBoard(generated_at=now, evaluated_at=now, source=provider.source)
    )
    board.refresh(state, daily_only=True)
    item = state.snapshot.opportunities[0]
    assert item.tactical and item.tactical.score_5 is None
    assert item.swings[-1].horizon == "position" and item.swings[-1].health == "ready"
    board.refresh(state)
    assert state.snapshot.opportunities[0].tactical == item.tactical
