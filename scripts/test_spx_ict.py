"""Prefix invariance, entry accounting, and hindsight boundaries for the ICT replay."""

import numpy as np
import pandas as pd
import pytest
import spx_ict as study


def sample(n=390):
    clock = pd.date_range("2026-12-09 09:30", periods=n, freq="min", tz=study.NY)
    rng = np.random.default_rng(220)
    p = 7300 + np.cumsum(rng.normal(size=n))
    left = np.r_[7300, p[:-1]]
    return pd.DataFrame(
        {
            "open": left,
            "high": np.maximum(left, p) + 0.1,
            "low": np.minimum(left, p) - 0.1,
            "close": p,
        },
        index=clock,
    ).round(2)


def test_missing_minute_cannot_make_full_bar():
    df = sample(10)
    assert len(study.aggregate(df, 5)) == 2
    bars = study.aggregate(df.drop(df.index[3]), 5)
    assert bars.index.tolist() == [df.index[5]]
    assert bars.close.iloc[0] == df.close.iloc[-1]


def test_flip_cannot_retest_on_creation_and_only_flips_once():
    zones, marks = study.update_zones([(1, "FVG", 100, 101)], 102, 98, 99)
    assert marks == {1: [], -1: ["flip"]}
    assert zones == [(-1, "iFVG", 100, 101)]
    zones, marks = study.update_zones(zones, 101, 99, 100)
    assert marks[-1] == ["iFVG"]
    assert study.update_zones(zones, 103, 99, 102) == ([], {1: [], -1: []})


def test_no_future_bars_in_ict_or_price_signals():
    df = sample()
    df.iloc[60:100] = [7300, 7301, 7299, 7300]
    df.iloc[100] = [7299.4, 7300, 7298.8, 7299.7]
    peer = df.copy()
    peer["low"] = 7000
    peer.iloc[100] = [7300, 7500, 7100, 7300]
    peer["high"] = 7600
    watches = study.watches(df, peer, 1, {})
    assert watches[df.index[100]][0] == 1
    for n in (160, 279, 350):
        partial = study.watches(df.iloc[:n], peer.iloc[:n], 1, {})
        assert partial == {t: v for t, v in watches.items() if t < df.index[n]}
        ctx = {"levels": {7300: 1.0}}
        events = list(study.scan(df, 1, ctx, watches))
        assert events
        assert list(study.scan(df.iloc[:n], 1, ctx, partial)) == [
            e for e in events if pd.Timestamp(e["time"]) <= df.index[n]
        ]


def test_classic_matches_old_on_identical_five_minute_bars():
    df = sample()
    ctx = {"levels": {7300: 10.0}}
    old = study.base.candidates(study.aggregate(df, 5), ctx)
    new = list(study.scan(df, 5, ctx, {}))
    assert old and len(old) == len(new)
    for a, b in zip(old, new, strict=True):
        assert all(a[k] == b[k] for k in a if k != "i")


def test_retest_observes_only_next_five_closes_and_cancels_breach():
    df = sample()
    df.iloc[50:56] = [100, 104, 100, 102]
    e = {"time": str(df.index[50]), "wick": 100, "side": 1}
    df.iloc[55] = [100, 101, 100, 100.5]
    assert study.retest(e, df) is None
    df.iloc[54] = [100, 101, 100, 100.5]
    assert study.retest(e, df)["time"] == str(df.index[55])
    df.iloc[54] = [100, 101, 99, 100.5]
    assert study.retest(e, df) is None


@pytest.mark.parametrize("side", [1, -1])
def test_outcome_uses_fixed_window_and_counts_early_signal(side):
    df = sample()
    df.iloc[:] = [100, 101, 99, 100]
    for i in (49, 130):
        df.iloc[i] = [100, 150, 50, 100]
    df.iloc[80] = [100, 105, 95, 100]
    e = {
        "time": str(df.index[70]),
        "spot": 100,
        "side": side,
        "wick": 100 - side,
        "scale": 1,
    }
    study.label(e, df)
    assert e["miss"] == 5 and e["lag"] == -10 and e["full_miss"] == 50
    assert e["exit_time"] == str(df.index[130])
    assert study.summarize([e])["timely"] == 0


def test_non_aligned_simulation_uses_entry_plus_one_and_exit_plus_one():
    df = sample()
    e = {
        "time": str(df.index[43]),
        "exit_time": str(df.index[48]),
        "qty": 1,
        "limit": 5,
        "contract": "demo",
    }
    later = dict(e, time=str(df.index[47]), exit_time=str(df.index[52]))
    marks = {"demo": {"614": [2, 2, 10], "619": [3, 3, 10]}}
    a, b = study.replay([later, e], marks)
    assert a["debit"] == 2.04 and a["credit"] == 2.94 and a["pnl"] == 88
    assert b["paper"] == "Overlap"
    assert "pnl" not in e


def test_chart_reuses_dated_ict_and_never_embeds_outcomes():
    ctx = {"date": "2026-12-09", "source": "2026-12-08", "levels": {7300: 100}}
    text = study.chart([{"context": ctx, "events": [{"pnl": 123456}]}])
    assert "20261209 =>" in text and "123456" not in text
    assert 'mode = input.string("Balanced"' in text
    assert "spike = false" in text and "__NODES__" not in text
    ctx["source"] = ctx["date"]
    with pytest.raises(ValueError):
        study.chart([{"context": ctx}])
