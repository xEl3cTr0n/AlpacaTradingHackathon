"""Fixed dated, read-only IEX daily replay. Prints aggregate metrics only."""

from collections import Counter
from dataclasses import dataclass
from datetime import UTC, date, datetime
from statistics import mean, median

from regimeshift.config import Settings
from regimeshift.domain.mtf_scanner import aggregate
from regimeshift.domain.swings import swings
from regimeshift.services.opportunity_data import AlpacaResearchData

SYMBOLS = [
    "SPY",
    "QQQ",
    "IWM",
    "DIA",
    "XLK",
    "XLF",
    "XLE",
    "XLV",
    "AAPL",
    "MSFT",
    "AMZN",
    "NVDA",
    "MU",
    "JPM",
    "JNJ",
    "XOM",
]
WINDOWS = (
    ("2022–24", date(2022, 1, 1), date(2024, 12, 31)),
    ("2025–26", date(2025, 1, 1), date(2026, 12, 24)),
)
HOLDS = {"days": 3, "weeks": 10, "months": 42, "position": 84}
COST_PCT = 0.10


@dataclass
class Trial:
    ticker: str
    horizon: str
    state: str
    side: int
    change: float
    risk: float
    net: float
    stopped: bool
    exit_session: int
    signal_session: int


def simulate(ticker, signal, path, i):
    """Next session open through planned close. Use adverse open if a stop gaps."""
    entry = path[0].open
    side = 1 if signal.direction == "bullish" else -1
    stop = signal.invalidation
    if side * (entry - stop) <= 0:
        return None
    fill, stopped = path[-1].close, False
    offset = len(path)
    for day, b in enumerate(path, 1):
        if b.low <= stop if side == 1 else b.high >= stop:
            offset = day
            fill = min(stop, b.open) if side == 1 else max(stop, b.open)
            stopped = True
            break
    return Trial(
        ticker,
        signal.horizon,
        signal.state,
        side,
        abs(signal.change_pct),
        100 * abs(entry - stop) / entry,
        100 * side * (fill / entry - 1) - COST_PCT,
        stopped,
        i + offset,
        i,
    )


def replay(tapes, sessions, start, end):
    trades = []
    skipped = Counter()
    for ticker, data in tapes.items():
        last_exit = {}
        bars = [data.get(s.date) for s in sessions]
        for i, s in enumerate(sessions):
            if s.date < start or s.date > end:
                continue
            history = slice(max(0, i - 126), i + 1)
            for signal in swings([b for b in bars[history] if b], sessions[history], s.close):
                k = signal.horizon
                if signal.health != "ready":
                    skipped["history"] += 1
                    continue
                if signal.state not in ("watch", "breakout") or i < last_exit.get(k, 0):
                    continue
                n = HOLDS[k]
                if i + n >= len(sessions) or sessions[i + n].date > end:
                    skipped["boundary"] += 1
                    continue
                path = bars[i + 1 : i + n + 1]
                if not all(b and b.volume > 0 for b in path):
                    skipped["path"] += 1
                    continue
                row = simulate(ticker, signal, path, i)
                if row:
                    trades.append(row)
                    last_exit[k] = row.exit_session
                else:
                    skipped["gap"] += 1
    return trades, skipped


def summarize(trades):
    for horizon, days in HOLDS.items():
        for state in ["watch", "breakout"]:
            group = [t for t in trades if t.horizon == horizon and t.state == state]
            if not group:
                continue
            pct = [t.net for t in group]
            wins = [t for t in group if t.net > 0]
            losses = [t for t in group if t.net <= 0]
            ticker_profit = Counter()
            for t in wins:
                ticker_profit[t.ticker] += t.net
            top, share = ticker_profit.most_common(1)[0] if wins else ("—", 0)
            other = [t.net for t in group if t.ticker != top]
            ex_top = f"{mean(other):+.2f}%" if other else "—"
            share_label = f"{top} {share / sum(ticker_profit.values()):.0%}" if wins else "—"

            def pair(field, groups=(wins, losses)):
                return " / ".join(
                    f"{median(getattr(t, field) for t in bucket):.2f}" if bucket else "—"
                    for bucket in groups
                )

            print(
                f"| {days} | {state} | {len(wins)}/{len(group)} | {len(wins) / len(group):.1%} | "
                f"{mean(pct):+.2f}% | {median(pct):+.2f}% | "
                f"{sum(t.stopped for t in group) / len(group):.1%} | "
                f"{pair('change')} | {pair('risk')} | {share_label} | {ex_top} |"
            )


def main():
    settings = Settings()
    if not settings.alpaca_paper or not settings.alpaca_configured:
        raise SystemExit("Paper market-data credentials required")
    start = datetime(2021, 5, 1, tzinfo=UTC)
    end = datetime(2026, 12, 25, tzinfo=UTC)
    provider = AlpacaResearchData(settings)
    try:
        sessions = provider.calendar(start.date(), WINDOWS[-1][2])
        raw = provider.bars(SYMBOLS, "1Day", start, end)
    finally:
        provider.close()
    tapes = {
        name: {b.session: b for b in aggregate(raw[name], sessions, "1D", now=end)}
        for name in SYMBOLS
    }
    if not sessions or sessions[-1].date != WINDOWS[-1][2] or any(not d for d in tapes.values()):
        raise SystemExit("Incomplete IEX or exchange calendar coverage")
    print(
        "Symbols",
        len(tapes),
        "sessions",
        len(sessions),
        "received daily bars",
        sum(map(len, tapes.values())),
    )
    for label, first, last in WINDOWS:
        trades, skipped = replay(tapes, sessions, first, last)
        print(label, dict(skipped))
        summarize(trades)


if __name__ == "__main__":
    main()
