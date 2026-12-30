"""Read-only discovery/calendar/bar adapter. No order methods are exposed."""

import math
import random
import threading
import time
from datetime import UTC, date, datetime, timedelta
from typing import Literal, Protocol
from zoneinfo import ZoneInfo

import httpx

from regimeshift.config import Settings
from regimeshift.domain.models import PricePoint
from regimeshift.domain.opportunities import Session
from regimeshift.domain.scanner import LARGE_CAP_UNIVERSE

NY = ZoneInfo("America/New_York")
ETF_RESERVES = (
    "SPY",
    "QQQ",
    "IWM",
    "DIA",
    "XLK",
    "XLF",
    "XLE",
    "XLV",
    "XLI",
    "XLP",
    "XLY",
    "XLU",
    "XLB",
    "XLRE",
    "XLC",
)


class ResearchDataProvider(Protocol):
    source: str

    def assets(self) -> list[dict]: ...
    def calendar(self, start: date, end: date) -> list[Session]: ...
    def bars(
        self, symbols: list[str], interval: str, start: datetime, end: datetime
    ) -> dict[str, list[PricePoint]]: ...


class AlpacaResearchData:
    source = "Alpaca IEX adjusted bars · partial-market volume"

    def __init__(self, settings: Settings):
        if not settings.alpaca_configured:
            raise ValueError("Research data credentials unavailable")
        headers = {
            "APCA-API-KEY-ID": settings.alpaca_api_key,
            "APCA-API-SECRET-KEY": settings.alpaca_secret_key.get_secret_value(),
        }
        self.data = httpx.Client(
            base_url="https://data.alpaca.markets/v2", headers=headers, timeout=20
        )
        self.paper = httpx.Client(
            base_url="https://paper-api.alpaca.markets/v2", headers=headers, timeout=20
        )
        self.lock, self.last_request = threading.Lock(), 0.0
        self._sessions = {}

    def close(self):
        self.data.close()
        self.paper.close()

    def _get(self, client: httpx.Client, path: str, params: dict):
        for attempt in range(3):
            with self.lock:
                delay = max(0, 0.35 - (time.monotonic() - self.last_request))
                if delay:
                    time.sleep(delay)
                self.last_request = time.monotonic()
            response = client.get(path, params=params)
            if response.status_code in (429, 502, 503) and attempt < 2:
                time.sleep(min(4, 1 + attempt * 2))
                continue
            response.raise_for_status()
            return response.json()
        raise ValueError("Research provider temporarily unavailable")

    def assets(self) -> list[dict]:
        rows = self._get(
            self.paper,
            "/assets",
            {"status": "active", "asset_class": "us_equity", "attributes": "has_options"},
        )
        return [
            {"symbol": r["symbol"], "name": r.get("name", r["symbol"])}
            for r in rows
            if r.get("tradable")
            and r.get("exchange") not in ("OTC", "CRYPTO")
            and "has_options" in r.get("attributes", [])
            and r["symbol"].replace(".", "").isalpha()
            and len(r["symbol"]) <= 10
        ]

    def calendar(self, start: date, end: date) -> list[Session]:
        rows = self._get(self.paper, "/calendar", {"start": str(start), "end": str(end)})
        sessions = [
            Session(
                date=date.fromisoformat(r["date"]),
                open=datetime.fromisoformat(f"{r['date']}T{r['open']}")
                .replace(tzinfo=NY)
                .astimezone(UTC),
                close=datetime.fromisoformat(f"{r['date']}T{r['close']}")
                .replace(tzinfo=NY)
                .astimezone(UTC),
            )
            for r in rows
        ]
        self._sessions = {s.open.date(): s for s in sessions}
        return sessions

    def bars(
        self,
        symbols: list[str],
        interval: str,
        start: datetime,
        end: datetime,
        *,
        feed: Literal["iex", "sip"] = "iex",
    ) -> dict[str, list[PricePoint]]:
        """The board stays on IEX. Offline reviews can explicitly request SIP history."""
        result = {s: [] for s in symbols}
        params = {
            "symbols": ",".join(symbols),
            "timeframe": interval,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "feed": feed,
            "adjustment": "all",
            "limit": 10000,
            "sort": "asc",
        }
        seen = set()
        for _ in range(100):
            page = self._get(self.data, "/stocks/bars", params)
            for symbol, bars in page.get("bars", {}).items():
                if symbol not in result:
                    continue
                for b in bars:
                    stamp = datetime.fromisoformat(b["t"])
                    # The research board only uses regular sessions. Avoid allocating
                    # extended-hours models for historical days covered by the calendar.
                    if interval != "1Day" and stamp.tzinfo is not None:
                        session = self._sessions.get(stamp.date())
                        if session and not session.open <= stamp < session.close:
                            continue
                    result[symbol].append(
                        PricePoint(
                            timestamp=stamp,
                            open=b["o"],
                            high=b["h"],
                            low=b["l"],
                            close=b["c"],
                            volume=b["v"],
                            vwap=b.get("vw"),
                        )
                    )
            token = page.get("next_page_token")
            if not token:
                return result
            if token in seen:
                raise ValueError("Repeated research pagination token")
            seen.add(token)
            params["page_token"] = token
        raise ValueError(
            "Research pagination budget exceeded; no partial tape presented as complete"
        )


class DemoResearchData:
    source = "Synthetic regular-session research demo · not market signals"

    def assets(self) -> list[dict]:
        return [
            {"symbol": s, "name": LARGE_CAP_UNIVERSE.get(s, s)}
            for s in dict.fromkeys((*ETF_RESERVES, *LARGE_CAP_UNIVERSE))
        ]

    def calendar(self, start: date, end: date) -> list[Session]:
        # Synthetic weekday calendar only; real mode uses the exchange calendar.
        sessions = []
        while start <= end:
            if start.weekday() < 5:
                opening = datetime.combine(start, datetime.min.time(), NY).replace(
                    hour=9, minute=30
                )
                sessions.append(
                    Session(
                        date=start,
                        open=opening.astimezone(UTC),
                        close=opening.replace(hour=16, minute=0).astimezone(UTC),
                    )
                )
            start += timedelta(days=1)
        return sessions

    def bars(
        self, symbols: list[str], interval: str, start: datetime, end: datetime
    ) -> dict[str, list[PricePoint]]:
        sessions = self.calendar(start.astimezone(NY).date(), end.astimezone(NY).date())
        minutes = 390 if interval == "1Day" else int(interval.removesuffix("Min"))
        output = {}
        for symbol in symbols:
            points = []
            seed = sum(ord(c) for c in symbol)
            for session in sessions:
                rnd = random.Random(f"research:{symbol}:{session.date}")
                base = 100 + seed % 400 + session.date.toordinal() % 30 * 0.2
                for offset in range(0, 390, minutes):
                    stamp = session.open + timedelta(minutes=offset)
                    if stamp < start or stamp + timedelta(minutes=minutes) > end:
                        continue
                    price = base + math.sin(offset / 40 + seed) * 2 + offset * 0.003
                    points.append(
                        PricePoint(
                            timestamp=stamp,
                            open=price - 0.1,
                            high=price + 0.3,
                            low=price - 0.3,
                            close=price,
                            volume=int(minutes * (3000 + rnd.random() * 2000)),
                        )
                    )
            output[symbol] = points
        return output


def build_research_data(settings: Settings) -> ResearchDataProvider:
    return (
        AlpacaResearchData(settings)
        if settings.market_data_mode.lower() == "alpaca"
        else DemoResearchData()
    )
