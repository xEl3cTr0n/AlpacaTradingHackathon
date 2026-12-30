"""Causality, data quality and budget checks for the SPX research scan."""

from datetime import date

import pandas as pd
import pytest
from spx_turns import (
    NY,
    candidates,
    confirmations,
    evaluate,
    paper,
    price_gate,
    profile,
    symbol,
)


def sample():
    idx = pd.date_range("2026-11-12 09:30", tz=NY, periods=20, freq="5min")
    frame = pd.DataFrame(
        [[100.0, 102.0, 98.0, 100.0]] * 20,
        index=idx,
        columns=["open", "high", "low", "close"],
    )
    frame.iloc[6] = [100, 101, 97, 100]
    frame.iloc[7] = [100, 103, 98, 102]
    context = {"levels": {95: 12}}
    return frame, context


def test_signal_prefix_and_no_future_prices():
    df, ctx = sample()
    e = candidates(df.iloc[:7], ctx)[0]
    assert candidates(df, ctx)[0] == e
    assert e["time"].startswith("2026-11-12 10:05")
    c, p = [symbol(df.index[0].date(), 100, r) for r in "CP"]
    prices = {
        c: {"602": [1, 1, 8], "604": [2, 2, 8]},
        p: {"602": [3, 3, 8], "604": [2, 2, 8]},
    }
    price_gate(e, prices, 5000)
    assert e["qualified"] and e["qty"] == 1
    assert not confirmations([e], df.iloc[:7], prices, 5000)
    prices[c]["606"] = [60, 80, 20]
    replay = candidates(df, ctx)[0]
    price_gate(replay, prices, 5000)
    assert e == replay
    evaluate(e, df)
    paper([e], prices)
    assert e["paper"] == "Above limit" and "pnl" not in e
    low_budget = candidates(df, ctx)[0]
    price_gate(low_budget, prices, 100)
    assert low_budget["qty"] == 0 and low_budget["reason"] == "Over budget"
    del prices[c]["604"]
    missing = candidates(df, ctx)[0]
    price_gate(missing, prices, 5000)
    assert not missing["qualified"] and missing["reason"] == "Missing option minute"


def test_later_extreme_counts_even_after_stop():
    df, ctx = sample()
    e = candidates(df, ctx)[0]
    df.iloc[7] = [100, 100, 94, 95]
    df.iloc[12] = [95, 97, 85, 96]
    evaluate(e, df)
    assert e["exit_i"] == 7 and e["index_points"] == -5
    assert e["miss"] == 15 and e["capture"] < 0


def test_no_same_day_exposure(tmp_path):
    with pytest.raises(ValueError, match="prior session"):
        profile(tmp_path, date(2026, 11, 12), date(2026, 11, 12), 7000)
