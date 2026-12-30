"""Paper-only session value study. No orders, options fills or bid/ask inference."""

import argparse
import itertools
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
from regimeshift.domain.levels import calculate_volume_profile
from regimeshift.domain.models import PricePoint

NY = ZoneInfo("America/New_York")
OUT = Path(__file__).resolve().parents[1] / ".research/value-context"
TICKERS = ("SPY", "QQQ", "NVDA", "MU")
STEP = pd.Timedelta(minutes=5)


def refresh(ticker):
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
    from regimeshift.config import Settings

    s = Settings()
    client = StockHistoricalDataClient(
        s.alpaca_api_key, s.alpaca_secret_key.get_secret_value()
    )
    req = StockBarsRequest(
        symbol_or_symbols=ticker,
        timeframe=TimeFrame(5, TimeFrameUnit.Minute),
        feed=DataFeed.SIP,
        adjustment=Adjustment.SPLIT,
        start=datetime(2026, 6, 15, tzinfo=NY),
        end=datetime(2026, 12, 23, 16, tzinfo=NY),
    )
    df = client.get_stock_bars(req).df.loc[ticker].tz_convert(NY)
    df.between_time("04:00", "15:59")[
        ["open", "high", "low", "close", "volume"]
    ].to_csv(OUT / f"{ticker}.csv")


def profile(bars, length):
    if len(bars) != length or not bars.index.to_series().diff().dropna().eq(STEP).all():
        return None
    vp = calculate_volume_profile(
        [
            PricePoint(
                timestamp=r.Index,
                open=r.open,
                high=r.high,
                low=r.low,
                close=r.close,
                volume=r.volume,
            )
            for r in bars.itertuples()
        ]
    )
    return vp if vp.val is not None and vp.vah is not None else None


def retest(bars, d, level):
    # First qualifying retest of the prior edge after 10 ET. No repeated tries.
    for i in range(6, 18):
        b = bars.iloc[i]
        wick, trigger = (b.low, b.high) if d == 1 else (b.high, b.low)
        if (
            d * (wick - level) > 0
            or d * (b.close - level) <= 0
            or d * (bars.close.iloc[i - 1] - level) <= 0
        ):
            continue
        for j in range(i + 1, i + 4):
            c = bars.iloc[j]
            if d * ((c.low if d == 1 else c.high) - wick) < 0:
                return i, None
            if d * (c.close - trigger) > 0:
                return i, j
        return i, None
    return None, None


def simulate(symbol, df):
    if (
        df.index.has_duplicates
        or not df.index.is_monotonic_increasing
        or df.isna().any().any()
        or (df.volume <= 0).any()
    ):
        raise ValueError("Check bars")
    hist = []
    rows = []
    for date, day in df.groupby(df.index.date):
        cash = day.between_time("09:30", "15:59")
        prior = hist[-3:]
        hist.append(profile(cash, 78))
        if str(date) < "2026-06-23" or len(prior) < 3 or not all(prior):
            continue
        if len(cash) < 27 or not cash.index[:27].equals(
            pd.date_range(f"{date} 09:30", periods=27, freq=STEP, tz=NY)
        ):
            continue
        p = prior[-1]
        pm = profile(day.between_time("04:00", "09:29"), 66)
        d = (
            1
            if cash.close.iloc[4:6].min() > p.vah
            else -1
            if cash.close.iloc[4:6].max() < p.val
            else 0
        )
        if not d:
            continue
        level = p.vah if d == 1 else p.val
        aligned = all(
            d * (getattr(right, attr) - getattr(left, attr)) > 0
            for left, right in itertools.pairwise(prior)
            for attr in ("val", "poc", "vah")
        )
        pm_ok = (pm.val > p.vah if d == 1 else pm.vah < p.val) if pm else None
        first, confirmed = retest(cash, d, level)
        for name, i in [("accept", 5), ("reject", first), ("retest", confirmed)]:
            if i is None:
                continue
            entry = cash.iloc[i + 1].open
            exit_price = cash.iloc[i + 6].close
            rows.append(
                {
                    "ticker": symbol,
                    "date": str(date),
                    "test": name,
                    "side": d,
                    "prior_val": p.val,
                    "prior_poc": p.poc,
                    "prior_vah": p.vah,
                    "stacked": aligned,
                    "pre": pm_ok,
                    "entry_at": cash.index[i + 1].isoformat(),
                    "entry": entry,
                    "exit": exit_price,
                    "bp": d * (exit_price / entry - 1) * 10000,
                }
            )
    return rows


def report(data):
    for k, frame in data.groupby("test"):
        for label, group in [
            ("all", frame),
            ("stack", frame[frame.stacked]),
            ("pre", frame[frame.pre.eq(True)]),
            ("both", frame[frame.stacked & frame.pre.eq(True)]),
        ]:
            print(
                k,
                label,
                len(group),
                group.date.nunique(),
                round(100 * group.bp.gt(0).mean(), 1),
                round(group.bp.mean(), 2),
                round(group.bp.median(), 2),
            )
    print(data.groupby(["test", "ticker"]).bp.agg(["size", "mean", "median"]).round(2))
    print(
        data.groupby(["test", data.date.ge("2026-10-01").rename("oct_onward")])
        .bp.agg(["size", "mean", "median"])
        .round(2)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    records = []
    for ticker in TICKERS:
        if args.refresh:
            refresh(ticker)
        candles = pd.read_csv(OUT / f"{ticker}.csv", index_col=0)
        candles.index = pd.to_datetime(candles.index, utc=True).tz_convert(NY)
        records.extend(simulate(ticker, candles))
    events = pd.DataFrame(records)
    events.to_csv(OUT / "events.csv", index=False)
    report(events)
