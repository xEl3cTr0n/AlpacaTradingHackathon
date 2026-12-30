from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from regimeshift.services.vix_context import summarize_vix

TODAY = date(2026, 12, 27)


def contract(symbol, oi, strike, *, day=4, expiration=3, side="call"):
    return SimpleNamespace(
        symbol=symbol,
        underlying_symbol="VIX",
        root_symbol="VIXW",
        type=side,
        open_interest_date=TODAY - timedelta(days=day) if day is not None else None,
        open_interest=oi,
        strike_price=strike,
        expiration_date=TODAY + timedelta(days=expiration),
    )


def test_vix_rankings_do_not_mix_observation_dates_or_expirations():
    data = summarize_vix(
        [
            contract("a", 122, 21),
            contract("b", 154, 23),
            contract("c", 400, 24, day=8),
            contract("d", 900, 22, day=-1),
            contract("e", 900, 20, expiration=10),
            contract("f", 12, 18, side="put"),
            contract("g", 999, 19, day=None),
        ],
        TODAY,
    )
    assert data.research_only and data.gamma_status == "unavailable"
    assert data.oi_date == TODAY - timedelta(days=4)
    front, back = data.expirations
    assert (front.dated, front.listed) == (3, 6)
    assert front.call.strike == 23 and front.put.strike == 18
    assert back.call.strike == 20 and back.put is None


def test_vix_rejects_duplicates_and_cross_symbol_records():
    item = contract("v", 42, 20)
    with pytest.raises(ValueError):
        summarize_vix([item, item], TODAY)
    item.underlying_symbol = "SPX"
    with pytest.raises(ValueError):
        summarize_vix([item], TODAY)


def test_vix_missing_dates_cannot_imply_observed_interest():
    result = summarize_vix([contract("missing", 1, 20, day=None)], TODAY)
    assert result.oi_date is None and result.expirations[0].call is None
