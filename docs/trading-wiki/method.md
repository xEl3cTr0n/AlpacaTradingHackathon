# How to review SPY and QQQ

[Wiki index](README.md) · [December 28 worked example](reviews/2026-12-28.md)

## Run from the repository root

```sh
backend/.venv/bin/python scripts/review_etfs.py
backend/.venv/bin/python scripts/review_etfs.py --sessions 5 --board --save
backend/.venv/bin/python scripts/review_etfs.py --date 2026-12-28 --sessions 5 --board --json
```

The first command prints one completed day. The second creates a dated Markdown record and checks four earlier days for comparison. The third prints structured results for a specific date. Saving refuses to replace an existing note. The script uses local calculations and historical data requests with the project's paper credentials. It has no LLM, scheduler or order calls.

## Price studies v1

The calendar selects full 390-minute sessions at least 16 minutes after the close. Skip holidays and short days. Use adjusted [Alpaca historical bars](https://docs.alpaca.markets/us/reference/stockbars) on the consolidated SIP feed. Require synchronized, valid one-minute bars. Session VWAP is the cumulative sum of minute VWAP times volume divided by cumulative volume.

All times are Pacific. Keep only the first event per rule and direction each day.

- **5m range + VWAP.** From the minute ending 06:36 through 08:30, both ETFs must close above their own first five-minute highs and VWAP, or below their respective lows and VWAP.
- **30m re-entry.** Through 08:30, both previous minute closes must be outside their own first 30-minute ranges on the same side. Both must then close inside. Measure the direction back into the range. This ETF study omits the extra prior-candle break required by the [SPX/NDX note](../spx-entry-desk.md).
- **5m VWAP agreement.** At each five-minute close after 07:00, through 12:45, both must be above or both below session VWAP. At the previous five-minute close they could not already have been in that same state. One ETF may have crossed earlier.

Measure from the next one-minute open through the close of the fifteenth minute. Downside studies reverse the return sign. The worst and best moves use the full window's highs and lows. The timestamp is the earliest decision boundary, with no allowance for feed or reaction lag. Results describe ETF prices before costs. Options returns, stop fills and simultaneous positions are outside this test. Times of daily extremes are descriptive only.

The comparison counts earlier full sessions where the identical rule and direction occurred and both ETFs finished favorably. The target day is excluded. Overlapping windows and correlated ETFs cannot be treated as independent bets. The rules were selected during a retrospective review. No edge is established.

## Optional terminal replay

`--board` runs the existing [board](../../backend/src/regimeshift/services/opportunity_board.py) and [scanner](../../backend/src/regimeshift/domain/mtf_scanner.py) on the target session only. It warms the indicators with the board's 36, 110 and 205 calendar-day lookbacks for minute, quarter-hour and daily histories. Only completed bars enter each replay step. IEX is a partial venue. The replay retains its gaps and never fills them with SIP prices.

Record the 1m, 5m and 15m candidate's original alignment and structural filters, then its first eligible alert time if any. The simulation assumes instant delivery at bar close. It cannot prove that an alert was received or an option could have been filled. The Risk Agent and execution logic are unchanged.
