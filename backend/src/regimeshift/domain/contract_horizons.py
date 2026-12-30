"""Deterministic reference pairs, separate from executable chain selection."""

import math
from datetime import date, datetime
from zoneinfo import ZoneInfo

from regimeshift.domain.opportunities import HorizonBucket, HorizonComparison, HorizonLeg


def finite(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def reference_leg(row: dict, spot: float, now: datetime, today: date) -> HorizonLeg:
    data = {
        k: row.get(k)
        for k in ("symbol", "side", "expiration", "strike", "quote_at", "open_interest_date")
    }
    for field in ("bid", "ask", "bid_size", "ask_size", "iv", "delta", "gamma", "theta", "vega"):
        data[field] = finite(row.get(field))
    for field in ("open_interest", "volume"):
        value = finite(row.get(field))
        data[field] = int(value) if value is not None and value >= 0 else None
    leg = HorizonLeg(**data)
    valid_quote = leg.bid is not None and leg.ask is not None and 0 < leg.bid <= leg.ask
    if valid_quote:
        leg.midpoint = (leg.bid + leg.ask) / 2
        leg.spread_fraction = (leg.ask - leg.bid) / leg.midpoint
    else:
        leg.diagnostics.append("Missing, zero, negative or crossed quote; no fill reference")
    if leg.quote_at:
        if leg.quote_at.tzinfo is None:
            leg.freshness = "invalid"
            leg.diagnostics.append("Quote timestamp has no timezone")
        else:
            leg.quote_age_seconds = (now - leg.quote_at).total_seconds()
            leg.freshness = (
                "invalid"
                if leg.quote_age_seconds < -5
                else "stale"
                if leg.quote_age_seconds > 30
                else "fresh"
            )
    if not valid_quote:
        leg.freshness = "invalid" if leg.bid is not None and leg.ask is not None else "unknown"
    if leg.quote_at is None:
        leg.diagnostics.append("Quote time unknown; retrieval time does not establish freshness")
    if leg.freshness != "fresh":
        leg.diagnostics.append(f"Quote freshness: {leg.freshness}")
    if leg.spread_fraction is not None and leg.spread_fraction > 0.10:
        leg.diagnostics.append("Spread exceeds 10% of midpoint (research diagnostic)")
    if not leg.bid_size or not leg.ask_size:
        leg.diagnostics.append("Displayed two-sided size missing or zero")
    if leg.open_interest is None:
        leg.diagnostics.append("Open interest unknown")
    elif leg.open_interest < 100:
        leg.diagnostics.append("Open interest below 100 (research diagnostic)")
    if not leg.open_interest_date:
        leg.diagnostics.append("Open-interest date unknown")
    elif leg.open_interest_date > today or (today - leg.open_interest_date).days > 4:
        leg.diagnostics.append("Open-interest date is future or old; daily, not live, evidence")
    if leg.iv is not None and leg.iv > 0:
        leg.expiry_move = spot * leg.iv * math.sqrt(max(0, (leg.expiration - today).days) / 365)
    else:
        leg.diagnostics.append("IV/expiry move unavailable")
    return leg


def compare_horizons(
    symbol: str,
    spot: float | None,
    rows: list[dict],
    now: datetime,
    source: str,
    underlying_at: datetime | None = None,
    errors: dict[str, str] | None = None,
) -> HorizonComparison:
    today = now.astimezone(ZoneInfo("America/New_York")).date()
    buckets = []
    for lower, upper, target in ((2, 7, 7), (8, 21, 14)):
        label = f"{lower}–{upper} DTE"
        bucket = HorizonBucket(label=label, min_dte=lower, max_dte=upper, target_dte=target)
        if errors and label in errors:
            bucket.reason = errors[label]
            buckets.append(bucket)
            continue
        if spot is None or not math.isfinite(spot) or spot <= 0:
            bucket.reason = "Underlying price unavailable"
            buckets.append(bucket)
            continue
        candidates = [
            r
            for r in rows
            if isinstance(r.get("expiration"), date)
            and lower <= (r["expiration"] - today).days <= upper
            and r.get("side") in ("call", "put")
            and finite(r.get("strike")) is not None
            and float(r["strike"]) > 0
        ]
        expirations = sorted(
            {r["expiration"] for r in candidates if r["side"] == "call"}
            & {r["expiration"] for r in candidates if r["side"] == "put"}
        )
        if not expirations:
            buckets.append(bucket)
            continue
        expiry = min(expirations, key=lambda d: (abs((d - today).days - target), d))
        candidates = [r for r in candidates if r["expiration"] == expiry]
        strikes = {float(r["strike"]) for r in candidates if r["side"] == "call"} & {
            float(r["strike"]) for r in candidates if r["side"] == "put"
        }
        bucket.expiration, bucket.dte = expiry, (expiry - today).days
        if not strikes:
            bucket.reason = "Reference expiry has no shared call/put strike"
            buckets.append(bucket)
            continue
        strike = min(strikes, key=lambda value: (abs(value - spot), value))
        selected = [r for r in candidates if float(r["strike"]) == strike]
        # Stable metadata selection, never choose by liquidity or a nicer quote.
        call = min((r for r in selected if r["side"] == "call"), key=lambda r: r["symbol"])
        put = min((r for r in selected if r["side"] == "put"), key=lambda r: r["symbol"])
        bucket.strike, bucket.status, bucket.reason = (
            strike,
            "available",
            "Shared near-ATM research pair",
        )
        bucket.call, bucket.put = (
            reference_leg(call, spot, now, today),
            reference_leg(put, spot, now, today),
        )
        bucket.evidence = [
            f"Common expiry nearest {target} DTE; shared strike nearest spot; "
            "earlier/lower tie-breaks",
            "Same-session hold intent does not imply holding until expiry",
            "Shorter expiry: less time buffer; inspect gamma and theta exposure"
            if lower == 2
            else "Longer expiry: more time buffer; inspect premium, vega and IV exposure",
            "Greeks and quotes are snapshots, not guarantees; contract volume may be unknown",
            "Expiry IV move is a magnitude reference, not a same-session target",
        ]
        buckets.append(bucket)
    return HorizonComparison(
        symbol=symbol,
        underlying_price=spot,
        underlying_at=underlying_at,
        generated_at=now,
        source=source,
        buckets=buckets,
    )
