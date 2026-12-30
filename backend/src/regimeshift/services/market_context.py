"""On-demand, read-only market context. No backfill of point-in-time availability."""

import math
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time, timedelta
from typing import Literal

import httpx
from pydantic import BaseModel

from regimeshift.config import Settings
from regimeshift.services.opportunity_data import NY, AlpacaResearchData, ResearchDataProvider

TFF_URL = "https://publicreporting.cftc.gov/resource/gpe5-46if.json"
REPORTS = 52


class Position(BaseModel):
    net: int
    change: int
    oi_fraction: float
    percentile: float


class Positioning(BaseModel):
    report_date: date
    previous_report_date: date
    observed_at: datetime
    stale: bool
    leveraged_funds: Position
    asset_managers: Position


class RelativeStrength(BaseModel):
    session: date
    observed_at: datetime
    ratio: float
    change_5: float
    range_position_20: float | None


class MarketContext(BaseModel):
    research_only: Literal[True] = True
    execution_eligible: Literal[False] = False
    positioning: Positioning | None
    relative_strength: RelativeStrength | None


def positioning(rows: list[dict], observed_at: datetime) -> Positioning:
    if len(rows) != REPORTS + 1 or any(r["cftc_contract_market_code"] != "13874A" for r in rows):
        raise ValueError("Incomplete E-mini history")
    dates = [date.fromisoformat(r["report_date_as_yyyy_mm_dd"][:10]) for r in rows]
    age = (observed_at.astimezone(NY).date() - dates[0]).days
    if age < 0 or dates != sorted(set(dates), reverse=True):
        raise ValueError("Invalid report sequence")

    def position(group: str) -> Position:
        net = []
        fractions = []
        for row in rows:
            oi = int(row["open_interest_all"])
            long = int(row[f"{group}_positions_long"])
            short = int(row[f"{group}_positions_short"])
            if oi <= 0 or not (0 <= long <= oi and 0 <= short <= oi):
                raise ValueError("Invalid position")
            net.append(long - short)
            fractions.append(net[-1] / oi)
        return Position(
            net=net[0],
            change=net[0] - net[1],
            oi_fraction=fractions[0],
            percentile=sum(v < fractions[0] for v in fractions[1:]) / REPORTS,
        )

    return Positioning(
        report_date=dates[0],
        previous_report_date=dates[1],
        observed_at=observed_at,
        stale=age > 10,
        leveraged_funds=position("lev_money"),
        asset_managers=position("asset_mgr"),
    )


def _public_report() -> Positioning:
    # Standalone client. Broker credentials and the selected ticker never enter this request.
    response = httpx.get(
        TFF_URL,
        params={
            "cftc_contract_market_code": "13874A",
            "$order": "report_date_as_yyyy_mm_dd DESC",
            "$limit": REPORTS + 1,
            "$select": (
                "cftc_contract_market_code,report_date_as_yyyy_mm_dd,open_interest_all,"
                "lev_money_positions_long,lev_money_positions_short,"
                "asset_mgr_positions_long,asset_mgr_positions_short"
            ),
        },
        timeout=8,
    )
    response.raise_for_status()
    return positioning(response.json(), datetime.now(UTC))


def relative_strength(data: ResearchDataProvider, now: datetime) -> RelativeStrength:
    today = now.astimezone(NY).date()
    sessions = data.calendar(today - timedelta(days=48), today)
    days = sorted({s.date for s in sessions if s.close <= now})[-20:]
    if len(days) < 20 or (today - days[-1]).days > 5:
        raise ValueError("Incomplete or stale calendar")
    start = datetime.combine(days[0], time.min, NY)
    bars = data.bars(["RSP", "SPY"], "1Day", start, now)
    closes = {}
    for symbol in ("RSP", "SPY"):
        values = {}
        for bar in bars[symbol]:
            if bar.timestamp.tzinfo is None:
                raise ValueError("Unknown session")
            day = bar.timestamp.astimezone(NY).date()
            if day not in days:
                continue
            if day in values or bar.close <= 0 or not math.isfinite(bar.close):
                raise ValueError("Invalid or duplicate daily close")
            values[day] = bar.close
        if len(values) != 20:
            raise ValueError("Missing completed session")
        closes[symbol] = values
    ratios = [closes["RSP"][day] / closes["SPY"][day] for day in days]
    low, high = min(ratios), max(ratios)
    return RelativeStrength(
        session=days[-1],
        observed_at=datetime.now(UTC),
        ratio=ratios[-1],
        change_5=ratios[-1] / ratios[-6] - 1,
        range_position_20=(ratios[-1] - low) / (high - low) if high > low else None,
    )


def _strength(settings: Settings) -> RelativeStrength | None:
    if settings.market_data_mode.lower() != "alpaca" or not settings.alpaca_paper:
        return None
    provider = AlpacaResearchData(settings)
    try:
        return relative_strength(provider, datetime.now(UTC))
    finally:
        provider.close()


def get_market_context(settings: Settings) -> MarketContext:
    # Either source can independently be unavailable. No old readings are carried forward.
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = {
            "positioning": pool.submit(_public_report),
            "relative_strength": pool.submit(_strength, settings),
        }
        result = {}
        for key, future in futures.items():
            try:
                result[key] = future.result()
            except (httpx.HTTPError, ValueError, TypeError, KeyError, OverflowError, IndexError):
                result[key] = None
    return MarketContext(**result)
