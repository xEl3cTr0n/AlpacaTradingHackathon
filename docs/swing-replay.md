# Swing research and replay

In Trade, choose a holding period. The terminal starts on 2–5 days and remembers the last selection and separate intraday and swing chart intervals. The chart interval changes the candles shown. Swing decisions always use completed regular-session daily bars. Compare periods shows all four readings. Expand **Daily model** for the [ECON 139 vote breakdown and replay](tactical-model.md). Type a listed US stock or ETF to inspect a name outside the scanner.

| Holding period | Prior range | Invalidation window | Replay hold |
| --- | ---: | ---: | ---: |
| 2–5 days | 5 sessions | 2 sessions | 3 sessions |
| 1–3 weeks | 15 sessions | 5 sessions | 10 sessions |
| 1–3 months | 63 sessions | 21 sessions | 42 sessions |
| 3–6 months | 126 sessions | 42 sessions | 84 sessions |

A closing price outside the previous range is a breakout. A watch requires a close within the outer quarter of that range and a move in the same direction relative to both lookbacks. Wait means neither condition holds. Gaps or stale bars make the signal unavailable. Invalidation uses the latest local low for bullish setups or high for bearish setups, including the signal session. All thresholds are exploratory. A later intraday move can cross these references before a new daily signal arrives.

## Historical check

Run `backend/.venv/bin/python scripts/replay_swings.py` with the project's paper data credentials. The check uses 16 fixed US stocks and ETFs and adjusted Alpaca IEX prices. It reports 2022–24 and 2025 through December 24, 2026 separately. Signals enter at the next open, skip gaps past invalidation and exit at invalidation or the planned close. An adverse opening gap uses the open. Round-trip friction is 10 basis points. Each symbol and holding period permits one active observation at a time across watch and breakout states. Watch outcomes assume a hypothetical immediate entry, without waiting for confirmation.

| Later sample | Positive breakout outcomes | Mean breakout return | Mean watch return |
| --- | ---: | ---: | ---: |
| 3 sessions | 465 / 1,046 | −0.14% | −0.08% |
| 10 sessions | 106 / 239 | −0.18% | −0.33% |
| 42 sessions | 12 / 23 | +2.95% | +0.36% |

At 42 sessions the median breakout return was +0.14% and MU contributed 37% of summed positive returns. The sample is small, correlated and selected retrospectively. The underlying returns exclude option pricing, borrow fees and portfolio allocation. These observations do not establish a profitable strategy. No signal authorizes an order.

## Research tools

- Swing mode skips market-wide minute downloads on startup. Intraday restores the eight interval scan. The separate legacy scanner is under Review → Diagnostics.
- Expand volatility for current indicative eight-day IV, historical observation dates, 20-return realized volatility and a one-session reference band around the prior close. The band changes with current IV. A move of 100% reaches one estimated standard deviation. The existing spot-based calendar-day levels use different units. The rank requires 252 observed values. No retrospective series is synthesized.
- Intraday session context estimates prior value from complete five-minute bars. Estimated cumulative volume delta signs one-minute volume by candle direction, using prior close then prior direction for ties. A divergence compares consecutive five-minute closes to the change in estimated delta. Partial-market bars cannot establish absorption or true aggressor flow.
- Market context contains dated E-mini positioning and RSP/SPY relative performance. SPX and VIX also offer VIX open interest by expiry. Missing gamma is unavailable. Paper exit checks are read-only. See the worker and account diagnostics separately.
- The optional TradingView swing panel covers the original three periods and uses prior daily data and compares dates to SPY on standard US equity charts up to 1D. The prior daily value can lag the terminal until the next session. Feed, calendar and adjustment differences can change results. Verify the displayed session before comparing.
