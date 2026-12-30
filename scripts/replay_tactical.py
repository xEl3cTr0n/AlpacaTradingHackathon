"""Point-in-time cohort check. No orders, stored quotes or parameter search."""

from collections import defaultdict
from datetime import UTC, date, datetime
from statistics import mean, median

from replay_swings import HOLDS, SYMBOLS, WINDOWS, replay

from regimeshift.config import Settings
from regimeshift.domain.mtf_scanner import aggregate, scan_frame
from regimeshift.domain.tactical import (
    MEMBERS,
    MarketInputs,
    closes,
    momentum,
    regime_series,
    tactical,
)
from regimeshift.services.opportunity_data import AlpacaResearchData
from regimeshift.services.tactical_market import index_history


def report(label, values):
    if not values:
        print(label, "n=0")
        return
    print(
        label,
        len(values),
        f"wins={mean(x > 0 for x in values):.1%}",
        f"mean={mean(values):+.3f}% median={median(values):+.3f}%",
    )


def intraday(provider, sessions, daily, market, prices, end):
    # 15m raw local events, no hindsight from final event validity or future higher frames.
    symbols = ["SPY", "QQQ", "NVDA", "MU", "CVX", "LUNR"]
    raw = provider.bars(symbols, "15Min", datetime(2026, 8, 1, tzinfo=UTC), end)
    samples = defaultdict(list)
    for symbol in symbols:
        bars = aggregate(raw[symbol], sessions, "15m", source_minutes=15, now=end)
        history = []
        by_day = defaultdict(list)
        for bar in bars:
            by_day[bar.session].append(bar)
        for i, s in enumerate(sessions):
            day = by_day[s.date]
            if not day:
                continue
            history.extend(day)
            if s.date < date(2026, 10, 1):
                continue
            _, events = scan_frame(
                symbol,
                "15m",
                history[-850:],
                sessions[max(0, i - 50) : i + 1],
                s.close,
                [],
                list(daily[symbol].values())[-170:],
                [],
            )
            starts = {
                e.source_end: e for e in events if e.source_start.date() == s.date
            }
            for j, b in enumerate(day[:-2]):
                event = starts.get(b.end)
                if (
                    not event
                    or day[j + 1].start != b.end
                    or day[j + 1].end != day[j + 2].start
                ):
                    continue
                window = history[: len(history) - len(day) + j + 1][-16:]
                if len(window) < 16 or not all(
                    x.full and x.volume > 0 for x in window + day[j + 1 : j + 3]
                ):
                    continue
                pulse = momentum([x.close for x in window])
                long = event.side == "call"
                net = (1 if long else -1) * 100 * (
                    day[j + 2].close / day[j + 1].open - 1
                ) - 0.10
                result = tactical(prices[symbol], sessions[i - 72 : i], s.open, market)
                samples["all"].append(net)
                if pulse.bias == ("bullish" if long else "bearish"):
                    samples["pulse agrees"].append(net)
                    if long and result and result.condition == "long":
                        samples["pulse + prior long"].append(net)
                if long:
                    samples["long"].append(net)
                break
    for key, numbers in samples.items():
        report("15m " + key, numbers)


def main():
    cfg = Settings()
    if not cfg.alpaca_paper or not cfg.alpaca_configured:
        raise SystemExit("Paper credentials required")
    start = datetime(2021, 5, 1, tzinfo=UTC)
    end = datetime(2026, 12, 25, tzinfo=UTC)
    provider = AlpacaResearchData(cfg)
    try:
        sessions = provider.calendar(start.date(), WINDOWS[-1][-1])
        symbols = [*SYMBOLS, "CVX", "LUNR"]
        raw = provider.bars(sorted(set(symbols).union(MEMBERS)), "1Day", start, end)
        bars = {k: aggregate(v, sessions, "1D", now=end) for k, v in raw.items()}
        prices = {k: closes(v, sessions) for k, v in bars.items()}
        daily = {s: {b.session: b for b in bars[s]} for s in symbols}
        vix, rvx = [index_history(t, 0) for t in ("VIX", "RVX")]
        dates = [s.date for s in sessions]
        if (
            not dates
            or dates[-1] != WINDOWS[-1][-1]
            or dates[-1] not in vix
            or dates[-1] not in rvx
            or any(not v for v in daily.values())
        ):
            raise SystemExit("Missing daily market data")
        market = MarketInputs(
            vix, rvx, regime_series(dates, prices, vix, tail=len(dates))
        )
        print(
            "Market inputs", len(dates), len(vix), len(rvx), market.regimes[dates[-1]]
        )
        for label, first, last in WINDOWS:
            trials, _ = replay(daily, sessions, first, last)
            print(label)
            samples = defaultdict(list)
            for trade in trials:
                if trade.state != "breakout" or trade.side < 0:
                    continue
                i = trade.signal_session
                read = tactical(
                    prices[trade.ticker],
                    sessions[i - 71 : i + 1],
                    sessions[i].close,
                    market,
                )
                group = trade.horizon
                samples[group, "all"].append(trade.net)
                if read and read.condition != "unavailable":
                    samples[group, "covered"].append(trade.net)
                    if read.condition == "long":
                        samples[group, "long"].append(trade.net)
                        if read.rvx_gap_50 is not None and read.rvx_gap_50 > 0:
                            samples[group, "long + slow"].append(trade.net)
            for h in HOLDS:
                for tag in ("all", "covered", "long", "long + slow"):
                    report(h + " " + tag, samples[h, tag])
        intraday(provider, sessions, daily, market, prices, end)
    finally:
        provider.close()


if __name__ == "__main__":
    main()
