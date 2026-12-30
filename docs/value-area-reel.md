# Does waiting for a value-area retest help?

The [reel](https://www.instagram.com/reel/DhTYnWhPtBv) was reviewed through a [timestamped Supadata transcript](https://supadata.ai/instagram-transcript). I could check the spoken sequence but not the on-screen examples.

- **00:04–00:30** Compare the location of several consecutive sessions’ value areas. The creator distinguishes rising, falling, balanced and conflicting profiles, then compares overnight value with the prior day.
- **00:35–00:49** Look for sustained trade above or below the prior area after the open, then a test of an important price level.
- **00:53–01:08** Look for signs that one side cannot push through and the other side has taken control. This last claim requires more evidence than OHLCV provides.

## What the replay measures

This is an exploratory test of my own price-based rules, independent of the live indicator. The creator gave no precise thresholds. The terminal currently passes daily candles to its multi-day volume profile. For this study I ran the same [profile estimator](../backend/src/regimeshift/domain/levels.py) separately on each session's five-minute candles. It assigns each bar's entire volume to one typical price in 24 bins and expands around the busiest bin until it covers at least 70% of volume. The lower and upper boundaries are VAL and VAH. This approximation can differ from [TradingView’s volume profile](https://www.tradingview.com/support/solutions/43000502040-volume-profile-indicators-basic-concepts/) or a tick-level study.

Alpaca SIP five-minute split-adjusted bars for MU, NVDA, SPY and QQQ span June 15 through December 23, 2026. The evaluation starts June 23. All times are New York time. Each symbol needs three previous complete 09:30–16:00 sessions and contiguous morning data. Premarket uses 04:00–09:30 as an equity proxy for overnight. Incomplete premarket profiles are unknown.

1. **Acceptance** requires the 09:55 and 10:00 closes to finish above the prior VAH or both below the prior VAL.
2. **First rejection** requires a five-minute bar starting from 10:00 through 10:55 that tests or crosses the boundary and finishes back outside in the accepted direction. The previous close must also be outside. Only the first qualifying retest counts.
3. **Confirmation** requires a later close past the rejection bar's high for an upside setup or low for a downside setup, within three bars. Breaking the opposite extreme first or on the same bar cancels the setup. This is a price proxy. Neither order-flow absorption nor true bid/ask aggressor volume was measured.

Each variant enters at the next five-minute open and measures the direction-adjusted underlying return to the close of the sixth bar, 30 minutes later. A positive return counts as a hit. No stops, commissions, spreads, slippage or option pricing are modeled. These are nested samples with different entry times, so differences cannot establish a causal benefit.

| Rule | Positive / observations | Distinct dates | Mean | Median |
| --- | ---: | ---: | ---: | ---: |
| Acceptance | 188 / 364 | 126 | +0.044% | +0.026% |
| First rejection | 35 / 66 | 51 | +0.119% | +0.034% |
| Confirmation | 15 / 22 | 18 | +0.330% | +0.118% |

| Confirmed setups | Positive / observations | Average 30m return |
| --- | ---: | ---: |
| MU | 5 / 7 | +0.787% |
| NVDA | 5 / 8 | +0.171% |
| SPY | 3 / 3 | +0.080% |
| QQQ | 2 / 4 | +0.037% |

The three largest outcomes accounted for 66% of summed signed returns. Excluding MU leaves 10 positive observations out of 15 and a +0.117% mean. Several symbols move together. The sample has no untouched validation period.

**The strict combination was too sparse.** Requiring all three of VAL, the highest-volume price and VAH to move consecutively in the trade direction for three sessions, plus the entire premarket value area beyond the prior boundary, left 40 acceptance cases. Sixteen were positive, averaging −0.077% across all 40. Five reached first rejection and none met confirmation. The balanced-range idea was not tested. No live entry rule changed.

[Replay script](../scripts/value_area_replay.py) · [Event rows](../.research/value-context/events.csv). Run `backend/.venv/bin/python scripts/value_area_replay.py` from the project root with the local cache, or add `--refresh` to request the historical data again. The bp column uses basis points, with 100 equal to 1%.
