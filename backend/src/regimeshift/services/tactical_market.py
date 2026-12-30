"""Public index histories and one shared daily basket request per research board."""

import csv
import math
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from functools import lru_cache
from io import StringIO

import httpx

from regimeshift.domain.mtf_scanner import aggregate
from regimeshift.domain.opportunities import Session
from regimeshift.domain.tactical import MEMBERS, MarketInputs, closes, regime_series
from regimeshift.services.opportunity_data import AlpacaResearchData, ResearchDataProvider


def parse_history(text: str) -> dict[date, float]:
    values = {}
    for row in csv.DictReader(StringIO(text.lstrip("\ufeff"))):
        try:
            day = datetime.strptime(row["DATE"], "%m/%d/%Y").date()
            value = float(row["CLOSE"])
        except (KeyError, TypeError, ValueError):
            continue
        if math.isfinite(value) and value > 0:
            values[day] = value
    return values


@lru_cache(maxsize=4)
def index_history(index: str, bucket: int) -> dict[date, float]:
    if index not in ("VIX", "RVX"):
        raise ValueError("Unknown index")
    try:
        # Separate client: never forward broker headers to Cboe.
        response = httpx.get(
            f"https://cdn.cboe.com/api/global/us_indices/daily_prices/{index}_History.csv",
            timeout=4.0,
            follow_redirects=True,
        )
        response.raise_for_status()
        return parse_history(response.text)
    except httpx.HTTPError:
        return {}


def load_market(
    provider: ResearchDataProvider, sessions: list[Session], now: datetime
) -> MarketInputs:
    done = [s for s in sessions if s.close <= now][-72:]
    if not isinstance(provider, AlpacaResearchData) or len(done) < 52:
        return MarketInputs()
    end = done[-1].close
    # Don't treat a still-updating same-day index print as an official close.
    eligible = [s.date for s in done if s.close + timedelta(minutes=20) <= now]
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [
            pool.submit(index_history, symbol, int(time.time() // 300)) for symbol in ("VIX", "RVX")
        ]
        try:
            prices = provider.bars(list(MEMBERS), "1Day", end - timedelta(days=100), end)
        except (ValueError, RuntimeError, httpx.HTTPError, KeyError, TypeError):
            prices = {}
        vix, rvx = [
            {d: data[d] for d in eligible if d in data} for data in (job.result() for job in jobs)
        ]
    basket = {
        name: closes(aggregate(rows, done, "1D", now=now), done) for name, rows in prices.items()
    }
    return MarketInputs(vix, rvx, regime_series([s.date for s in done], basket, vix))
