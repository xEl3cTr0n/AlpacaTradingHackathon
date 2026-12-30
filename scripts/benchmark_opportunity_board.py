"""Offline board replay. Run with backend/.venv/bin/python scripts/benchmark_opportunity_board.py."""

import argparse
import hashlib
from datetime import UTC, datetime, timedelta
from statistics import median
from time import perf_counter
from unittest.mock import patch

from regimeshift.domain.opportunities import OpportunityBoard
from regimeshift.services import opportunity_board as board
from regimeshift.services.opportunity_data import DemoResearchData


class Replay(DemoResearchData):
    def __init__(self, count):
        self.count = count

    def bars(self, symbols, interval, start, end):
        data = super().bars(symbols, interval, start, end)
        if interval == "1Min":
            # An unusually strong close exercises creation, replay and expiry of events.
            for points in data.values():
                for point in points[-10:]:
                    if point.timestamp == datetime(2026, 3, 10, 18, 58, tzinfo=UTC):
                        point.high = point.close = point.close + 6
                        point.volume = 50000
        return data

    def assets(self):
        return [
            {"symbol": f"TEST{i}", "name": f"Example {i}"} for i in range(self.count)
        ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbols", type=int, default=5, choices=range(1, 101))
    parser.add_argument("--updates", type=int, default=5)
    args = parser.parse_args()
    if args.updates < 1:
        parser.error("At least one update is required")
    at = datetime(2026, 3, 10, 18, 57, tzinfo=UTC)
    provider = Replay(args.symbols)
    state = board.BoardState(
        provider,
        OpportunityBoard(generated_at=at, evaluated_at=at, source=provider.source),
    )
    times = []
    events = set()
    digest = hashlib.sha256()
    with patch.object(board, "datetime") as clock:
        for step in range(args.updates + 1):
            clock.now.return_value = at + timedelta(minutes=step)
            start = perf_counter()
            board.refresh(state)
            times.append(perf_counter() - start)
            if (
                state.snapshot.status != "ready"
                or state.snapshot.warmed_count != args.symbols
            ):
                raise RuntimeError("Incomplete refresh")
            events.update(
                e.id for item in state.snapshot.opportunities for e in item.events
            )
            digest.update(state.snapshot.model_dump_json().encode())
    print(
        f"{args.symbols} symbols, {args.updates} updates, cold {times[0]:.4f}s, "
        f"median update {median(times[1:]):.4f}s, {len(events)} events, snapshot digest {digest.hexdigest()}"
    )


if __name__ == "__main__":
    main()
