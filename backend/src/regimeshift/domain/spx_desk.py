"""Read-only SPX research. No broker or order model dependencies."""

import math
from datetime import date, datetime, time, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from regimeshift.domain.models import PricePoint
from regimeshift.domain.scanner_diagnostics import NEW_YORK as NY

MIN = timedelta(minutes=1)


class Node(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    strike: int = Field(gt=0)
    gex_m: float
    call_oi: int = Field(ge=0)
    put_oi: int = Field(ge=0)
    call_iv: float = Field(ge=0)
    put_iv: float = Field(ge=0)
    high_oi: bool
    estimate_m: float | None = None


class MapDay(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    source: date
    session: date
    reference: float = Field(gt=0)
    net_m: float
    nodes: list[Node]

    @model_validator(mode="after")
    def check_session(self):
        if not 1 <= (self.session - self.source).days <= 4 or self.session.weekday() > 4:
            raise ValueError("Invalid source/session pair")
        if (
            len(self.nodes) != 10
            or len({n.strike for n in self.nodes}) != 10
            or any(abs(n.strike / self.reference - 1) > 0.03001 for n in self.nodes)
        ):
            raise ValueError("Invalid strike profile")
        return self


class Premium(BaseModel):
    end: datetime
    strike: int
    call: float
    put: float
    call_volume: int
    put_volume: int
    spread_change: float
    acceleration: float
    basis: float
    evidence: Literal["call", "put", "mixed", "unreliable"]


class RangeFailure(BaseModel):
    """An observation on two cash indexes, independent of the dated options setup."""

    at: datetime
    checked_through: datetime
    boundary: Literal["high", "low"]
    spx_level: float
    ndx_level: float
    spx_close: float
    ndx_close: float
    spx_extreme: float


class Desk(BaseModel):
    as_of: datetime
    profile: MapDay | None = None
    state: Literal["NO TRADE", "WAIT", "WATCH", "BREAK"] = "NO TRADE"
    reason: str
    bar_end: datetime | None = None
    spot: float | None = None
    nearest: int | None = None
    side: Literal["call", "put"] | None = None
    trigger: float | None = None
    invalidation: float | None = None
    target: int | None = None
    setup_at: datetime | None = None
    peer: bool | None = None
    risk: str = "Unavailable"
    bias: str = "Unavailable"
    regime: str = "Unavailable"
    range_failure: RangeFailure | None = None
    premium: Premium | None = None
    tape_status: str = "No synchronized options sample"


def range_failure(
    cash: list[PricePoint], ndx: list[PricePoint], now: datetime
) -> RangeFailure | None:
    """Both indexes return inside their 30m ranges on the same completed minute."""
    local = now.astimezone(NY)
    if local.weekday() >= 5 or not time(10, 5) <= local.time() < time(14, 56):
        return None
    start = local.replace(hour=9, minute=30, second=0, microsecond=0)
    lanes = [[b for b in rows if start <= b.timestamp <= now - MIN] for rows in (cash, ndx)]
    if not all(lanes):
        return None
    end = min(lane[-1].timestamp for lane in lanes) + MIN
    if now - end >= 2 * MIN:
        return None
    # Never pair a stale peer with a newer cash candle or bridge a missing minute.
    size = (end - start) // MIN
    bounds = []
    for lane in lanes:
        if len(lane) < size or any(
            b.timestamp != start + i * MIN or b.high is None or b.low is None
            for i, b in enumerate(lane[:size])
        ):
            return None
        bounds.append((min(b.low for b in lane[:30]), max(b.high for b in lane[:30])))

    spx, peer = lanes
    (spx_low, spx_high), (peer_low, peer_high) = bounds
    for i in range(size - 1, size - 6, -1):
        at = start + (i + 1) * MIN
        if at.time() < time(10, 5) or now - at >= 5 * MIN:
            break
        a, b = spx[i - 1], spx[i]
        x, y = peer[i - 1], peer[i]
        if not (spx_low < b.close < spx_high and peer_low < y.close < peer_high):
            continue
        if b.close < a.low and a.close > spx_high and y.close < x.low and x.close > peer_high:
            boundary, level, other, extreme = "high", spx_high, peer_high, max(a.high, b.high)
            if any(bar.high > extreme for bar in spx[i + 1 :]):
                return None
        elif b.close > a.high and a.close < spx_low and y.close > x.high and x.close < peer_low:
            boundary, level, other, extreme = "low", spx_low, peer_low, min(a.low, b.low)
            if any(bar.low < extreme for bar in spx[i + 1 :]):
                return None
        else:
            continue
        return RangeFailure(
            at=at,
            checked_through=end,
            boundary=boundary,
            spx_level=round(level, 2),
            ndx_level=round(other, 2),
            spx_close=round(b.close, 2),
            ndx_close=round(y.close, 2),
            spx_extreme=round(extreme, 2),
        )
    return None


def modeled_gamma(n: Node, spot: float, end: datetime, session: date) -> float | None:
    """0DTE PM gamma scenario, frozen prior IV/OI, zero rates and yield."""
    end = end.astimezone(NY)
    remaining = (datetime.combine(session, time(16), NY) - end).total_seconds()
    if end.date() != session or remaining <= 0 or spot <= 0 or min(n.call_iv, n.put_iv) <= 0:
        return None

    def dollars(iv, oi):
        v = iv * math.sqrt(remaining / (365 * 86400))
        d1 = math.log(spot / n.strike) / v + v / 2
        return math.exp(-d1 * d1 / 2) / math.sqrt(2 * math.pi) * oi * spot / v / 1e6

    return round(dollars(n.call_iv, n.call_oi) - dollars(n.put_iv, n.put_oi), 3)


def pressure(end, strike, spot, calls, puts):
    """Five consecutive completed minutes. Compare adjacent two-minute changes."""
    c, p = [], []
    for lane, rows in ((c, calls), (p, puts)):
        for i in range(5, 0, -1):
            close, size = rows[end - i * MIN]
            if not math.isfinite(close) or close <= 0 or size <= 0:
                raise ValueError("Unusable print")
            lane.append(close)
    pair = [a - b for a, b in zip(c, p, strict=True)]
    change = pair[4] - pair[2]
    basis = strike + pair[4] - spot
    cv, pv = calls[end - MIN][1], puts[end - MIN][1]
    flag = "mixed"
    if abs(basis) > 5 or min(cv, pv) < 5:
        flag = "unreliable"
    elif change > 0 and c[4] > c[2]:
        flag = "call"
    elif change < 0 and p[4] > p[2]:
        flag = "put"
    return Premium(
        end=end,
        strike=strike,
        call=c[4],
        put=p[4],
        call_volume=cv,
        put_volume=pv,
        basis=round(basis, 2),
        spread_change=round(change, 2),
        acceleration=round(change - (pair[2] - pair[0]), 2),
        evidence=flag,
    )


def conditions(bars: list[PricePoint]) -> str:
    """Index version of the Pine close-only filter, with no synthetic volume."""
    if len(bars) < 26:
        return "Warming up"
    tr = []
    crossings = []
    ema = bars[0].close
    atr = None
    shock = False
    old = False
    for i, b in enumerate(bars):
        prev = bars[i - 1].close if i else b.close
        rng = max(b.high, prev) - min(b.low, prev)
        tr.append(rng)
        old, shock = shock, atr is not None and atr > 0 and rng >= 2.5 * atr
        if i == 13:
            atr = sum(tr) / 14
        elif atr is not None:
            atr = (13 * atr + rng) / 14
        prior = ema
        ema += (b.close - ema) * 2 / 11
        crossings.append((prev <= prior and b.close > ema) or (prev >= prior and b.close < ema))
    path = sum(abs(bars[i].close - bars[i - 1].close) for i in range(-12, 0))
    if not atr or not sum(tr[-25:-5]) or not sum(tr[-5:]):
        return "No range"
    if shock or old:
        return "Shock cooldown"
    low = abs(bars[-1].close - bars[-13].close) <= 0.22 * path
    if not path or (low and sum(crossings[-12:]) >= 3):
        return "Chop"
    if low or 4 * sum(tr[-5:]) < 0.6 * sum(tr[-25:-5]):
        return "Caution"
    return "Clear"


def sweep(bars, nodes):
    """Close-based reclaim of the prior 12 bars, inside a three-point gamma radius."""
    b = bars[-1]
    prev = bars[-13:-1]
    lo, hi = min(x.low for x in prev), max(x.high for x in prev)
    if (b.low < lo) == (b.high > hi) or b.high <= b.low:
        return None
    for d, wick, bound, trigger in [(1, b.low, lo, b.high), (-1, b.high, hi, b.low)]:
        if not d * (wick - bound) < 0 < d * (b.close - bound):
            continue
        if d * (b.close - wick) < 0.55 * (b.high - b.low):
            continue
        node = min(nodes, key=lambda x: abs(wick - x.strike))
        if abs(wick - node.strike) <= 3:
            return d, wick, trigger, node.strike
    return None


def regime(bars, end):
    """Descriptive opening range flags, never inputs to the signal."""
    start = end.replace(hour=9, minute=30)
    today = [b for b in bars if b.timestamp >= start]
    if (
        not today
        or len(today) * 3 * MIN != end - start
        or any(b.timestamp != start + i * 3 * MIN for i, b in enumerate(today))
    ):
        return "Incomplete"
    if len(today) <= 10:
        return "Opening range"
    if min(b.close for b in today[-2:]) > max(b.high for b in today[:10]):
        return "Above 30m range"
    if max(b.close for b in today[-2:]) < min(b.low for b in today[:10]):
        return "Below 30m range"
    span = max(b.high for b in today) - min(b.low for b in today)
    if end.hour >= 13 and span <= 0.005 * today[-1].close:
        return "Quiet afternoon"
    return "Mixed"


def evaluate(desk: Desk, three, five, peer):
    """Use the most recent 3m setup and subsequent 5m close. No retroactive alerts."""
    now = desk.as_of.astimezone(NY)
    profile = desk.profile

    def stop(message):
        desk.state = "NO TRADE"
        desk.reason = message
        return desk

    if profile is None or profile.session != now.date():
        return stop("No matching dated chain")
    if not time(9, 30) <= now.time() < time(16):
        return stop("Outside the cash session")
    if not three or not five:
        return stop("Awaiting completed bars")
    end = (three[-1].timestamp + 3 * MIN).astimezone(NY)
    last = (five[-1].timestamp + 5 * MIN).astimezone(NY)
    if not timedelta(0) <= now - end < 4 * MIN or not timedelta(0) <= end - last < 5 * MIN:
        return stop("Cash bars stale or misaligned")
    if end.date() != now.date() or last.date() != now.date():
        return stop("No current cash bars")
    desk.spot = round(three[-1].close, 2)
    desk.bar_end = end
    desk.nearest = min(profile.nodes, key=lambda n: abs(desk.spot - n.strike)).strike
    desk.profile = profile.model_copy(
        update={
            "nodes": [
                n.model_copy(
                    update={"estimate_m": modeled_gamma(n, desk.spot, end, profile.session)}
                )
                for n in profile.nodes
            ]
        }
    )
    desk.risk = conditions(three)
    desk.regime = regime(three, end)
    if len(five) >= 3:
        move = five[-1].close - five[-3].open
        desk.bias = "Up" if move > 0 else "Down" if move < 0 else "Flat"
    if not time(10, 5) <= end.time() <= time(14, 55) or now.time() >= time(14, 56):
        return stop("Outside the 10:05–14:55 ET research window")
    for bars, length, count in ((three, 3, 29), (five, 5, 4)):
        if len(bars) < count or any(
            b.timestamp - a.timestamp != length * MIN
            and b.timestamp.astimezone(NY).date() == a.timestamp.astimezone(NY).date()
            for a, b in zip(bars[-count:-1], bars[-count + 1 :], strict=True)
        ):
            return stop("Incomplete cash bars")
    if three[-13].timestamp.astimezone(NY).date() != now.date():
        return stop("Awaiting 12 full prior session bars")
    if desk.risk != "Clear":
        return stop(desk.risk)
    aligned = {x.timestamp: x for x in peer}
    desk.state = "WAIT"
    desk.reason = "Waiting for a 3m sweep near prior gamma"
    for j in range(len(three) - 1, len(three) - 5, -1):
        bar = three[j]
        at = (bar.timestamp + 3 * MIN).astimezone(NY)
        if (
            at.date() != now.date()
            or at.time() < time(10, 5)
            or three[j - 12].timestamp.astimezone(NY).date() != now.date()
        ):
            break
        candidate = sweep(three[: j + 1], profile.nodes)
        if not candidate:
            continue
        d, wick, trigger, strike = candidate
        if conditions(three[: j + 1]) != "Clear":
            break
        desk.setup_at = at
        desk.side = "call" if d > 0 else "put"
        desk.trigger = round(trigger, 2)
        desk.invalidation = round(wick, 2)
        desk.nearest = strike
        ahead = [n.strike for n in profile.nodes if d * (n.strike - trigger) > 0]
        desk.target = min(ahead, key=lambda x: abs(x - trigger), default=None)
        context = [aligned.get(b.timestamp) for b in three[j - 12 : j + 1]]
        if all(context):
            desk.peer = (
                context[-1].low > min(p.low for p in context[:-1])
                if d == 1
                else context[-1].high < max(p.high for p in context[:-1])
            )
        if any((x.low < wick if d == 1 else x.high > wick) for x in three[j + 1 :]):
            return stop("Reversal wick breached")
        if desk.peer is not True:
            return stop("NDX unavailable" if desk.peer is None else "NDX confirmed the extreme")
        desk.state = "WATCH"
        desk.reason = "Waiting for a later 5m close beyond the trigger"
        if last > at and last <= end and d * (five[-1].close - trigger) > 0:
            desk.state = "BREAK"
            desk.reason = "Price break only · verify option quotes separately"
        break
    return desk
