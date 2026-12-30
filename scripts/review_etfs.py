"""Bounded SPY/QQQ paper research. Generate a compact wiki note without an LLM or orders."""

import argparse
import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from regimeshift.config import Settings
from regimeshift.domain.opportunities import Opportunity, OpportunityBoard
from regimeshift.domain.scanner_diagnostics import valid_ohlc
from regimeshift.services.opportunity_board import BoardState, _scan_asset
from regimeshift.services.opportunity_data import NY, AlpacaResearchData

SYMBOLS = ["SPY", "QQQ"]
MIN = timedelta(minutes=1)
PT = ZoneInfo("America/Los_Angeles")
REVIEWS = Path(__file__).resolve().parents[1] / "docs" / "trading-wiki" / "reviews"


def clock(t):
    return t.astimezone(PT).strftime("%H:%M")


def session_rows(points, session):
    rows = [b for b in points if session.open <= b.timestamp < session.close]
    if len(rows) != 390 or any(
        b.timestamp != session.open + i * MIN
        or not valid_ohlc(b)
        or not b.vwap
        or not b.low <= b.vwap <= b.high
        or b.volume <= 0
        for i, b in enumerate(rows)
    ):
        raise ValueError(f"Missing, duplicate or invalid SIP minute on {session.date}")
    return rows


def setup_times(pair):
    """Yield each rule's first signal per direction. i is the first unseen minute."""
    bounds = {
        n: [(min(b.low for b in a[:n]), max(b.high for b in a[:n])) for a in pair]
        for n in (5, 30)
    }
    vol = [0, 0]
    pv = [0.0, 0.0]
    seen = set()
    previous_bias = 0
    for i in range(1, min(len(pair[0]), 390 - 15) + 1):
        for j, rows in enumerate(pair):
            b = rows[i - 1]
            pv[j] += b.vwap * b.volume
            vol[j] += b.volume
        vs = [rows[i - 1].close - pv[j] / vol[j] for j, rows in enumerate(pair)]
        bias = 1 if min(vs) > 0 else -1 if max(vs) < 0 else 0
        matches = []
        if (
            5 < i <= 120
            and bias
            and all(
                (a[i - 1].close > hi if bias > 0 else a[i - 1].close < lo)
                for a, (lo, hi) in zip(pair, bounds[5], strict=True)
            )
        ):
            matches.append(("5m range + VWAP", bias))
        if 32 <= i <= 120 and all(
            lo < a[i - 1].close < hi
            for a, (lo, hi) in zip(pair, bounds[30], strict=True)
        ):
            for side in (-1, 1):
                if all(
                    (a[i - 2].close > hi if side < 0 else a[i - 2].close < lo)
                    for a, (lo, hi) in zip(pair, bounds[30], strict=True)
                ):
                    matches.append(("30m re-entry", side))
        if i % 5 == 0:
            if i > 30 and bias and previous_bias != bias:
                matches.append(("5m VWAP agreement", bias))
            previous_bias = bias
        for name, side in matches:
            if (name, side) not in seen:
                seen.add((name, side))
                yield i, name, side


def outcome(bars, i, side):
    window = bars[i : i + 15]
    entry, exit_price = window[0].open, window[-1].close
    swings = [side * (v - entry) for b in window for v in (b.high, b.low)]
    return {
        "entry": round(entry, 4),
        "exit": round(exit_price, 4),
        "move": round(side * (exit_price - entry), 4),
        "worst": round(min(swings), 4),
        "best": round(max(swings), 4),
    }


def summarize(session, raw):
    pair = [session_rows(raw[s], session) for s in SYMBOLS]
    prices = {}
    for s, bars in zip(SYMBOLS, pair, strict=True):
        lo = min(bars, key=lambda b: b.low)
        hi = max(bars, key=lambda b: b.high)
        prices[s] = {
            "open": bars[0].open,
            "close": bars[-1].close,
            "low": lo.low,
            "high": hi.high,
            "low_minute": clock(lo.timestamp),
            "high_minute": clock(hi.timestamp),
        }
    setups = []
    for i, rule, side in setup_times(pair):
        moves = {
            s: outcome(bars, i, side) for s, bars in zip(SYMBOLS, pair, strict=True)
        }
        setups.append(
            {
                "at": clock(session.open + i * MIN),
                "rule": rule,
                "side": "up" if side > 0 else "down",
                "moves": moves,
            }
        )
    return {"date": str(session.date), "prices": prices, "setups": setups}


def board_replay(provider, sessions, day):
    """Run the production research board at each minute end, with only history so far."""
    snapshot = OpportunityBoard(
        generated_at=day.open, evaluated_at=day.open, source="IEX replay"
    )
    state = BoardState(provider, snapshot, sessions=sessions)
    state.daily = provider.bars(
        SYMBOLS, "1Day", day.open - timedelta(days=205), day.open - MIN
    )
    tapes = [
        provider.bars(SYMBOLS, unit, day.open - timedelta(days=n), day.close - MIN)
        for unit, n in (("1Min", 36), ("15Min", 110))
    ]
    events = {}
    for s in SYMBOLS:
        state.items[s] = Opportunity(symbol=s, name=s, frames=[])
        updates = {}
        for lane, width in enumerate((1, 15)):
            if not any(day.open <= b.timestamp < day.close for b in tapes[lane][s]):
                raise ValueError(f"{s} has no {width}m IEX data for the requested session")
            for b in tapes[lane][s]:
                end = max(day.open + MIN, b.timestamp + width * MIN)
                updates.setdefault(end, ([], []))[lane].append(b)
        for i in range(1, 391):
            at = day.open + i * MIN
            item = _scan_asset(
                state, {"symbol": s, "name": s}, 0, *updates.get(at, ([], [])), at
            )
            state.items[s] = item
            for e in item.events:
                if e.source_end <= day.open or e.timeframe not in ("1m", "5m", "15m"):
                    continue
                row = events.setdefault(
                    e.id,
                    {
                        "symbol": s,
                        "at": clock(e.source_end),
                        "frame": e.timeframe,
                        "side": e.side,
                        "pattern": e.pattern,
                        "alignment": e.alignment,
                        "veto": e.trade_map.reasons,
                        "alert": None,
                    },
                )
                if e.alert_eligible and not row["alert"]:
                    row["alert"] = clock(at)
    return sorted(events.values(), key=lambda e: e["at"])


def review(provider, as_of, requested, count, board):
    end_date = requested or as_of.astimezone(NY).date()
    sessions = provider.calendar(
        end_date - timedelta(days=210 if board else 21), end_date
    )
    days = [
        s
        for s in sessions
        if s.close + 16 * MIN <= as_of and s.close - s.open == 390 * MIN
    ]
    if len(days) < count or (requested and days[-1].date != requested):
        raise ValueError(
            "Need completed full sessions with at least 16 minutes of data lag"
        )
    target = days[-1]
    raw = provider.bars(
        SYMBOLS, "1Min", days[-count].open, target.close - MIN, feed="sip"
    )
    reports = [summarize(day, raw) for day in days[-count:]]
    result = reports[-1]
    result["prior_sessions"] = [r["date"] for r in reports[:-1]]
    for item in result["setups"]:
        prior = [
            e
            for r in reports[:-1]
            for e in r["setups"]
            if (e["rule"], e["side"]) == (item["rule"], item["side"])
        ]
        item["prior_both_positive"] = sum(
            all(m["move"] > 0 for m in e["moves"].values()) for e in prior
        )
        item["prior_events"] = len(prior)
    if board:
        result["board"] = board_replay(provider, sessions, target)
    return result


def markdown(r):
    prior = ", ".join(r["prior_sessions"]) or "none"
    lines = [
        f"# {r['date']} · SPY and QQQ",
        "",
        "[Wiki](../README.md) · [Rules and assumptions](../method.md) · Pacific time",
        "",
        (
            "Alpaca SIP, adjusted. The times for session extremes mark the start of the minute. "
            "The extremes are visible in hindsight."
        ),
        "",
        "| ETF | Open | Low | High | Close |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for s, p in r["prices"].items():
        lines.append(
            f"| {s} | {p['open']:.2f} | {p['low']:.2f} at {p['low_minute']} | "
            f"{p['high']:.2f} at {p['high_minute']} | {p['close']:.2f} |"
        )
    lines.extend(
        [
            "",
            "## Price studies",
            "",
            (
                "Times are completed-bar signals. Each ETF shows the next open → 15-minute close, "
                "then the directional change and worst adverse move in dollars per share. "
                "Positive change favors the stated direction. Costs and options are excluded."
            ),
            "",
            "| PT | Rule | Direction | SPY | QQQ | Prior both positive |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for e in r["setups"]:
        cells = [
            f"{m['entry']:.2f} → {m['exit']:.2f} ({m['move']:+.3f}, {m['worst']:+.3f})"
            for m in e["moves"].values()
        ]
        n = e["prior_events"]
        rate = f"{e['prior_both_positive']}/{n}" if n else "—"
        lines.append(
            f"| {e['at']} | {e['rule']} | {e['side']} | {' | '.join(cells)} | {rate} |"
        )
    if not r["setups"]:
        lines.append("| — | No matches | — | — | — | — |")
    lines.extend(
        [
            "",
            (
                f"Prior full sessions included in the comparison were {prior}. "
                "Only matching rule and direction count. A dash means no comparison."
            ),
        ]
    )
    if "board" in r:
        events = r["board"]
        lines.extend(
            [
                "",
                "## Terminal replay",
                "",
                (
                    f"Alpaca IEX, partial venue. {len(events)} raw candidates, "
                    f"{sum(bool(e['alert']) for e in events)} eligible for a research alert. "
                    "Alignment and filters refer to the signal minute. Alert time is first eligibility."
                ),
                "",
                "| PT | ETF | Setup | Alignment | Filters | Alert PT |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for e in events:
            lines.append(
                f"| {e['at']} | {e['symbol']} | {e['frame']} {e['side']} {e['pattern']} | "
                f"{e['alignment'].replace('_', ' ')} | {', '.join(e['veto']) or 'Clear'} | "
                f"{e['alert'] or '—'} |"
            )
    else:
        lines.extend(["", "Terminal replay skipped. Alert eligibility is unknown."])
    return "\n".join(lines) + "\n"


def save_review(r, folder=REVIEWS):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{r['date']}.md"
    with path.open("x", encoding="utf-8") as f:
        f.write(markdown(r))
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--date", type=date.fromisoformat, help="YYYY-MM-DD, default latest full day"
    )
    parser.add_argument("--sessions", type=int, default=1, choices=range(1, 6))
    parser.add_argument(
        "--board", action="store_true", help="Replay IEX board on target day only"
    )
    parser.add_argument("--json", action="store_true", help="Print structured results")
    parser.add_argument(
        "--save", action="store_true", help="Create a dated wiki note once"
    )
    args = parser.parse_args()
    settings = Settings()
    if not settings.alpaca_paper or not settings.alpaca_configured:
        parser.error("Configured paper research credentials required")
    provider = AlpacaResearchData(settings)
    try:
        result = review(
            provider, datetime.now(UTC), args.date, args.sessions, args.board
        )
    finally:
        provider.close()
    if args.save:
        try:
            save_review(result)
        except FileExistsError:
            parser.error(
                "Review already exists. Omit --save to compare without overwriting it."
            )
    print(json.dumps(result, indent=2) if args.json else markdown(result))


if __name__ == "__main__":
    main()
