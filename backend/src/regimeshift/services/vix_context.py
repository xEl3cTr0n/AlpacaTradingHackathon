"""Dated VIX option open interest, independent of the cash-index chart and order logic."""

from collections import Counter
from datetime import date, datetime, timedelta
from math import isfinite
from typing import Literal

from pydantic import BaseModel

from regimeshift.config import Settings
from regimeshift.domain.scanner_diagnostics import NEW_YORK


class OiPeak(BaseModel):
    strike: float
    contracts: int


class VixExpiry(BaseModel):
    expiration: date
    listed: int
    dated: int
    call: OiPeak | None
    put: OiPeak | None


class VixContext(BaseModel):
    oi_date: date | None
    expirations: list[VixExpiry]
    gamma_status: Literal["unavailable"] = "unavailable"
    reason: str = "Alpaca contract records provide no Greeks. OI alone cannot establish GEX."
    research_only: Literal[True] = True


def _peak(strikes: Counter[float]) -> OiPeak | None:
    if not strikes:
        return None
    strike = min(strikes, key=lambda k: (-strikes[k], k))
    return OiPeak(strike=strike, contracts=strikes[strike]) if strikes[strike] else None


def summarize_vix(contracts, today: date) -> VixContext:
    """Use one OI observation date across expirations. Never backfill missing strikes."""
    dates = []
    valid = []
    listed: Counter[date] = Counter()
    symbols = set()
    for contract in contracts:
        if (
            contract.underlying_symbol != "VIX"
            or contract.root_symbol not in {"VIX", "VIXW"}
            or contract.symbol in symbols
            or not today <= contract.expiration_date <= today + timedelta(days=45)
        ):
            raise ValueError("Unexpected VIX contract scope")
        symbols.add(contract.symbol)
        listed[contract.expiration_date] += 1
        observed = contract.open_interest_date
        if not observed or observed > today or contract.open_interest is None:
            continue
        oi = int(contract.open_interest)
        side = getattr(contract.type, "value", contract.type)
        strike = float(contract.strike_price)
        if oi < 0 or side not in {"call", "put"} or not isfinite(strike) or strike <= 0:
            continue
        dates.append(observed)
        valid.append((observed, contract.expiration_date, side, strike, oi))
    latest = max(dates, default=None)
    results = []
    for expiry, count in sorted(listed.items()):
        sides = {"call": Counter(), "put": Counter()}
        matched = 0
        for observed, exp, side, strike, oi in valid:
            if observed == latest and exp == expiry:
                sides[side][strike] += oi
                matched += 1
        results.append(
            VixExpiry(
                expiration=expiry,
                listed=count,
                dated=matched,
                call=_peak(sides["call"]),
                put=_peak(sides["put"]),
            )
        )
    return VixContext(oi_date=latest, expirations=results)


def get_vix_context(settings: Settings) -> VixContext:
    from alpaca.trading.client import TradingClient
    from alpaca.trading.requests import GetOptionContractsRequest

    if (
        settings.market_data_mode != "alpaca"
        or not settings.alpaca_paper
        or not settings.alpaca_configured
    ):
        raise ValueError("Paper data unavailable")
    today = datetime.now(NEW_YORK).date()
    client = TradingClient(
        settings.alpaca_api_key, settings.alpaca_secret_key.get_secret_value(), paper=True
    )
    page = client.get_option_contracts(
        GetOptionContractsRequest(
            underlying_symbols=["VIX"],
            expiration_date_gte=today,
            expiration_date_lte=today + timedelta(days=45),
            limit=1000,
        )
    )
    if page.next_page_token:
        raise ValueError("VIX contract page incomplete")
    return summarize_vix(page.option_contracts or [], today)
