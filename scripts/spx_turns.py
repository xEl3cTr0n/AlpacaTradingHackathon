"""Research-only SPX reversal scanner. All times are New York bar starts unless noted."""

from __future__ import annotations

import argparse
import itertools
import json
import math
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import numpy as np
import pandas as pd
from regimeshift.config import Settings
from regimeshift.services.index_data import _download

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".research" / "spx-turns"
NY = ZoneInfo("America/New_York")
HORIZON = 12
MIN = pd.Timedelta(minutes=1)
FIELDS = [
    "UnderlyingSymbol",
    "UnderlyingPrice",
    "OptionSymbol",
    "Type",
    "DataDate",
    "Expiration",
    "Strike",
    "OpenInterest",
    "IVMean",
    "Gamma",
]


def index_data(period, offline):
    path = WORK / f"spx-{period}.csv"
    if offline:
        return pd.read_csv(path, index_col=0, parse_dates=False).rename_axis("time")
    result = _download("SPX", period)
    stamp = pd.to_datetime(result["timestamp"], unit="s", utc=True).tz_convert(NY)
    df = pd.DataFrame(result["indicators"]["quote"][0], index=stamp)[
        ["open", "high", "low", "close"]
    ].round(2)
    df = df.loc[(df.index.second == 0) & (df.index.minute % 5 == 0)]
    if df.index.has_duplicates or not df.index.is_monotonic_increasing:
        raise ValueError("Invalid index timestamps")
    df.index = df.index.strftime("%Y-%m-%d %H:%M")
    df.to_csv(path)
    return df


def chain_dirs():
    pairs = {}
    for folder in (
        ROOT / ".research/gex-audit/data",
        ROOT / ".research/gex-daily/source",
    ):
        for file in sorted(folder.glob("L3_SPX_????????.csv")):
            key = file.stem[-8:]
            if (folder / f"L3_SPXW_{key}.csv").exists():
                pairs[date.fromisoformat(key)] = folder
    return pairs


def profile(folder, source, day, reference):
    """Use published gamma and ordinary OI only. Dollar proxy for a 1% move."""
    if source >= day or (day - source).days > 4 or not math.isfinite(reference):
        raise ValueError("Invalid prior session")
    frames = []
    spots = {}
    for root in ("SPX", "SPXW"):
        df = pd.read_csv(folder / f"L3_{root}_{source:%Y%m%d}.csv", usecols=FIELDS)
        stamp = pd.to_datetime(df.DataDate, format="mixed")
        expiry = pd.to_datetime(df.Expiration, format="mixed")
        if (
            df.empty
            or stamp.isna().any()
            or expiry.isna().any()
            or stamp.nunique() != 1
            or stamp.iloc[0].date() != source
            or stamp.iloc[0].hour != 16
            or not df.UnderlyingSymbol.eq(root).all()
            or df.UnderlyingPrice.nunique() != 1
            or set(df.Type) != {"call", "put"}
            or df[FIELDS].isna().any().any()
        ):
            raise ValueError(f"Invalid {root} session or identity")
        nums = df[["UnderlyingPrice", "Strike", "OpenInterest", "IVMean", "Gamma"]]
        if (
            not np.isfinite(nums).all().all()
            or (nums < 0).any().any()
            or (df.Strike <= 0).any()
            or (df.OpenInterest % 1 != 0).any()
        ):
            raise ValueError("Invalid option numeric fields")
        spots[root] = float(df.UnderlyingPrice.iloc[0])
        df["dte"] = (expiry - pd.Timestamp(day)).dt.days
        frames.append(df)
    if (
        abs(spots["SPX"] - reference) > 0.0005 * reference
        or abs(spots["SPXW"] - reference) > 0.005 * reference
    ):
        raise ValueError(
            f"Source spots {spots} disagree with prior index close {reference}"
        )
    frame = pd.concat(frames, ignore_index=True)
    if frame.OptionSymbol.duplicated().any():
        raise ValueError("Duplicate option identifiers")
    listed = set(
        frame.loc[frame.dte.eq(0) & frame.UnderlyingSymbol.eq("SPXW"), "OptionSymbol"]
    )
    # Exclude expiring AM contracts. SPXW is the PM series used for paper observations.
    window = frame.loc[
        (frame.dte.between(1, 7) | frame.OptionSymbol.isin(listed))
        & frame.IVMean.gt(0)
        & frame.OpenInterest.gt(0)
        & frame.Gamma.gt(0)
    ].copy()
    window["gex"] = (
        window.Gamma
        * window.OpenInterest
        * 100
        * reference**2
        * 0.01
        * np.where(window.Type.eq("call"), 1, -1)
    )
    by_strike = window.groupby("Strike").gex.sum()
    nearby = by_strike[abs(by_strike.index - reference) <= reference * 0.03]
    top = nearby.abs().nlargest(10).index
    if len(top) < 10 or not listed:
        raise ValueError("Insufficient near-term gamma or no PM expiry")
    levels = {float(k): round(float(nearby[k]) / 1e6, 3) for k in top}
    return {
        "source": str(source),
        "date": str(day),
        "spot": reference,
        "weekly_spot": spots["SPXW"],
        "net_m": round(float(window.gex.sum()) / 1e6, 3),
        "levels": levels,
    }, listed


def candidates(df, context):
    """Prefix-only. The first six bars form an initial range."""
    rows = []
    for i in range(6, len(df)):
        stamp = df.index[i] + 5 * MIN
        if (stamp.hour, stamp.minute) > (14, 55):
            break
        b = df.iloc[i]
        prev = df.iloc[i - 6 : i]
        atr = float((prev.high - prev.low).mean())
        lo, hi = float(prev.low.min()), float(prev.high.max())
        if atr <= 0 or b.high <= b.low or (b.low < lo and b.high > hi):
            continue
        if b.low < lo < b.close:
            side, wick = 1, float(b.low)
        elif b.high > hi > b.close:
            side, wick = -1, float(b.high)
        else:
            continue
        delta = abs(b.close - wick)
        if delta < 0.4 * (b.high - b.low) or delta > 1.2 * atr:
            continue
        k = int(5 * math.floor(b.close / 5 + 0.5))
        node = min(context["levels"], key=lambda x: abs(x - wick))
        rows.append(
            {
                "i": i,
                "time": str(stamp),
                "side": side,
                "spot": float(b.close),
                "wick": wick,
                "strike": k,
                "scale": round(atr, 4),
                "node": node,
                "gex_m": context["levels"][node],
                "near": bool(abs(wick - node) <= max(5, 0.75 * atr)),
            }
        )
    return rows


def symbol(day, k, right):
    return f"SPXW{day:%y%m%d}{right}{k * 1000:08d}"


def option_data(client, day, symbols, cutoff, offline, settled, *, directory=None):
    """Market data only. Cache normalized minute prices locally for reproducible replay."""
    directory = directory or WORK
    path = directory / f"{day}-minutes.json"
    cache = (
        json.loads(path.read_text()) if path.exists() and (offline or settled) else {}
    )
    pending = sorted(set(symbols) - cache.keys())
    if offline and pending:
        raise ValueError(f"Missing cached prices for {day}")
    start = pd.Timestamp(f"{day} 09:30", tz=NY)
    for offset in range(0, len(pending), 20):
        group = pending[offset : offset + 20]
        clean = {s: {} for s in group}
        params = {
            "symbols": ",".join(group),
            "timeframe": "1Min",
            "start": start.isoformat(),
            "end": (cutoff - MIN).isoformat(),
            "limit": 10000,
        }
        seen = set()
        while True:
            resp = client.get(
                "https://data.alpaca.markets/v1beta1/options/bars", params=params
            )
            if resp.status_code != 200:
                raise RuntimeError(f"Option data HTTP {resp.status_code} on {day}")
            payload = resp.json()
            for sym, items in (payload.get("bars") or {}).items():
                if sym not in clean:
                    raise ValueError("Wrong contract returned")
                for b in items:
                    t = pd.Timestamp(b["t"]).tz_convert(NY)
                    if (
                        not start <= t < cutoff
                        or t.second
                        or t.minute + 60 * t.hour in clean[sym]
                    ):
                        raise ValueError("Invalid option timestamps")
                    o, h, l, c = [float(b[x]) for x in "ohlc"]
                    if not (
                        0 < l <= min(o, c) <= max(o, c) <= h < math.inf and b["v"] > 0
                    ):
                        raise ValueError("Invalid option price")
                    clean[sym][t.minute + 60 * t.hour] = [o, c, int(b["v"])]
            token = payload.get("next_page_token")
            if not token:
                break
            if token in seen:
                raise ValueError("Repeated page")
            seen.add(token)
            params["page_token"] = token
        # A partial day must never masquerade as a completed historical cache.
        cache.update(
            {s: {str(m): v for m, v in series.items()} for s, series in clean.items()}
        )
    if not offline:
        if settled:
            path.write_text(json.dumps(cache))
        else:
            (directory / f"{day}-partial.json").write_text(json.dumps(cache))
    return cache


def collect(offline):
    WORK.mkdir(parents=True, exist_ok=True)
    now = datetime.now(NY)
    if offline:
        now = datetime.fromisoformat((WORK / "asof.txt").read_text()).astimezone(NY)
    bars = index_data("5m", offline)
    daily = index_data("1d", offline)
    bars.index = pd.to_datetime(bars.index).tz_localize(NY)
    closes = dict(zip(pd.to_datetime(daily.index).date, daily.close, strict=True))
    pairs = chain_dirs()
    days = list(closes)
    if not offline:
        settings = Settings()
        if not settings.alpaca_configured:
            raise ValueError("Market data credentials missing")
        headers = {
            "APCA-API-KEY-ID": settings.alpaca_api_key,
            "APCA-API-SECRET-KEY": settings.alpaca_secret_key.get_secret_value(),
        }
    else:
        headers = {}
    with httpx.Client(headers=headers, timeout=35) as client:
        for source, day in itertools.pairwise(days):
            if source not in pairs or day < bars.index[0].date() or day > now.date():
                continue
            start = pd.Timestamp(f"{day} 09:30", tz=NY)
            settled = now >= start + pd.Timedelta(minutes=410)
            cutoff = min(start + 390 * MIN, pd.Timestamp(now).floor("min") - 16 * MIN)
            if cutoff <= start:
                continue
            df = bars[(bars.index >= start) & (bars.index + 5 * MIN <= cutoff)]
            expected = pd.date_range(start, cutoff - 5 * MIN, freq="5min")
            if (
                len(df) < 7
                or not df.index.equals(expected)
                or not np.isfinite(df).all().all()
                or (df.low > df[["open", "close"]].min(axis=1)).any()
                or (df.high < df[["open", "close"]].max(axis=1)).any()
                or (df.low <= 0).any()
            ):
                print(
                    "Reject", day, "incomplete or invalid SPX bars", len(df), flush=True
                )
                continue
            try:
                ctx, listed = profile(pairs[source], source, day, closes[source])
            except ValueError as e:
                print("Reject", day, e, flush=True)
                continue
            events = candidates(df, ctx)
            contracts = {
                symbol(day, r["strike"], right) for r in events for right in "CP"
            } & listed
            if offline and not settled:
                options = json.loads((WORK / f"{day}-partial.json").read_text())
            else:
                options = option_data(client, day, contracts, cutoff, offline, settled)
            print(
                day,
                "full" if settled else "partial",
                len(events),
                sum(r["near"] for r in events),
                "contracts",
                len(contracts),
                "minute bars",
                sum(map(len, options.values())),
                flush=True,
            )
            yield ctx, df, events, options, settled
    if not offline:
        (WORK / "asof.txt").write_text(now.isoformat())


def price_gate(event, options, budget):
    """Only trade minutes finished by the signal timestamp may contribute."""
    t = pd.Timestamp(event["time"])
    minute = t.hour * 60 + t.minute
    right = "C" if event["side"] == 1 else "P"
    pair = [symbol(t.date(), event["strike"], x) for x in "CP"]
    chosen = pair[0 if right == "C" else 1]
    event.update(
        contract=chosen, qty=0, reason="Missing option minute", qualified=False
    )
    try:
        call, put = [options[s][str(minute - 1)] for s in pair]
        c0, p0 = [options[s][str(minute - 3)][1] for s in pair]
    except KeyError:
        return
    premium = call[1] if right == "C" else put[1]
    basis = event["strike"] + call[1] - put[1] - event["spot"]
    strength = event["side"] * ((call[1] - put[1]) - (c0 - p0))
    # Research sizing uses a fixed maximum debit with a 5% price buffer and one fee.
    limit = math.ceil(premium * 1.05 * 100) / 100
    event.update(
        call=call[1],
        put=put[1],
        minute_volume=min(call[2], put[2]),
        basis=round(basis, 2),
        strength=round(strength, 2),
        limit=limit,
    )
    if abs(basis) > 5:
        event["reason"] = "Call/put mismatch"
    elif min(call[2], put[2]) < 5:
        event["reason"] = "Thin minute"
    elif not event["near"]:
        event["reason"] = "Away from GEX"
    elif strength <= 0 or premium <= (c0 if right == "C" else p0):
        event["reason"] = "Premium unconfirmed"
    else:
        n = min(1, math.floor(budget / (limit * 100 + 1)))
        event.update(qualified=True, reason="Qualified" if n else "Over budget", qty=n)


def exit_rule(event, df):
    """Evaluate at each later close. Never assume an intrabar execution."""
    d = event["side"]
    best = event["spot"]
    for j in range(event["i"] + 1, event["i"] + HORIZON + 1):
        p = float(df.close.iloc[j])
        if d * (p - event["wick"]) < 0:
            return j, "Wick lost"
        if d * (p - best) > 0:
            best = p
        if (
            d * (best - event["spot"]) >= event["scale"]
            and d * (best - p) >= 1.5 * event["scale"]
        ):
            return j, "Trail"
    return j, "Time"


def evaluate(event, df):
    # Outcomes are attached only after generating the complete signal stream.
    i = event["i"]
    d = event["side"]
    window = df.iloc[i - 3 : i + HORIZON + 1]
    future = df.iloc[i + 1 : i + HORIZON + 1]
    extreme = float(window.low.min() if d == 1 else window.high.max())
    target = float(future.high.max() if d == 1 else future.low.min())
    miss = abs(event["spot"] - extreme)
    j, reason = exit_rule(event, df)
    giveback = d * (float(df.close.iloc[j]) - event["spot"])
    excursion = d * (target - extreme)
    event.update(
        extreme=extreme,
        miss=round(miss, 2),
        within5=miss <= 5 + 1e-8,
        exit_i=j,
        exit_reason=reason,
        exit_time=str(df.index[j] + 5 * MIN),
        index_points=round(giveback, 2),
        swing=round(excursion, 2),
        capture=round(100 * giveback / excursion, 2) if excursion > 0 else None,
    )


def paper(events, options, *, bar_minutes=5):
    """One position at a time. Delayed first trade prices with adverse cost assumptions."""
    free = -1
    for e in events:
        if not e["qty"]:
            continue
        if e["i"] <= free:
            e["paper"] = "Overlap"
            continue
        t = pd.Timestamp(e["time"])
        entry = t.hour * 60 + t.minute + 1
        exit_at = entry + bar_minutes * (e["exit_i"] - e["i"])
        prices = options[e["contract"]]
        if str(entry) not in prices:
            e["paper"] = "Missing entry"
            continue
        debit = math.ceil(prices[str(entry)][0] * 1.02 * 100) / 100
        if debit > e["limit"]:
            e["paper"] = "Above limit"
            continue
        free = e["exit_i"]
        # If there is no next-minute print, retain a conservative zero recovery.
        mark = prices.get(str(exit_at))
        credit = math.floor(mark[0] * 0.98 * 100) / 100 if mark else 0
        e.update(
            paper="Marked" if mark else "No exit print",
            debit=debit,
            credit=credit,
            pnl=round((credit - debit) * 100 - 2, 2),
        )


def stats(events):
    if not events:
        return {"n": 0}

    def median(key):
        vals = [x[key] for x in events if x[key] is not None]
        return round(float(np.median(vals)), 2) if vals else None

    trades = [e for e in events if "pnl" in e]
    return {
        "n": len(events),
        "median_miss": median("miss"),
        "within5": sum(e["within5"] for e in events),
        "median_capture": median("capture"),
        "half": sum((e["capture"] or 0) >= 50 for e in events),
        "median_points": median("index_points"),
        "paper_count": len(trades),
        "paper_wins": sum(e["pnl"] > 0 for e in trades),
        "paper_net": round(sum(e["pnl"] for e in trades), 2),
    }


def confirmations(events, df, options, budget):
    """Exploratory variant. Keep the original contract and allow exactly one bar."""
    results = []
    for original in events:
        i = original["i"]
        if not original["qualified"] or i + 1 >= len(df):
            continue
        t = df.index[i + 1] + 5 * MIN
        if (t.hour, t.minute) > (14, 55):
            continue
        b, prev = df.iloc[i + 1], df.iloc[i]
        if original["side"] == 1:
            valid = b.low >= prev.low and b.close > prev.high
        else:
            valid = b.high <= prev.high and b.close < prev.low
        if valid:
            e = {
                k: original[k]
                for k in ("side", "wick", "scale", "node", "gex_m", "strike", "near")
            }
            e.update(i=i + 1, time=str(t), spot=float(b.close), origin=original["time"])
            price_gate(e, options, budget)
            if e["qualified"]:
                results.append(e)
    return results


def analyze(offline=False, budget=5000):
    sessions = []
    for ctx, df, events, options, settled in collect(offline):
        for e in events:
            price_gate(e, options, budget)
        follow = confirmations(events, df, options, budget)
        if settled:
            for e in events + follow:
                evaluate(e, df)
            paper(events, options)
            paper(follow, options)
        sessions.append(
            {
                "context": ctx,
                "complete": settled,
                "events": events,
                "follow": follow,
                "asof": str(df.index[-1] + 5 * MIN),
                "bars": [
                    [str(t)[11:16], *map(float, row)]
                    for t, row in zip(df.index, df.values, strict=True)
                ],
            }
        )
    full = [s for s in sessions if s["complete"]]
    if len(full) < 5:
        raise ValueError("Too few clean full sessions")
    split = int(len(full) * 0.7)
    groups = {}
    for label, subset in [
        ("earlier", full[:split]),
        ("later", full[split:]),
        ("all", full),
    ]:
        rows = [e for s in subset for e in s["events"]]
        qualified = [e for e in rows if e["qualified"]]
        matched = 0
        for s in subset:
            for d in (1, -1):
                extreme = (
                    min(b[3] for b in s["bars"])
                    if d == 1
                    else max(b[2] for b in s["bars"])
                )
                matched += int(
                    any(
                        e["qualified"]
                        and e["side"] == d
                        and abs(e["spot"] - extreme) <= 5
                        for e in s["events"]
                    )
                )
        groups[label] = {
            "days": len(subset),
            "start": subset[0]["context"]["date"],
            "end": subset[-1]["context"]["date"],
            "price": stats(rows),
            "gamma": stats([e for e in rows if e["near"]]),
            "combined": stats(qualified),
            "confirmation": stats([e for s in subset for e in s["follow"]]),
            "day_extremes_within5": matched,
        }
    # Option simulations cover the combined rule and its confirmation variant.
    for group in groups.values():
        for rule in ("price", "gamma"):
            group[rule] = {
                k: v for k, v in group[rule].items() if not k.startswith("paper")
            }
    return {
        "budget": budget,
        "sessions": sessions,
        "groups": groups,
        "downloaded": (WORK / "asof.txt").read_text(),
    }


def export(result):
    source = ROOT / "indicators"
    data = json.dumps(result, allow_nan=False)
    cases = []
    events = []
    for session in result["sessions"]:
        c = session["context"]
        levels = ", ".join(str(x) for pair in c["levels"].items() for x in pair)
        cases.append(
            f"""            {c["date"].replace("-", "")} =>
                levels := array.from({levels})
                net := {c["net_m"]}
                prior := "{c["source"]}" """.rstrip()
        )
        for key in ("events", "follow"):
            for e in session[key]:
                events.append(
                    dict(
                        stage=key, chain=c["source"], complete=session["complete"], **e
                    )
                )
    html = (source / "spx_replay.html.in").read_text().replace("__DATA__", data)
    pine = (
        (source / "spx_gamma.pine.in")
        .read_text()
        .replace("__LEVELS__", "\n".join(cases))
    )
    (WORK / "report.json").write_text(data)
    pd.DataFrame(events).to_csv(WORK / "signals.csv", index=False)
    (WORK / "replay.html").write_text(html)
    (WORK / "spx_gamma.pine").write_text(pine)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--offline", action="store_true", help="Reuse the last normalized local data"
    )
    cli.add_argument(
        "--budget", type=float, default=5000, help="Hypothetical gross premium cap, USD"
    )
    args = cli.parse_args()
    if not math.isfinite(args.budget) or args.budget < 0:
        cli.error("Budget must be finite and nonnegative")
    result = analyze(args.offline, args.budget)
    export(result)
    last = result["sessions"][-1]
    active = last["context"]["date"] == result["downloaded"][:10]
    event = next(
        (e for e in last["events"] if active and e["time"] == last["asof"]), None
    )
    print(
        json.dumps(
            {
                "as_of": last["asof"],
                "same_session_as_download": active,
                "context": last["context"],
                "latest_closed_bar": event,
                "delayed": True,
                "simulated": True,
                "study": result["groups"]["all"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
