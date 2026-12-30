"""Explicit offline-hours or live IEX benchmark. Uses only calendar, assets and bars."""

import time
from datetime import UTC, datetime
from statistics import median
from unittest.mock import patch

from regimeshift.config import Settings
from regimeshift.services import opportunity_board as board
from regimeshift.services.opportunity_data import AlpacaResearchData


def main():
    settings = Settings()
    if not settings.alpaca_paper:
        raise SystemExit("Use paper configuration")
    provider = AlpacaResearchData(settings)
    now = datetime.now(UTC)
    state = board.BoardState(
        provider,
        board.OpportunityBoard(
            generated_at=now, evaluated_at=now, source=provider.source
        ),
    )
    original_select = board.select_universe
    original_publish = board.publish
    times = []

    def select(assets, daily, now):
        normal = original_select(assets, daily, now)
        print("Normal selection", len(normal), "from", len(assets), flush=True)
        # Relax only the dollar-volume minimum in this standalone process.
        return original_select(assets, daily, now, min_dollar_volume=0)

    def publish(*args, **kwargs):
        original_publish(*args, **kwargs)
        print(
            f"{time.monotonic() - start:.2f}s · {state.snapshot.warmed_count} warmed · "
            f"{state.snapshot.unavailable_count} unavailable",
            flush=True,
        )

    try:
        with (
            patch.object(board, "select_universe", select),
            patch.object(board, "publish", publish),
        ):
            for step in range(6):
                start = state.last_demand = time.monotonic()
                board.refresh(state)
                times.append(time.monotonic() - start)
                if (
                    state.snapshot.status != "ready"
                    or state.snapshot.warmed_count != 100
                ):
                    raise SystemExit(f"Incomplete board: {state.snapshot.status}")
                if not step:
                    print(
                        "IEX dollar volume minimum",
                        round(state.selected[-1][1]),
                        flush=True,
                    )
                    print(
                        "Latest minute",
                        max(v[-1].timestamp for v in state.minutes.values()),
                        flush=True,
                    )
                    print(
                        "Universe",
                        ",".join(a["symbol"] for a, _ in state.selected),
                        flush=True,
                    )
        print("Cold", times[0], "median warm", median(times[1:]), "updates", times[1:])
    finally:
        provider.close()


if __name__ == "__main__":
    main()
