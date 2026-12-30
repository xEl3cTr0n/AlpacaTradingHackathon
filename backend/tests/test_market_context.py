"""Market context is strictly separate from the order and signal paths."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from regimeshift.domain.models import PricePoint
from regimeshift.domain.opportunities import Session
from regimeshift.main import app
from regimeshift.services import market_context as context

NOW = datetime(2026, 12, 22, 18, tzinfo=UTC)


def reports():
    return [
        {
            "cftc_contract_market_code": "13874A",
            "report_date_as_yyyy_mm_dd": (NOW.date() - timedelta(days=2 + 4 * i)).isoformat(),
            "open_interest_all": "200",
            "lev_money_positions_long": str(100 - i),
            "lev_money_positions_short": "115",
            "asset_mgr_positions_long": str(100 + i),
            "asset_mgr_positions_short": "75",
        }
        for i in range(53)
    ]


def test_oi_and_changes_use_distinct_reports_and_observation_time():
    p = context.positioning(reports(), NOW)
    assert p.observed_at == NOW and not p.stale
    assert p.leveraged_funds.net == -15 and p.leveraged_funds.change == 1
    assert p.leveraged_funds.oi_fraction == -0.075
    assert p.leveraged_funds.percentile == 1 and p.asset_managers.percentile == 0
    assert context.positioning(reports(), NOW + timedelta(days=9)).stale
    rows = reports()
    rows[4] = rows[5]
    with pytest.raises(ValueError):
        context.positioning(rows, NOW)


class CalendarData:
    def calendar(self, start, end):
        dates = [NOW - timedelta(days=i) for i in range(35)]
        return [
            Session(date=d.date(), open=d.replace(hour=14), close=d.replace(hour=21))
            for d in reversed(dates)
            if d.weekday() < 5
        ]

    def bars(self, symbols, interval, start, end):
        assert symbols == ["RSP", "SPY"] and interval == "1Day"
        return {
            key: [
                PricePoint(timestamp=s.open, close=100 if key == "SPY" else 100 - i, volume=100)
                for i, s in enumerate(reversed(self.calendar(start, end)))
            ]
            for key in symbols
        }


def test_uses_completed_sessions_and_rejects_gaps(monkeypatch):
    data = CalendarData()
    result = context.relative_strength(data, NOW)
    assert result.session == NOW.date() - timedelta(days=1)
    assert result.ratio == 0.99 and result.change_5 == pytest.approx(99 / 94 - 1)
    assert result.range_position_20 == 1
    bars = data.bars(["RSP", "SPY"], "1Day", NOW, NOW)
    bars["RSP"].pop(2)
    monkeypatch.setattr(data, "bars", lambda *_: bars)
    with pytest.raises(ValueError):
        context.relative_strength(data, NOW)


def test_missing_broker_context_does_not_hide_positioning(monkeypatch):
    def no_quotes(_):
        raise ValueError("missing")

    monkeypatch.setattr(context, "_strength", no_quotes)
    monkeypatch.setattr(context, "_public_report", lambda: context.positioning(reports(), NOW))
    response = TestClient(app).get("/api/v1/research/market-context")
    assert response.status_code == 200
    body = response.json()
    assert body["research_only"] and not body["execution_eligible"]
    assert body["relative_strength"] is None
    assert body["positioning"]["leveraged_funds"]["net"] == -15
