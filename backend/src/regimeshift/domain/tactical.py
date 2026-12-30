"""Closed-bar interpretation of the ECON 139 tactical, VRP and breadth workbooks."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from math import isfinite, sqrt
from statistics import fmean

from regimeshift.domain.opportunities import (
    BasketRegime,
    MomentumPulse,
    ResearchBar,
    Session,
    TacticalReading,
)

BASKETS = {
    "Disinflation": ("QQEW", "NVDA", "IWO"),
    "Reflation": ("XLE", "BNO", "SIL"),
    "Stagflation": ("COST", "NEM", "PEP"),
    "Deflation": ("UUP", "VIXY", "TLT"),
}
MEMBERS = tuple(s for group in BASKETS.values() for s in group)
Series = Mapping[date, float]


@dataclass(frozen=True)
class MarketInputs:
    vix: Series = field(default_factory=dict)
    rvx: Series = field(default_factory=dict)
    regimes: Mapping[date, BasketRegime] = field(default_factory=dict)


def closes(bars: list[ResearchBar], sessions: list[Session]) -> dict[date, float]:
    """Keep only verified regular-session observations. Windows check every date."""
    calendar = {s.date: s for s in sessions}
    return {
        b.session: b.close
        for b in bars
        if (s := calendar.get(b.session))
        and b.full
        and b.start == s.open
        and b.end == s.close
        and b.volume > 0
        and 0 < b.low <= min(b.open, b.close)
        and max(b.open, b.close) <= b.high
        and isfinite(b.high)
    }


def _std(xs: Sequence[float]) -> float:
    center = fmean(xs)
    return sqrt(sum((x - center) ** 2 for x in xs) / (len(xs) - 1))


def _rsi(p: list[float], n: int) -> float:
    # The sheet uses simple rolling gains/losses, not Wilder smoothing.
    delta = [p[i] - p[i - 1] for i in range(-n, 0)]
    total = sum(map(abs, delta))
    return 100 * sum(max(0, x) for x in delta) / total if total else 50.0


def _spread(p: list[float], fast: int, slow: int, smooth: int) -> float:
    return fmean(
        fmean(p[i - fast : i]) - fmean(p[i - slow : i])
        for i in range(len(p) - smooth + 1, len(p) + 1)
    )


def momentum(p: list[float], slow: bool = False) -> MomentumPulse:
    """The basket sheet uses smoothed SMA differences despite the MACD label."""
    spread = _spread(p, 12, 26, 9) if slow else _spread(p, 6, 13, 4)
    rsi = _rsi(p, 21 if slow else 14)
    bias = (
        "bullish"
        if spread > 0 and rsi > 50
        else ("bearish" if spread < 0 and rsi < 50 else "neutral")
    )
    return MomentumPulse(rsi=round(rsi, 3), spread=round(spread, 6), bias=bias)


def _returns(p: list[float]) -> list[float]:
    return [p[i] / p[i - 1] - 1 for i in range(1, len(p))]


def _hv(returns: list[float]) -> float:
    return _std(returns) * sqrt(252) * 100


def _gap(returns: list[float], iv: list[float], window: int, smooth: int) -> float:
    # The last reference close corresponds to the last underlying return.
    tail = returns[-(window + smooth - 1) :]
    return fmean(x - _hv(tail[i : i + window]) for i, x in enumerate(iv[-smooth:]))


def _values(series: Series, dates: list[date], n: int) -> list[float]:
    xs = [series.get(day, 0.0) for day in dates[-n:]]
    return xs if len(xs) == n and all(isfinite(x) and x > 0 for x in xs) else []


def regime_series(
    dates: list[date], prices: Mapping[str, Series], vix: Series, *, tail: int = 2
) -> dict[date, BasketRegime]:
    """19 sessions of votes from a fixed panel of available names per window."""
    votes = {symbol: [] for symbol in MEMBERS}
    out = {}
    for end in range(max(34, len(dates) - tail - 17), len(dates) + 1):
        days = dates[end - 34 : end]
        iv = _values(vix, days, 5)
        for symbol in MEMBERS:
            p = _values(prices.get(symbol, {}), days, 34)
            bit = None
            if p and iv:
                slow = _gap(_returns(p[-10:]), iv, 5, 5) > 0
                bit = momentum(p, slow).bias == "bullish"
            votes[symbol].append(bit)
        if len(votes[MEMBERS[0]]) < 19:
            continue
        counts = {}
        missing = []
        for group, members in BASKETS.items():
            eligible = [sym for sym in members if None not in votes[sym][-19:]]
            missing.extend(sym for sym in members if sym not in eligible)
            # Require a majority in every group, and never treat missing as bearish.
            counts[group] = (
                fmean(sum(votes[sym][-19:]) for sym in eligible) / 19
                if len(eligible) >= 2
                else None
            )
        leaders = []
        if None not in counts.values():
            leaders = [g for g, x in counts.items() if x == max(counts.values())]
        out[days[-1]] = BasketRegime(
            leader=leaders[0] if len(leaders) == 1 else None, breadth=counts, missing=missing
        )
    return out


def _day(p: list[float], vix: list[float]):
    ret = _returns(p)
    rsi = _rsi(p, 21)
    vcf = _hv(ret[-63:]) - _hv(ret[-21:])
    spread = _spread(p, 5, 21, 5)
    gap = _gap(ret, vix, 5, 5) if len(vix) >= 5 else None
    sd = _std(vix) if len(vix) == 21 else 0
    z = (vix[-1] - fmean(vix)) / sd if sd else None
    votes = {
        "rsi": rsi >= 50,
        "vcf": vcf > 0,
        "iv_z": z < 0 if z is not None else None,
        "vrp": gap > 0 if gap is not None else None,
        "dma": spread > 0,
    }
    return votes, rsi, vcf, spread, gap, z


def _condition(score: float | None, regime: BasketRegime):
    if score is None or not regime.leader:
        return "unavailable"
    if regime.leader in ("Disinflation", "Reflation"):
        return "long" if score >= 1.5 else "wait"
    # Both sheet tests are >=. A defensive-regime exit is never a short.
    return "exit" if score >= 3.5 else "wait"


def tactical(
    prices: Series, sessions: list[Session], now: datetime, market: MarketInputs
) -> TacticalReading | None:
    """Use ordered exchange sessions. Ignore any market or symbol data after the cutoff."""
    done = [s for s in sessions if s.close <= now][-72:]
    if len(done) < 64 or now - done[-1].close > timedelta(days=7):
        return None
    days = [s.date for s in done]
    if not _values(prices, days, 64):
        return None
    totals = []
    for lag in range(5, -1, -1):
        dates = days[: len(days) - lag]
        sample = _values(prices, dates, 64)
        if not sample:
            totals.append(None)
            continue
        iv = _values(market.vix, dates, 21) or _values(market.vix, dates, 5)
        votes, rsi, vcf, spread, gap, z = _day(sample, iv)
        totals.append(sum(votes.values()) if None not in votes.values() else None)

    score = fmean(totals[1:]) if None not in totals[1:] else None
    prior = fmean(totals[:-1]) if None not in totals[:-1] else None
    regime = market.regimes.get(days[-1], BasketRegime())
    state = _condition(score, regime)
    old = _condition(prior, market.regimes.get(days[-2], BasketRegime()))

    def rvx_gap(dates: list[date], smooth: int):
        series = _values(prices, dates, 21 + smooth)
        iv = _values(market.rvx, dates, smooth)
        return _gap(_returns(series), iv, 21, smooth) if series and iv else None

    def cross(value, prior_value):
        if value is not None and prior_value is not None:
            if value > 0 >= prior_value:
                return "positive"
            if value < 0 <= prior_value:
                return "negative"
        return None

    medium, slow = rvx_gap(days, 21), rvx_gap(days, 50)
    return TacticalReading(
        as_of=done[-1].close,
        votes=votes,
        rsi_21=rsi,
        dma_spread=spread,
        hv_63_minus_21=vcf,
        vix_z=z,
        vix_gap_5=gap,
        rvx_gap_21=medium,
        rvx_gap_50=slow,
        rvx_cross_21=cross(medium, rvx_gap(days[:-1], 21)),
        rvx_cross_50=cross(slow, rvx_gap(days[:-1], 50)),
        score_5=score,
        regime=regime,
        condition=state,
        new_condition=state in ("long", "exit") and old not in ("unavailable", state),
    )
