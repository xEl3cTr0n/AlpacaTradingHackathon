"""Reproducible research replay of SPXW premiums, prior GEX and ICT reversal watches."""

import argparse
import json
import math
from datetime import date
from statistics import median

import httpx
import numpy as np
import pandas as pd
import spx_turns as base
from regimeshift.services.index_data import INDEX_SYMBOLS, validate_payload

OUT = base.ROOT / ".research" / "ict-study"
ORIG = base.ROOT / ".research" / "spx-turns"
NY, MIN = base.NY, base.MIN
FRAMES = (1, 2, 3, 5, 10, 15)
COLS = ["open", "high", "low", "close"]


def history(symbol, start, stop, offline):
    """Freeze completed days in week-size blocks. Never interpolate a missing bar."""
    frames = []
    for day in pd.date_range(start, stop, freq="7D", inclusive="left", tz=NY):
        end = min(day + pd.DateOffset(days=7), pd.Timestamp(stop, tz=NY))
        path = OUT / f"{symbol}-{day.date()}-{end.date()}.csv"
        if not path.exists():
            if offline:
                raise FileNotFoundError(path)
            res = httpx.get(
                "https://query1.finance.yahoo.com/v8/finance/chart/"
                + INDEX_SYMBOLS[symbol],
                params={
                    "period1": int(day.timestamp()),
                    "period2": int(end.timestamp()),
                    "interval": "1m",
                },
                headers={"User-Agent": "RegimeShiftResearch/0.1"},
                timeout=25,
            )
            res.raise_for_status()
            data = validate_payload(res.json(), symbol)
            if data["meta"].get("dataGranularity") != "1m":
                raise ValueError("Wrong bar interval")
            index = pd.to_datetime(data["timestamp"], unit="s", utc=True).tz_convert(NY)
            part = pd.DataFrame(data["indicators"]["quote"][0], index=index)[
                COLS
            ].round(2)
            part = part.loc[(part.index >= day) & (part.index < end)].between_time(
                "09:30", "15:59"
            )
            part.to_csv(path)
        frames.append(pd.read_csv(path, index_col=0))
    df = pd.concat(frames)
    df.index = pd.to_datetime(df.index, utc=True).tz_convert(NY)
    if df.index.has_duplicates or not df.index.is_monotonic_increasing:
        raise ValueError("Invalid minute timestamps")
    return df


def valid(df):
    return bool(
        np.isfinite(df).all().all()
        and (df.low > 0).all()
        and (df.low <= df[["open", "close"]].min(axis=1)).all()
        and (df.high >= df[["open", "close"]].max(axis=1)).all()
    )


def aggregate(df, minutes):
    bars = df.resample(f"{minutes}min", origin="start_day").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}
    )
    return bars[
        df.close.resample(f"{minutes}min", origin="start_day").count() == minutes
    ]


def wilder(values, n=14):
    result = np.full(len(values), np.nan)
    for i in range(n - 1, len(values)):
        result[i] = (
            np.mean(values[:n])
            if i == n - 1
            else (result[i - 1] * (n - 1) + values[i]) / n
        )
    return result


def update_zones(zones, h, l, c):
    keep, marks = [], {1: [], -1: []}
    for side, kind, lo, hi in zones:
        if c < lo if side == 1 else c > hi:
            if kind == "FVG":
                marks[-side].append("flip")
                keep.append((-side, "iFVG", lo, hi))
        else:
            if l <= hi and h >= lo:
                marks[side].append(kind)
            keep.append((side, kind, lo, hi))
    return keep, marks


def watches(df, peer, tf, previous):
    """ICT Balanced watch state machine. All evidence is available at candle close."""
    op, hi, lo, cl = df[COLS].to_numpy().T
    ph, pl = peer.reindex(df.index)[["high", "low"]].to_numpy().T
    prev = np.r_[cl[0], cl[:-1]]
    atr = wilder(np.maximum(hi, prev) - np.minimum(lo, prev))
    change = np.diff(cl)
    gain, loss = wilder(change.clip(min=0)), wilder((-change).clip(min=0))
    rsi = np.r_[np.nan, 100 * gain / np.maximum(gain + loss, 1e-10)]
    zones = []
    trend = 0
    pivot = {}
    last = {1: -100, -1: -100}
    armed = None
    result = {}
    for i, t in enumerate(df.index):
        h, l, c = hi[i], lo[i], cl[i]
        zones, marks = update_zones(zones, h, l, c)
        structure = ""
        for d, x in ((1, lo), (-1, hi)):
            if d in pivot:
                level, swept = pivot[d]
                if d * (x[i] - level) < 0 and d * (c - level) > 0 and not swept:
                    marks[d].append("swing")
                    pivot[d] = (level, True)
                if d * (c - level) < 0:
                    del pivot[d]
                    structure = "CHoCH" if trend == d else "BOS"
                    trend = -d
                    j = next(
                        (
                            j
                            for j in range(i - 1, max(-1, i - 13), -1)
                            if d * (cl[j] - op[j]) > 0
                        ),
                        None,
                    )
                    if j is not None:
                        zones.append((-d, "OB", lo[j], hi[j]))
            # A pivot cannot be known before the fifth subsequent close.
            if i >= 10 and np.argmin(d * x[i - 10 : i + 1][::-1]) == 5:
                pivot[d] = (x[i - 5], False)
        if i >= 2 and l > hi[i - 2] and l - hi[i - 2] >= 0.1 * atr[i]:
            zones.append((1, "FVG", hi[i - 2], l))
        if i >= 2 and h < lo[i - 2] and lo[i - 2] - h >= 0.1 * atr[i]:
            zones.append((-1, "FVG", h, lo[i - 2]))
        zones = zones[-30:]
        if i < 26:
            continue
        if armed:
            d, born, wick, trigger = armed
            if (
                t > df.index[i - 1] + tf * MIN
                or d * ((l if d == 1 else h) - wick) < 0
                or d * (c - trigger) > 0
                or i - born >= 3
            ):
                armed = None
            continue
        pdlo, pdhi = previous.get(t.date(), (np.nan, np.nan))
        if l < pdlo < c:
            marks[1].append("PDL")
        if h > pdhi > c:
            marks[-1].append("PDH")
        downside = l < min(lo[i - 12 : i])
        upside = h > max(hi[i - 12 : i])
        if downside == upside:
            continue
        d = 1 if downside else -1
        x, p = (lo, pl) if d == 1 else (hi, ph)
        j = i - 1 - np.argmin(d * x[i - 12 : i][::-1])
        distance = d * (c - x[i])
        if (
            i - last[d] <= 5
            or d * (c - x[j]) <= 0
            or not (0 < 0.55 * (h - l) <= distance <= 0.85 * atr[i - 1])
        ):
            continue
        mom = d * (rsi[i - 1] - 50) <= -15 or d * (rsi[i] - rsi[j]) > 0
        smt = np.isfinite(p[i - 12 : i + 1]).all() and d * p[i] > min(d * p[i - 12 : i])
        if mom or smt or marks[d]:
            last[d] = i
            armed = (d, i, x[i], h if d == 1 else l)
            result[t] = (
                d,
                {
                    "rsi": bool(mom),
                    "peer": bool(smt),
                    "location": sorted(set(marks[d])),
                    "trend": trend,
                    "structure": structure,
                },
            )
    return result


def scan(df, tf, ctx, ict):
    """Replay both the 30-minute sweep and the native 12-candle ICT watch."""
    bars = aggregate(df, tf)
    levels = ctx["levels"]
    for i, b in enumerate(bars.itertuples()):
        t = b.Index
        stamp = t + tf * MIN
        m = int((stamp - df.index[0]) / MIN)
        if not 35 <= m <= 325 or m - tf < 30:
            continue
        before = bars.iloc[i - 30 // tf : i]
        lo, hi = before.low.min(), before.high.max()
        ref = df.iloc[m - tf - 30 : m - tf]
        scale = float(
            (
                ref.high.to_numpy().reshape(6, 5).max(1)
                - ref.low.to_numpy().reshape(6, 5).min(1)
            ).mean()
        )
        if b.high <= b.low or scale <= 0:
            continue
        watch, features = ict.get(t, (0, {}))
        sweep = 0
        if (b.low < lo) != (b.high > hi):
            sweep = 1 if b.low < lo < b.close else -1 if b.high > hi > b.close else 0
        for d in (1, -1):
            wick = b.low if d > 0 else b.high
            delta = abs(b.close - wick)
            old = bool(d == sweep and 0.4 * (b.high - b.low) <= delta <= 1.2 * scale)
            if not old and d != watch:
                continue
            node = min(levels, key=lambda x: abs(x - wick))
            dist = round(abs(node - wick), 2)
            yield dict(
                time=str(stamp),
                tf=tf,
                side=d,
                spot=b.close,
                wick=wick,
                strike=5 * math.floor(b.close / 5 + 0.5),
                scale=round(scale, 4),
                node=node,
                gex_m=levels[node],
                near=dist <= max(5, 0.75 * scale),
                distance=dist,
                classic=old,
                ict=d == watch,
                **(features if d == watch else {}),
            )


def retest(e, df):
    """First subsequent 1m close within a point of the intact ICT wick."""
    d = e["side"]
    t = pd.Timestamp(e["time"])
    for b in df.loc[t : t + 4 * MIN].itertuples():
        stamp = b.Index + MIN
        if stamp.hour * 60 + stamp.minute > 895:
            return None
        if d * ((b.low if d == 1 else b.high) - e["wick"]) < 0:
            return None
        if abs(b.close - e["wick"]) <= 1:
            return dict(
                e,
                time=str(stamp),
                spot=b.close,
                strike=5 * math.floor(b.close / 5 + 0.5),
                setup=e["time"],
            )
    return None


def prepare(offline):
    original = json.loads((ORIG / "report.json").read_text())
    sessions = original["sessions"]
    stop = str(
        (pd.Timestamp(sessions[-1]["context"]["date"]) + pd.Timedelta(days=1)).date()
    )
    start = str((pd.Timestamp(stop) - pd.Timedelta(days=29)).date())
    cash = history("SPX", start, stop, offline)
    peer = history("NDX", start, stop, offline)
    daily = pd.read_csv(ORIG / "spx-1d.csv", index_col=0, parse_dates=True)
    previous = dict(zip(daily.index.date, zip(daily.low.shift(), daily.high.shift())))
    pairs = base.chain_dirs()
    days = {}
    good = []
    for day, df in cash.groupby(cash.index.date):
        begin = pd.Timestamp(f"{day} 09:30", tz=NY)
        if not valid(df) or not df.index.equals(
            pd.date_range(begin, periods=390, freq="min")
        ):
            print("Skip short or invalid day", day)
            continue
        good.append(df)
        days[day] = df
    cash = pd.concat(good)
    peer = peer.reindex(cash.index)
    if not valid(peer.dropna()):
        raise ValueError("Invalid peer data")
    signals = {
        tf: watches(aggregate(cash, tf), aggregate(peer, tf), tf, previous)
        for tf in FRAMES
    }
    headers = {}
    if not offline:
        cfg = base.Settings()
        headers = {
            "APCA-API-KEY-ID": cfg.alpaca_api_key,
            "APCA-API-SECRET-KEY": cfg.alpaca_secret_key.get_secret_value(),
        }
    with httpx.Client(headers=headers, timeout=35) as client:
        for s in sessions:
            ctx = s["context"]
            day = date.fromisoformat(ctx["date"])
            if day not in days or day == min(days):
                continue
            source = date.fromisoformat(ctx["source"])
            if daily.index[daily.index.date < day][
                -1
            ].date() != source or pd.Timestamp.now(tz=NY) < pd.Timestamp(
                f"{day} 16:20", tz=NY
            ):
                raise ValueError(f"Check source or completion of {day}")
            ctx, listed = base.profile(
                pairs[source],
                source,
                day,
                float(daily.loc[daily.index.date == source, "close"].iloc[0]),
            )
            df = days[day]
            events = [e for tf in FRAMES for e in scan(df, tf, ctx, signals[tf])]
            retries = [retest(e, df) for e in events if e["ict"] and e["near"]]
            events.extend(e for e in retries if e)
            symbols = {
                base.symbol(day, e["strike"], r)
                for e in events
                if e["near"]
                for r in "CP"
            } & listed
            path = OUT / f"{day}-minutes.json"
            if (
                not offline
                and not path.exists()
                and s["complete"]
                and (ORIG / path.name).exists()
            ):
                path.write_bytes((ORIG / path.name).read_bytes())
            opt = base.option_data(
                client, day, symbols, df.index[-1] + MIN, offline, True, directory=OUT
            )
            for e in events:
                base.price_gate(e, opt if e["near"] else {}, original["budget"])
                if not e["near"]:
                    e["reason"] = "Away from GEX"
            print(
                day,
                len(events),
                "candidates",
                sum(e["qualified"] for e in events),
                "qualified",
                flush=True,
            )
            yield ctx, df, events, opt


RULES = {
    "Sweep": lambda e: e["classic"],
    "ICT": lambda e: e["ict"],
    "Both": lambda e: e["classic"] and e["ict"],
    "ICT 3pt": lambda e: e["ict"] and e["distance"] <= 3,
    "Sweep 3pt": lambda e: e["classic"] and e["distance"] <= 3,
    "Retest": lambda e: True,
}


def label(event, df):
    """Outcome only. Compare every decision over identical wall-clock windows."""
    t = pd.Timestamp(event["time"])
    m = int((t - df.index[0]) / MIN)
    assert m >= 20 and m + 60 <= len(df)
    d = event["side"]
    win = df.iloc[m - 20 : m + 60]
    prices = win.low if d == 1 else win.high
    pivot = (d * prices).idxmin()
    extreme = float(prices.loc[pivot])
    miss = round(abs(event["spot"] - extreme), 2)
    for horizon in (15, 30):
        subset = prices.iloc[: 20 + horizon]
        local = float(subset.loc[(d * subset).idxmin()])
        event[f"miss_{horizon}"] = round(abs(event["spot"] - local), 2)
    # The same exit clock, anchored to each signal, even on non-five minute charts.
    closes = df.iloc[m - 1 : m + 60 : 5]
    j, reason = base.exit_rule(dict(event, i=0), closes)
    move = round(d * (float(closes.close.iloc[j]) - event["spot"]), 2)
    future = df.iloc[m : m + 60]
    favorable = float(future.high.max() if d == 1 else future.low.min())
    swing = round(d * (favorable - extreme), 2)
    full = float(df.low.min() if d == 1 else df.high.max())
    entry_proxy = float(df.open.iloc[m + 1])
    event.update(
        miss=miss,
        extreme=extreme,
        pivot=str(pivot),
        lag=int((t - pivot) / MIN),
        full_miss=round(abs(event["spot"] - full), 2),
        entry_miss=round(abs(entry_proxy - extreme), 2),
        index_points=move,
        exit_reason=reason,
        exit_time=str(t + 5 * j * MIN),
        capture=round(100 * move / swing, 2) if swing > 0 else None,
    )


def replay(events, opt):
    """Reuse the original delayed premium fills on a one-minute index."""
    rows = []
    for event in sorted(events, key=lambda e: e["time"]):
        e = event.copy()
        for k, field in (("time", "i"), ("exit_time", "exit_i")):
            stamp = pd.Timestamp(e[k])
            e[field] = stamp.hour * 60 + stamp.minute
        rows.append(e)
    base.paper(rows, opt, bar_minutes=1)
    for e in rows:
        del e["i"], e["exit_i"]
    return rows


def diagnostics(original):
    rows = []
    for session in original["sessions"]:
        for e in session["events"]:
            if "pnl" not in e:
                continue
            b = session["bars"][e["i"]]
            rows.append(
                {
                    "time": e["time"],
                    "win": e["pnl"] > 0,
                    "pnl": e["pnl"],
                    "put": e["side"] < 0,
                    "after_noon": e["time"][11:16] >= "12:00",
                    "positive_node": e["gex_m"] > 0,
                    "distance": round(abs(e["node"] - e["wick"]), 2),
                    "rejection": round(abs(e["spot"] - e["wick"]) / (b[2] - b[3]), 3),
                    "scale": e["scale"],
                    "from_wick": round(abs(e["spot"] - e["wick"]), 2),
                    "volume": e["minute_volume"],
                    "strength": e["strength"],
                    "debit": e["debit"],
                    "miss": e["miss"],
                }
            )
    return rows


def summarize(rows):
    fills = [e for e in rows if "pnl" in e]

    def med(key, items):
        vals = [r[key] for r in items if r[key] is not None]
        return round(median(vals), 2) if vals else None

    def hits(seq, threshold):
        return sum(e["miss"] <= threshold for e in seq)

    def timely(e):
        return 1 <= e["lag"] <= 5 and e["miss"] <= 5

    keys = {(e["time"][:10], e["side"]) for e in rows if e["full_miss"] <= 5}
    pnls = [e["pnl"] for e in fills]
    day_totals = {}
    for e in fills:
        k = e["time"][:10]
        day_totals[k] = day_totals.get(k, 0) + e["pnl"]
    return {
        "n": len(rows),
        "median": med("miss", rows),
        "within1": hits(rows, 1),
        "within5": hits(rows, 5),
        "timely": sum(timely(e) for e in rows),
        "distinct": len({(e["pivot"], e["side"]) for e in rows if timely(e)}),
        "session": len(keys),
        "half": sum((e["capture"] or 0) >= 50 for e in rows),
        "both": sum(timely(e) and (e["capture"] or 0) >= 50 for e in rows),
        "med_capture": med("capture", rows),
        "fills": len(fills),
        "wins": sum(p > 0 for p in pnls),
        "net": sum(pnls),
        "ex_best": sum(pnls) - max([0] + pnls),
        "ex_day": sum(pnls) - max([0] + list(day_totals.values())),
        "filled_near": hits(fills, 5),
        "proxy_near": sum(e["entry_miss"] <= 5 for e in fills),
        "proxy_median": med("entry_miss", fills),
        "no_exit": sum(e.get("paper") == "No exit print" for e in fills),
    }


def original_watches(offline):
    """Use the original native 5m cash bars, including history for the ICT state."""
    path = OUT / "ndx-5m.csv"
    if not path.exists():
        if offline:
            raise FileNotFoundError(path)
        data = base._download("NDX", "5m")
        idx = pd.to_datetime(data["timestamp"], unit="s", utc=True).tz_convert(NY)
        peer = pd.DataFrame(data["indicators"]["quote"][0], index=idx)[COLS].round(2)
        peer = peer.loc[(idx.second == 0) & (idx.minute % 5 == 0)]
        peer.index = peer.index.strftime("%Y-%m-%d %H:%M")
        peer.to_csv(path)
    cash = pd.read_csv(ORIG / "spx-5m.csv", index_col=0, parse_dates=True).dropna()
    peer = pd.read_csv(path, index_col=0, parse_dates=True)
    cash.index = cash.index.tz_localize(NY)
    peer.index = peer.index.tz_localize(NY)
    daily = pd.read_csv(ORIG / "spx-1d.csv", index_col=0, parse_dates=True)
    previous = dict(zip(daily.index.date, zip(daily.low.shift(), daily.high.shift())))
    if not valid(cash) or not valid(peer.dropna()) or peer.index.has_duplicates:
        raise ValueError("Invalid native 5m input")
    return {
        (str(t + 5 * MIN), d): e
        for t, (d, e) in watches(cash, peer, 5, previous).items()
    }


def original_replay(original, ict):
    """Recompute non-overlap from scratch when a filter drops an earlier entry."""
    result = []
    for s in original["sessions"]:
        if not s["complete"]:
            continue
        day = s["context"]["date"]
        options = json.loads((ORIG / f"{day}-minutes.json").read_text())
        for name, allow in {
            "Original": lambda e: True,
            "Within 3": lambda e: abs(e["wick"] - e["node"]) <= 3,
            "Noon onward": lambda e: e["time"][11:16] >= "12:00",
            "Volume 200": lambda e: e["minute_volume"] >= 200,
            "With ICT": lambda e: (e["time"], e["side"]) in ict,
            "ICT within 3": lambda e: (
                (e["time"], e["side"]) in ict and abs(e["wick"] - e["node"]) <= 3
            ),
        }.items():
            group = []
            for e in s["events"]:
                if e["qualified"] and allow(e):
                    clean = {
                        k: v
                        for k, v in e.items()
                        if k not in {"pnl", "paper", "debit", "credit"}
                    }
                    evidence = ict.get((e["time"], e["side"]), {})
                    group.append(dict(clean, rule=name, ict=bool(evidence), **evidence))
            base.paper(group, options)
            result.extend(group)
    return result


def chart(sessions):
    """Keep the underlying ICT implementation shared with the regular Pine indicator."""
    src = base.ROOT / "indicators"
    head, seam, _ = (
        (src / "ict_confluence.pine")
        .read_text()
        .partition("plotshape(showWatch and watch")
    )
    if not seam or "spike = hasVol and volume >= volMult * volBase" not in head:
        raise ValueError("ICT source changed. Recheck chart compatibility.")
    head = (
        head.replace("RegimeShift ICT Reversals v3", "SPX • ICT and prior gamma")
        .replace('mode = input.string("Auto"', 'mode = input.string("Balanced"')
        .replace("spike = hasVol and volume >= volMult * volBase", "spike = false")
    )
    head = "\n".join(
        line
        for line in head.splitlines()
        if not line.startswith(
            (
                "showWatch =",
                "showPanel =",
                "horizon =",
                "nearTicks =",
                "volMult =",
                "volBase =",
                "hasVol =",
            )
        )
    )
    cases = []
    for s in sessions:
        ctx = s["context"]
        if ctx["source"] >= ctx["date"]:
            raise ValueError("Source must precede chart date")
        data = ", ".join(str(float(v)) for pair in ctx["levels"].items() for v in pair)
        cases.append(
            f"            {ctx['date'].replace('-', '')} =>\n"
            f"                nodes := array.from({data})\n"
            f'                chainDate := "{ctx["source"]}"'
        )
    return (
        head
        + "\n"
        + (src / "spx_ict.pine.in").read_text().replace("__NODES__", "\n".join(cases))
    )


def run(offline):
    OUT.mkdir(parents=True, exist_ok=True)
    original = json.loads((ORIG / "report.json").read_text())
    prior = diagnostics(original)
    full = original_replay(original, original_watches(offline))
    if [
        (e["time"], e["pnl"]) for e in full if e["rule"] == "Original" and "pnl" in e
    ] != [(e["time"], e["pnl"]) for e in prior]:
        raise ValueError("Original fills failed reproduction")
    candidates, rows, sessions = [], [], []
    for ctx, df, events, opt in prepare(offline):
        sessions.append({"context": ctx, "bars": df[COLS].values.tolist()})
        for e in events:
            if e["qualified"]:
                label(e, df)
            candidates.append(e)
        for name, rule in RULES.items():
            for tf in FRAMES:
                selected = [
                    dict(e, rule=name)
                    for e in events
                    if e["tf"] == tf
                    and e["qualified"]
                    and ("setup" in e) == (name == "Retest")
                    and rule(e)
                ]
                rows.extend(replay(selected, opt))
    split = original["sessions"][
        int(sum(s["complete"] for s in original["sessions"]) * 0.7)
    ]["context"]["date"]
    final = original["sessions"][-1]["context"]["date"]
    periods = {
        "All": lambda t: True,
        "Early": lambda t: t < split,
        "Later": lambda t: split <= t < final,
        "Last": lambda t: t == final,
    }
    summary = []
    for period, include in periods.items():
        count = sum(include(s["context"]["date"]) for s in sessions)
        for name in RULES:
            for tf in FRAMES:
                group = [
                    e
                    for e in rows
                    if e["tf"] == tf and e["rule"] == name and include(e["time"][:10])
                ]
                summary.append(
                    dict(
                        period=period, days=count, rule=name, tf=tf, **summarize(group)
                    )
                )
    out = {
        "original_days": sum(s["complete"] for s in original["sessions"]),
        "summary": summary,
        "prior": prior,
        "rows": rows,
        "sessions": sessions,
        "split": split,
        "final": final,
        "full": full,
    }
    data = json.dumps(out, allow_nan=False)
    page = (base.ROOT / "indicators" / "spx_ict.html.in").read_text()
    (OUT / "replay.html").write_text(page.replace("__DATA__", data))
    (OUT / "spx_ict.pine").write_text(chart(original["sessions"]))
    (OUT / "study.json").write_text(data)
    for name, items in (
        ("summary", summary),
        ("cases", rows),
        ("candidates", candidates),
        ("original", prior),
        ("original_replay", full),
    ):
        pd.DataFrame(items).to_csv(OUT / f"{name}.csv", index=False)
    print(pd.DataFrame(summary[: len(RULES) * len(FRAMES)]).to_string(index=False))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    run(parser.parse_args().offline)
