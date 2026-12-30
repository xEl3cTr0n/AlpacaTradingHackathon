"""Read-only fixed-tenor IV, separate from price-regime percentiles."""

from datetime import date, datetime
from math import isfinite, log, sqrt
from statistics import stdev
from zoneinfo import ZoneInfo

from regimeshift.domain.opportunities import HorizonComparison, VolatilityLens

NY = ZoneInfo("America/New_York")


def lens(snapshot: HorizonComparison, closes: list[tuple[date, float]], now: datetime):
    today = now.astimezone(NY).date()
    result = VolatilityLens()
    daily = sorted({day: px for day, px in closes if day < today}.items())[-21:]
    if daily and isfinite(daily[-1][1]) and daily[-1][1] > 0:
        result.prior_close = daily[-1][1]
        result.realized_through = daily[-1][0]
    if len(daily) == 21 and all(isfinite(p) and p > 0 for _, p in daily):
        returns = [log(p / q) for (_, p), (_, q) in zip(daily[1:], daily, strict=False)]
        result.realized_20d = stdev(returns) * sqrt(252)
        result.realized_through = daily[-1][0]
    spot_time = snapshot.underlying_at
    if not spot_time or not spot_time.tzinfo or not -5 <= (now - spot_time).total_seconds() <= 60:
        result.note = "Underlying time missing or stale"
        return result
    tenors = {}
    for bucket in snapshot.buckets:
        if not (
            bucket.call
            and bucket.put
            and bucket.dte
            and bucket.expiration
            and (bucket.expiration - today).days == bucket.dte
        ):
            continue
        legs = (bucket.call, bucket.put)
        if not all(
            leg.freshness == "fresh"
            and leg.quote_at
            and leg.quote_at.tzinfo
            and -5 <= (now - leg.quote_at).total_seconds() <= 30
            and leg.iv
            and isfinite(leg.iv)
            and leg.iv > 0
            and leg.spread_fraction is not None
            and 0 <= leg.spread_fraction <= 0.1
            and leg.bid_size
            and leg.bid_size > 0
            and leg.ask_size
            and leg.ask_size > 0
            for leg in legs
        ):
            continue
        value = (bucket.call.iv + bucket.put.iv) / 2
        if 2 <= bucket.dte <= 7:
            result.front_iv = value
            tenors["front"] = bucket.dte
        elif 8 <= bucket.dte <= 21:
            result.back_iv = value
            tenors["back"] = bucket.dte
    if not result.front_iv or not result.back_iv:
        result.note = "Need two fresh ATM pairs with size and spreads ≤10%"
        return result
    a, b = tenors["front"], tenors["back"]
    near, far = a * result.front_iv**2, b * result.back_iv**2
    if far < near:
        result.note = "Total variance decreases with expiry · check quotes"
        return result
    result.iv_8d = sqrt((near + (far - near) * (8 - a) / (b - a)) / 8)
    result.note = "8-day ATM estimate · indicative quotes"
    return result


def apply_history(result: VolatilityLens, prior: list[float]):
    sample = prior[-251:]
    if result.iv_8d is not None:
        sample = [*sample, result.iv_8d]
    result.history_days = len(sample)
    if len(sample) == 252 and max(sample) > min(sample):
        result.rank = (sample[-1] - min(sample)) / (max(sample) - min(sample))
        result.percentile = sum(v < sample[-1] for v in sample) / 252
