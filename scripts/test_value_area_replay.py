import pandas as pd
import pytest
from value_area_replay import NY, profile, retest


def bars():
    return pd.DataFrame(
        {"high": 102.0, "low": 101.0, "close": 101.5, "open": 101.25, "volume": 100},
        index=pd.date_range("2026-12-23 09:30", periods=78, freq="5min", tz=NY),
    )


@pytest.mark.parametrize("d", [1, -1])
def test_reclaim_has_to_confirm_later(d):
    data = bars()
    data.iloc[6] = [102, 99, 101, 101, 100]
    data.iloc[7] = [103, 100, 102, 101, 100]
    data.iloc[8] = [104, 100, 103, 102, 100]
    if d < 0:
        data[["high", "low", "open", "close"]] = (
            200 - data[["low", "high", "open", "close"]].to_numpy()
        )
    assert retest(data, d, 100) == (6, 8)
    data.loc[data.index[8], "low" if d > 0 else "high"] = 100 - 2 * d
    assert retest(data, d, 100) == (6, None)


def test_expired_and_absent():
    data = bars()
    assert retest(data, 1, 100) == (None, None)
    data.iloc[6] = [102, 99, 101, 101, 100]
    data.iloc[10] = [104, 100, 103, 102, 100]
    assert retest(data, 1, 100) == (6, None)
    assert profile(data, 78) is not None
    assert profile(data.drop(data.index[4]), 78) is None
