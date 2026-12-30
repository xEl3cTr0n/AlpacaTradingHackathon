"""Paper research only. Read paired closing files and replay the frozen SPX study."""

import argparse
import json
import math
from datetime import date
from statistics import median

import numpy as np
import pandas as pd
import spx_turns as turns

OUT = turns.ROOT / ".research" / "spx-entry"
FIELDS = [
    "UnderlyingSymbol",
    "OptionSymbol",
    "DataDate",
    "Expiration",
    "Type",
    "Strike",
    "OpenInterest",
    "Volume",
    "Gamma",
    "IVMean",
]


def read_map(folder, source, target, spot):
    """Exact PM-expiry OI versus the existing 0-7 day prior gamma profile."""
    context, listed = turns.profile(folder, source, target, spot)
    df = pd.read_csv(folder / f"L3_SPXW_{source:%Y%m%d}.csv", usecols=FIELDS)
    df = df[df.OptionSymbol.isin(listed)].copy()
    if (
        len(df) != len(listed)
        or df.OptionSymbol.duplicated().any()
        or not pd.to_datetime(df.Expiration, format="mixed").dt.date.eq(target).all()
        or not np.isfinite(df.Volume).all()
        or (df.Volume < 0).any()
    ):
        raise ValueError("Invalid PM expiry or option data")
    df = df[(df.Strike - spot).abs() <= 0.03 * spot].copy()
    if df.empty or df.duplicated(["Type", "Strike"]).any():
        raise ValueError("Missing or duplicate strikes")
    for b in df.itertuples():
        if not float(b.Strike).is_integer() or b.OptionSymbol != turns.symbol(
            target, int(b.Strike), b.Type[0].upper()
        ):
            raise ValueError("Contract identity mismatch")
    df["gamma_m"] = (df.Gamma * df.OpenInterest * 100 * spot**2 * 0.01 / 1e6).where(
        df.IVMean > 0, 0
    )
    legs = []
    for kind in ["call", "put"]:
        leg = df[df.Type == kind].set_index("Strike")[
            ["OpenInterest", "Volume", "gamma_m", "IVMean"]
        ]
        leg.columns = [f"{kind}_oi", f"{kind}_volume", f"{kind}_gamma_m", f"{kind}_iv"]
        legs.append(leg)
    a = pd.concat(legs, axis=1).sort_index()
    if a.isna().any().any():
        raise ValueError("Missing side of chain")
    a["total_oi"] = a.call_oi + a.put_oi
    a["high_oi"] = a.total_oi.ge(
        a.total_oi.nlargest(math.ceil(len(a) / 10)).min()
    ) & a.total_oi.gt(0)
    a["expiry_net_m"] = a.call_gamma_m - a.put_gamma_m
    a["expiry_gross_m"] = a.call_gamma_m + a.put_gamma_m
    a["top10_0_7d_net_m"] = a.index.map(context["levels"])
    a["node"] = a["top10_0_7d_net_m"].notna()
    a["source"] = str(source)
    a["expiry"] = str(target)
    return a.round({c: 3 for c in a if c.endswith("_m")})


def replay(original, folders):
    rows = []
    for session in original["sessions"]:
        if not session["complete"]:
            continue
        c = session["context"]
        source, target = date.fromisoformat(c["source"]), date.fromisoformat(c["date"])
        a = read_map(folders[source], source, target, c["spot"])
        if set(a.index[a.node]) != {float(x) for x in c["levels"]}:
            raise ValueError("Frozen gamma levels changed")
        options = json.loads((turns.WORK / f"{target}-minutes.json").read_text())
        candidates = []
        for event in session["events"]:
            if not event["qualified"]:
                continue
            e = {
                k: v
                for k, v in event.items()
                if k not in {"paper", "pnl", "debit", "credit"}
            }
            levels = a.index[a.high_oi]
            e["near_oi"] = bool(any(abs(levels - e["wick"]) <= 3))
            e["near_gamma"] = abs(e["node"] - e["wick"]) <= 3
            candidates.append(e)
        for name in ["original", "gamma_3", "oi_3", "both_3"]:
            selected = [
                dict(e, rule=name)
                for e in candidates
                if (name not in ("gamma_3", "both_3") or e["near_gamma"])
                and (name not in ("oi_3", "both_3") or e["near_oi"])
            ]
            turns.paper(selected, options)
            rows.extend(selected)
    observed = [
        (e["time"], e["pnl"]) for e in rows if e["rule"] == "original" and "pnl" in e
    ]
    saved = [
        (e["time"], e["pnl"])
        for s in original["sessions"]
        if s["complete"]
        for e in s["events"]
        if "pnl" in e
    ]
    if observed != saved:
        raise ValueError("Baseline fills changed")
    summary = []
    for name in ("original", "gamma_3", "oi_3", "both_3"):
        cases = [e for e in rows if e["rule"] == name]
        pnl = [e["pnl"] for e in cases if "pnl" in e]
        summary.append(
            {
                "rule": name,
                "signals": len(cases),
                "median_miss": round(median(e["miss"] for e in cases), 2)
                if cases
                else None,
                "within_5": sum(e["within5"] for e in cases),
                "fills": len(pnl),
                "wins": sum(v > 0 for v in pnl),
                "net": sum(pnl),
                "without_best": sum(pnl) - max([0] + pnl),
            }
        )
    return pd.DataFrame(summary), pd.DataFrame(rows)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=date.fromisoformat)
    cli.add_argument("target", type=date.fromisoformat)
    cli.add_argument("prior_close", type=float)
    cli.add_argument("--replay", action="store_true")
    args = cli.parse_args()
    folders = turns.chain_dirs()
    a = read_map(folders[args.source], args.source, args.target, args.prior_close)
    OUT.mkdir(parents=True, exist_ok=True)
    a.to_csv(OUT / f"{args.target}-levels.csv")
    print(
        a.loc[
            a.node | a.high_oi,
            ["call_oi", "put_oi", "high_oi", "expiry_net_m", "top10_0_7d_net_m"],
        ]
    )
    if args.replay:
        summary, cases = replay(
            json.loads((turns.WORK / "report.json").read_text()), folders
        )
        print(summary.to_string(index=False))
        summary.to_csv(OUT / "comparison.csv", index=False)
        cases.to_csv(OUT / "cases.csv", index=False)


if __name__ == "__main__":
    main()
