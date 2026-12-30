from datetime import UTC, datetime

import pytest
from regimeshift.domain.models import PricePoint
from regimeshift.domain.opportunities import Session
from review_etfs import (
    MIN,
    SYMBOLS,
    outcome,
    review,
    save_review,
    session_rows,
    setup_times,
)

START = datetime(2026, 12, 28, 14, 30, tzinfo=UTC)
DAY = Session(date=START.date(), open=START, close=START + 390 * MIN)


def bars():
    return [
        PricePoint(
            timestamp=START + i * MIN,
            open=100,
            high=101,
            low=99,
            close=100,
            vwap=100,
            volume=10,
        )
        for i in range(390)
    ]


def test_first_break_needs_both_and_cannot_see_future_prices():
    a, b = bars(), bars()
    a[5].high = a[5].close = 102
    assert not list(setup_times([a, b]))
    b[5].high = b[5].close = 102
    expected = [(6, "5m range + VWAP", 1)]
    assert list(setup_times([a[:6], b[:6]])) == expected
    for lane in [a, b]:
        lane[6].high = lane[6].close = 107
        lane[20].low = lane[20].close = 94
        lane[21].high = lane[21].close = 140
    assert list(setup_times([a, b])) == expected + [(21, "5m range + VWAP", -1)]
    assert outcome(a, 6, 1) == {
        "entry": 100,
        "exit": 94,
        "move": -6,
        "worst": -6,
        "best": 7,
    }
    assert outcome(a, 6, -1)["worst"] == -7


def test_opening_range_and_vwap_change_use_completed_minutes():
    a = bars()
    a[34].high = a[34].close = 103
    a[35].low = a[35].close = 99.5
    assert list(setup_times([a, a])) == [
        (35, "5m range + VWAP", 1),
        (35, "5m VWAP agreement", 1),
        (36, "30m re-entry", -1),
    ]


def test_gap_and_duplicate_are_rejected():
    a = bars()
    with pytest.raises(ValueError):
        session_rows(a[:-1], DAY)
    a[14] = a[13]
    with pytest.raises(ValueError):
        session_rows(a, DAY)


def test_no_partial_session_or_overwrite(tmp_path):
    class Data:
        def calendar(self, start, end):
            return [DAY]

        def bars(self, symbols, frame, start, end, *, feed):
            assert symbols == SYMBOLS and feed == "sip" and end < DAY.close
            return {s: bars() for s in symbols}

    with pytest.raises(ValueError):
        review(Data(), DAY.close + 15 * MIN, DAY.date, 1, False)
    r = review(Data(), DAY.close + 16 * MIN, DAY.date, 1, False)
    assert r["setups"] == [] and "board" not in r
    path = save_review(r, tmp_path)
    assert "Terminal replay skipped" in path.read_text()
    with pytest.raises(FileExistsError):
        save_review(r, tmp_path)
