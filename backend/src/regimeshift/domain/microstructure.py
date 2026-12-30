from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from regimeshift.domain.gamma_profile import calculate_gamma_profile_levels
from regimeshift.domain.models import (
    GammaRegime,
    OptionsMicrostructureAssessment,
)


def unavailable_microstructure(
    symbol: str, source: str, reason: str
) -> OptionsMicrostructureAssessment:
    return OptionsMicrostructureAssessment(
        underlying_symbol=symbol,
        as_of=datetime.now(UTC),
        source=source,
        status="unavailable",
        contract_count=0,
        net_gex=0,
        gross_gex=0,
        gamma_regime=GammaRegime.UNAVAILABLE,
        data_quality=0,
        rationale=reason,
        evidence=[reason, "Microstructure abstains; missing data is never synthesized."],
    )


def assess_microstructure(
    symbol: str,
    spot: float,
    contracts: list[dict[str, Any]],
    *,
    source: str,
) -> OptionsMicrostructureAssessment:
    """Compute auditable near-term GEX metrics from a joined option chain.

    GEX follows Nguyen's paper convention: +calls, -puts, gamma * OI * 100 * spot.
    It is a positioning proxy, not observed dealer inventory.
    """
    usable = [
        item
        for item in contracts
        if item.get("gamma") is not None
        and item.get("open_interest") is not None
        and float(item.get("open_interest") or 0) > 0
    ]
    if len(usable) < 20:
        return unavailable_microstructure(
            symbol,
            source,
            f"Only {len(usable)} contracts had both Greeks and open interest; 20 required.",
        )

    # Snapshot quotes and dated OI are independent observations. Neither is
    # evidence of when the vendor calculated gamma or observed the underlying.
    calculated_at = datetime.now(UTC)
    session_date = calculated_at.astimezone(ZoneInfo("America/New_York")).date()
    quotes = [
        stamp.astimezone(UTC)
        for item in usable
        if isinstance(stamp := item.get("quote_at"), datetime) and stamp.utcoffset() is not None
    ]
    oi_dates = [d for item in usable if type(d := item.get("open_interest_date")) is date]
    expiries = [d for item in usable if type(d := item.get("expiration")) is date]
    stale = any(
        stamp > calculated_at or calculated_at - stamp > timedelta(seconds=30) for stamp in quotes
    ) or any(d > session_date or (session_date - d).days > 4 for d in oi_dates)
    status = "stale" if stale else "unverified"
    volume_complete = all(item.get("volume") is not None for item in usable)
    net_gex = gross_gex = total_gamma_oi = atm_gamma_oi = 0.0
    call_delta_volume = put_delta_volume = total_volume = 0.0
    put_vega_volume = total_vega_volume = 0.0
    profile: dict[float, dict[str, Any]] = {}

    for item in usable:
        option_type = str(item["option_type"]).lower()
        strike = float(item["strike"])
        gamma = max(0.0, float(item["gamma"]))
        oi = int(float(item.get("open_interest") or 0))
        volume = int(max(0.0, float(item.get("volume") or 0)))
        delta = abs(float(item.get("delta") or 0))
        vega = abs(float(item.get("vega") or 0))
        iv = (
            float(item["implied_volatility"])
            if item.get("implied_volatility") is not None
            else None
        )
        unsigned = gamma * oi * 100 * spot
        signed = unsigned if option_type == "call" else -unsigned
        row = profile.setdefault(
            strike,
            {
                "call_gex": 0.0,
                "put_gex": 0.0,
                "call_oi": 0,
                "put_oi": 0,
                "call_volume": None,
                "put_volume": None,
                "missing_volume": set(),
                "call_iv": None,
                "put_iv": None,
            },
        )
        if item.get("volume") is None:
            row["missing_volume"].add(option_type)
        volume_key = f"{option_type}_volume"
        row[volume_key] = (
            None if option_type in row["missing_volume"] else (row[volume_key] or 0) + volume
        )
        if option_type == "call":
            row["call_gex"] += signed
            row["call_oi"] += oi
            if iv is not None:
                row["call_iv"] = iv
            call_delta_volume += delta * volume
        else:
            row["put_gex"] += signed
            row["put_oi"] += oi
            if iv is not None:
                row["put_iv"] = iv
            put_delta_volume += delta * volume
            put_vega_volume += vega * volume
        net_gex += signed
        gross_gex += unsigned
        total_volume += volume
        total_vega_volume += vega * volume
        total_gamma_oi += gamma * oi
        if 0.98 <= strike / spot <= 1.02:
            atm_gamma_oi += gamma * oi

    gmc = atm_gamma_oi / total_gamma_oi if total_gamma_oi else None
    nope = (
        (call_delta_volume - put_delta_volume) / total_volume
        if volume_complete and total_volume
        else None
    )
    pvi = put_vega_volume / total_vega_volume if volume_complete and total_vega_volume else None
    levels = calculate_gamma_profile_levels(usable, spot)
    call_wall = levels.call_wall
    put_wall = levels.put_wall
    normalized = net_gex / gross_gex if gross_gex else 0.0
    if normalized >= 0.08:
        gamma_regime = GammaRegime.STABILIZING
    elif normalized <= -0.08:
        gamma_regime = GammaRegime.AMPLIFYING
    else:
        gamma_regime = GammaRegime.MIXED

    atm_ivs = [
        float(item["implied_volatility"])
        for item in usable
        if item.get("implied_volatility") and 0.97 <= float(item["strike"]) / spot <= 1.03
    ]
    average_iv = sum(atm_ivs) / len(atm_ivs) if atm_ivs else None

    completeness = len(usable) / max(1, len(contracts))
    breadth = min(1.0, len(usable) / 100)
    data_quality = min(1.0, 0.65 * completeness + 0.35 * breadth)
    gmc_text = f"{gmc:.0%}" if gmc is not None else "unavailable"
    rationale = (
        f"Research only ({status} inputs). Near-term {symbol} gamma is {gamma_regime.value}. "
        f"{gmc_text} of gamma-OI sits within ±2% of spot."
    )
    return OptionsMicrostructureAssessment(
        underlying_symbol=symbol,
        as_of=calculated_at,
        source=source,
        status=status,
        oldest_quote_at=min(quotes, default=None),
        newest_quote_at=max(quotes, default=None),
        quote_count=len(quotes),
        oldest_oi_date=min(oi_dates, default=None),
        newest_oi_date=max(oi_dates, default=None),
        oi_date_count=len(oi_dates),
        first_expiration=min(expiries, default=None),
        last_expiration=max(expiries, default=None),
        sampled_contracts=len(contracts),
        contract_count=len(usable),
        net_gex=round(net_gex, 2),
        gross_gex=round(gross_gex, 2),
        gamma_concentration=round(gmc, 4) if gmc is not None else None,
        nope_options=round(nope, 4) if nope is not None else None,
        put_vega_intensity=round(pvi, 4) if pvi is not None else None,
        call_wall=call_wall,
        put_wall=put_wall,
        call_directional_bias=levels.call_directional_bias,
        put_directional_bias=levels.put_directional_bias,
        key_gamma_strike=levels.key_gamma_strike,
        key_delta_strike=levels.key_delta_strike,
        hedge_wall=levels.hedge_wall,
        gamma_regime=gamma_regime,
        average_iv=round(average_iv, 4) if average_iv is not None else None,
        data_quality=round(data_quality, 3),
        gex_by_strike=[
            {
                "strike": strike,
                "call_gex": round(row["call_gex"], 2),
                "put_gex": round(row["put_gex"], 2),
                "net_gex": round(row["call_gex"] + row["put_gex"], 2),
                "call_oi": row["call_oi"],
                "put_oi": row["put_oi"],
                "total_oi": row["call_oi"] + row["put_oi"],
                "call_volume": row["call_volume"],
                "put_volume": row["put_volume"],
                "total_volume": row["call_volume"] + row["put_volume"]
                if row["call_volume"] is not None and row["put_volume"] is not None
                else None,
                "call_iv": round(row["call_iv"], 4) if row["call_iv"] is not None else None,
                "put_iv": round(row["put_iv"], 4) if row["put_iv"] is not None else None,
                "average_iv": round((row["call_iv"] + row["put_iv"]) / 2, 4)
                if row["call_iv"] is not None and row["put_iv"] is not None
                else (
                    round(row["call_iv"], 4)
                    if row["call_iv"] is not None
                    else (round(row["put_iv"], 4) if row["put_iv"] is not None else None)
                ),
            }
            for strike, row in sorted(profile.items())
        ],
        rationale=rationale,
        evidence=[
            f"Research only · {status}. Quote times {len(quotes)}/{len(usable)}, "
            f"OI dates {len(oi_dates)}/{len(usable)}. Greek calculation time unverified.",
            f"Net GEX {net_gex:,.0f}; gross GEX {gross_gex:,.0f}",
            f"Call wall {call_wall or 0:g}; put wall {put_wall or 0:g}",
            (
                f"Key gamma {levels.key_gamma_strike or 0:g}; "
                f"key delta {levels.key_delta_strike or 0:g}; "
                f"hedge wall {levels.hedge_wall or 0:g}"
            ),
            f"NOPE-options {nope:+.3f}" if nope is not None else "NOPE-options unavailable",
            (
                f"Put vega intensity {pvi:.0%}"
                if pvi is not None
                else "Put vega intensity unavailable"
            ),
            "GEX sign assumes dealers long calls and short puts; it is a transparent proxy.",
        ],
    )
