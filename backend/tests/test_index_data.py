"""Synthetic source fixtures: no provider responses or network in unit tests."""

from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from regimeshift import main
from regimeshift.config import Settings, get_settings
from regimeshift.domain.models import PricePoint
from regimeshift.domain.scanner_diagnostics import NEW_YORK
from regimeshift.services import chart_context as context
from regimeshift.services import index_data as index

NOW = datetime(2026, 10, 9, 15, 0, tzinfo=UTC)


def fixture(symbol="SPX", stamps=None):
    stamps = stamps or [NOW - timedelta(minutes=15 - i * 5) for i in range(3)]
    count = len(stamps)
    return {
        "meta": {
            "symbol": index.INDEX_SYMBOLS[symbol],
            "instrumentType": "INDEX",
            "currency": "USD",
            "regularMarketPrice": 101,
            "regularMarketTime": int(stamps[-1].timestamp()),
        },
        "timestamp": [int(t.timestamp()) for t in stamps],
        "indicators": {
            "quote": [
                {
                    "open": [100] * count,
                    "high": [102] * count,
                    "low": [99] * count,
                    "close": [101] * count,
                    "volume": [999] * count,
                }
            ]
        },
    }


@pytest.fixture(autouse=True)
def clear_cache():
    index._cache.clear()
    context._cache.clear()
    yield
    index._cache.clear()
    context._cache.clear()
    main.app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "field,value", [("symbol", "SPY"), ("instrumentType", "ETF"), ("currency", "EUR")]
)
def test_rejects_proxy_or_wrong_units(field, value):
    result = fixture()
    result["meta"][field] = value
    with pytest.raises(ValueError):
        index.validate_payload({"chart": {"result": [result]}}, "SPX")


def test_bars_ignore_index_volume_and_invalid_or_tail_points():
    stamps = [
        datetime(2026, 10, 9, 13, 25, tzinfo=UTC),
        datetime(2026, 10, 9, 13, 30, tzinfo=UTC),
        datetime(2026, 10, 9, 13, 35, tzinfo=UTC),
        datetime(2026, 10, 9, 20, 0, tzinfo=UTC),
    ]
    result = fixture(stamps=stamps)
    result["indicators"]["quote"][0]["close"][2] = float("nan")
    bars = index.parse_bars(result, "5m", NOW + timedelta(hours=6))
    assert len(bars) == 1 and bars[0].timestamp == stamps[1]
    assert bars[0].volume == 0  # missing-volume sentinel, never observed index trades
    bad = deepcopy(result)
    bad["indicators"]["quote"][0]["low"].pop()
    with pytest.raises(ValueError, match="arrays"):
        index.parse_bars(bad, "5m", NOW)
    repeated = fixture(stamps=[stamps[1], stamps[1]])
    with pytest.raises(ValueError, match="Duplicate"):
        index.parse_bars(repeated, "5m", NOW)


def test_session_aggregation_rejects_gaps_and_forming_bars_and_clips_close():
    opened = datetime(2026, 10, 9, 9, 30, tzinfo=NEW_YORK)
    rows = [
        PricePoint(
            timestamp=opened + timedelta(minutes=i), open=100, high=102, low=99, close=101, volume=0
        )
        for i in range(0, 390, 5)
    ]
    bars, ends = index.aggregate_index_bars(rows, 240, 5, opened + timedelta(hours=7))
    assert len(bars) == 2 and bars[1].timestamp == opened + timedelta(hours=4)
    assert ends[-1].astimezone(NEW_YORK).hour == 16
    forming, _ = index.aggregate_index_bars(rows, 240, 5, opened + timedelta(hours=5))
    assert len(forming) == 1
    del rows[1]
    gapped, _ = index.aggregate_index_bars(rows, 240, 5, opened + timedelta(hours=7))
    assert len(gapped) == 1 and gapped[0].timestamp == bars[1].timestamp


def test_cache_failures_do_not_serve_or_restamp_old_data(monkeypatch):
    settings = Settings(_env_file=None)
    calls = []

    def download(*_):
        calls.append(1)
        return fixture()

    monkeypatch.setattr(index, "_download", download)
    first = index._read(settings, "SPX", "5m")
    assert index._read(settings, "SPX", "5m") is first and len(calls) == 1
    index._cache[("SPX", "5m")] = (-100, first)

    def failed(*_):
        raise ValueError("rate limited")

    monkeypatch.setattr(index, "_download", failed)
    with pytest.raises(ValueError, match="rate limited"):
        index._read(settings, "SPX", "5m")
    assert ("SPX", "5m") not in index._cache
    with pytest.raises(ValueError, match="disabled"):
        index._read(Settings(_env_file=None, index_data_mode="off"), "SPX", "5m")


@pytest.mark.parametrize("symbol", list(index.INDEX_SYMBOLS))
def test_index_routes_are_informational_and_never_use_stock_or_execution(monkeypatch, symbol):
    current = datetime.now(UTC)
    # A completed prior weekday's session, independent of current test clock.
    day = current.astimezone(NEW_YORK).date() - timedelta(days=1)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    opened = datetime.combine(day, datetime.min.time(), NEW_YORK).replace(hour=9, minute=30)
    result = fixture(symbol, [opened + timedelta(minutes=i) for i in range(0, 30, 5)])
    monkeypatch.setattr(index, "_download", lambda *_: result)

    def forbidden(*_):
        pytest.fail("Index research cannot enter the stock/council provider")

    monkeypatch.setattr(main, "build_market_data_provider", forbidden)
    monkeypatch.setattr(main, "DecisionPipeline", forbidden)
    cfg = Settings(_env_file=None, market_data_mode="demo", professor_gex_workbook="")
    main.app.dependency_overrides[get_settings] = lambda: cfg
    client = TestClient(main.app)
    bars = client.get(f"/api/v1/chart?symbol={symbol}&timeframe=15Min").json()
    assert bars["asset_class"] == "index" and bars["informational_only"]
    assert not bars["volume_available"] and len(bars["bars"]) == 2
    assert bars["volume_rsi_signals"] == []
    tick = client.get(f"/api/v1/live-tape?symbol={symbol}").json()
    assert tick["kind"] == "index_level" and tick["informational_only"]
    assert tick["bid"] is None and tick["day_change_pct"] is None
    monkeypatch.setattr(index, "_download", lambda *_: (_ for _ in ()).throw(ValueError("outage")))
    index._cache.clear()
    assert client.get(f"/api/v1/chart?symbol={symbol}").status_code == 503


def test_index_structure_without_chain_cannot_create_gex_iv_or_overnight(monkeypatch):
    now = datetime.now(UTC)
    bars = [
        PricePoint(
            timestamp=now - timedelta(days=i), open=100, high=102, low=99, close=101, volume=0
        )
        for i in range(60, 0, -1)
    ]
    from regimeshift.domain.models import ChartSnapshot, LiveMarketTick

    monkeypatch.setattr(
        context,
        "get_index_level",
        lambda *_: LiveMarketTick(
            symbol="NDX",
            price=101,
            as_of=now,
            source=index.SOURCE,
            kind="index_level",
            informational_only=True,
        ),
    )
    monkeypatch.setattr(
        context,
        "get_index_chart",
        lambda *_: ChartSnapshot(
            symbol="NDX", timeframe="1Day", bars=bars, generated_at=now, source=index.SOURCE
        ),
    )
    monkeypatch.setattr(context, "build_options_provider", lambda *_: pytest.fail("No chain proxy"))
    data = context.get_chart_context(Settings(_env_file=None), "NDX")
    assert data.underlying_price == 101 and data.iv_levels.prior_day_high == 102
    assert data.iv_levels.session_upper is None and data.options_microstructure is None
    assert data.structural_levels.session_vwap is None and data.volume_profile is None
    assert data.overnight.status == "unavailable" and data.workbook_gex is None


@pytest.mark.parametrize("bad", ["old", "future", "missing", "price"])
def test_index_level_requires_valid_source_time_and_price(monkeypatch, bad):
    result = fixture()
    result["meta"]["regularMarketTime"] = datetime.now(UTC).timestamp()
    if bad == "old":
        result["meta"]["regularMarketTime"] -= 5 * 86400
    elif bad == "future":
        result["meta"]["regularMarketTime"] += 120
    elif bad == "missing":
        result["meta"]["regularMarketTime"] = None
    else:
        result["meta"]["regularMarketPrice"] = float("nan")
    monkeypatch.setattr(index, "_download", lambda *_: result)
    with pytest.raises(ValueError):
        index.get_index_level(Settings(_env_file=None), "SPX")


def test_daily_index_chart_excludes_today_and_keeps_missing_volume_explicit(monkeypatch):
    today = datetime.now(UTC).astimezone(NEW_YORK).date()
    prior = today - timedelta(days=1)
    while prior.weekday() >= 5:
        prior -= timedelta(days=1)
    stamps = [
        datetime.combine(d, datetime.min.time(), NEW_YORK).replace(hour=9, minute=30)
        for d in [prior, today]
    ]
    monkeypatch.setattr(index, "_download", lambda *_: fixture(stamps=stamps))
    result = index.get_index_chart(Settings(_env_file=None), "SPX", "1Day", 100)
    assert len(result.bars) == 1 and result.bars[0].timestamp == stamps[0]
    assert result.bar_ends[0].astimezone(NEW_YORK).hour == 16
    assert result.informational_only and not result.volume_available


def test_cached_provisional_candle_cannot_be_promoted_by_wall_clock(monkeypatch):
    result = fixture()
    # Data arrived at 10:59 ET; 10:45-11:00 candle was still provisional then.
    result["_received_at"] = NOW - timedelta(minutes=1)
    monkeypatch.setattr(index, "_read", lambda *_: result)
    with pytest.raises(ValueError, match="completed"):
        index.get_index_chart(Settings(_env_file=None), "SPX", "15Min", 100)
