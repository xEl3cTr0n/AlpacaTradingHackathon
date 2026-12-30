"""Historical paired-quote illustration only. Never opens a position."""

from datetime import date, timedelta
from pathlib import Path
from statistics import mean

import pandas as pd

ROOT = Path(__file__).resolve().parents[1] / ".research"
OUT = ROOT / "calendar-review"


def ovx():
    series = (
        pd.read_csv(OUT / "ovx.csv", index_col="DATE", parse_dates=True)["OVX"]
        .dropna()
        .sort_index()
    )
    series = series.loc[:"2026-12-23"]
    assert series.index.is_unique and series.gt(0).all()
    trailing = series.rolling(252)
    low, high = trailing.min(), trailing.max()
    rank = 100 * (series - low) / (high - low)
    percentile = 100 * (trailing.rank(method="min") - 1) / 252
    horizon = 63
    eligible = pd.DataFrame(
        {
            "ovx": series,
            "rank": rank,
            "percentile": percentile,
            "exit": series.index.to_series().shift(-horizon),
            "change": series.shift(-horizon) - series,
        }
    ).dropna()
    selected = []
    for i, row in enumerate(eligible.itertuples()):
        if (
            row.rank < 10
            and row.percentile < 10
            and (not selected or i - selected[-1] >= horizon)
        ):
            selected.append(i)
    episodes = eligible.iloc[selected]
    episodes.to_csv(OUT / "ovx-episodes.csv", float_format="%.4f")
    for label, sample in [("Low IV", episodes), ("All rolling dates", eligible)]:
        print(
            label,
            sample.index.min(),
            sample.index.max(),
            len(sample),
            sample.change.gt(0).sum(),
            sample.change.median(),
            sample.change.min(),
            sample.change.max(),
        )
    for d in ["2026-12-09", "2026-12-10", "2026-12-23"]:
        window = series.loc[:d].tail(252)
        assert len(window) == 252 and window.index[-1] == pd.Timestamp(d)
        last = window.iloc[-1]
        print(
            d,
            last,
            round(100 * (last - window.min()) / (window.max() - window.min()), 2),
            round(100 * (window < last).mean(), 2),
        )


def quotes(path, day):
    data = pd.read_csv(
        path,
        usecols=[
            "UnderlyingSymbol",
            "UnderlyingPrice",
            "OptionSymbol",
            "Expiration",
            "Type",
            "Strike",
            "DataDate",
            "Bid",
            "Ask",
            "Theta",
            "Vega",
            "Gamma",
        ],
    )
    if not (
        data.UnderlyingSymbol.eq("SPXW").all()
        and data.UnderlyingPrice.nunique() == 1
        and pd.to_datetime(data.DataDate)
        .eq(pd.Timestamp(day) + pd.Timedelta(hours=16))
        .all()
    ):
        raise ValueError(f"Unexpected symbol or snapshot {day}")
    data["Expiration"] = pd.to_datetime(data.Expiration).dt.date
    indexed = data.set_index(["Expiration", "Strike", "Type"])
    if not indexed.index.is_unique:
        raise ValueError("Duplicate contract")
    return indexed


def mark(frame, legs):
    mid, half, theta, vega, gamma = 0, 0, 0, 0, 0
    for expiry, strike, right, sign in legs:
        contract = frame.loc[(expiry, strike, right)]
        if (
            contract.OptionSymbol
            != f"SPXW{expiry:%y%m%d}{right[0].upper()}{int(strike * 1000):08d}"
        ):
            raise ValueError("Contract mismatch")
        if not 0 < contract.Bid <= contract.Ask or pd.isna(contract.Ask):
            raise ValueError("No valid two-sided quote")
        mid += sign * (contract.Ask + contract.Bid) / 2
        half += (contract.Ask - contract.Bid) / 2
        theta += sign * contract.Theta
        vega += sign * contract.Vega
        gamma += sign * contract.Gamma
    return mid, half, theta, vega, gamma


def replay():
    files = {
        date.fromisoformat(f.stem[-8:]): f
        for sub in ("gex-audit/data", "gex-daily/source")
        for f in (ROOT / sub).glob("L3_SPXW_????????.csv")
    }
    results = []
    for day in sorted(files):
        nxt = day + timedelta(days=3 if day.weekday() == 4 else 1)
        if nxt not in files or day < date(2026, 11, 9) or nxt > date(2026, 12, 22):
            continue
        try:
            a, b = quotes(files[day], day), quotes(files[nxt], nxt)
            ref = pd.read_csv(
                files[day].with_name(f"L3_SPX_{day:%Y%m%d}.csv"), nrows=1
            ).UnderlyingPrice.iloc[0]
            if abs(ref - a.UnderlyingPrice.iloc[0]) > ref * 0.005:
                raise ValueError("Inconsistent spot")
            expiries = sorted(set(a.index.get_level_values(0)))
            near, far = [
                min(expiries, key=lambda x: (abs((x - day).days - n), x))
                for n in [7, 35]
            ]
            if abs((near - day).days - 7) > 2 or abs((far - day).days - 35) > 2:
                raise ValueError("Maturity out of range")
            common = sorted(
                set(a.loc[near].index.get_level_values(0))
                & set(a.loc[far].index.get_level_values(0))
            )
            put, atm, call = [
                min(common, key=lambda k: abs(k - ref * m)) for m in [0.99, 1, 1.01]
            ]
            if not put < atm < call:
                raise ValueError("Missing strikes")
            strategies = {
                "double calendar": [
                    (expiry, k, side, sign)
                    for k, side in [(put, "put"), (call, "call")]
                    for expiry, sign in [(near, -1), (far, 1)]
                ],
                "straddle": [(far, atm, right, 1) for right in ("call", "put")],
            }
            pair = []
            for label, legs in strategies.items():
                start, h1, theta, vega, gamma = mark(a, legs)
                end, h2, *_ = mark(b, legs)
                pair.append(
                    {
                        "day": day,
                        "exit": nxt,
                        "structure": label,
                        "near": near if label == "double calendar" else None,
                        "far": far,
                        "strikes": "/".join(
                            str(k) for k in sorted({leg[1] for leg in legs})
                        ),
                        "positive_theta": theta > 0,
                        "positive_vega": vega > 0,
                        "negative_gamma": gamma < 0,
                        "debit_mid_usd": round(start * 100, 2),
                        "mid_pnl_usd": round((end - start) * 100, 2),
                        "cross_pnl_usd": round((end - start - h1 - h2) * 100, 2),
                    }
                )
            results.extend(pair)
        except (KeyError, ValueError) as exc:
            print("Skipped", day, str(exc))
    out = pd.DataFrame(results)
    out.to_csv(OUT / "paired-marks.csv", index=False)
    for group, g in out.groupby("structure"):
        print(
            group,
            len(g),
            g[["positive_theta", "positive_vega", "negative_gamma"]].sum().to_dict(),
        )
        for col in ("mid_pnl_usd", "cross_pnl_usd"):
            print(
                col,
                g[col].gt(0).sum(),
                round(mean(g[col]), 2),
                g[col].median(),
                g[col].min(),
                g[col].max(),
            )


if __name__ == "__main__":
    ovx()
    replay()
