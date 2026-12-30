# Daily model and intraday momentum

Open **Trade → Scanner**. Select a stock or ETF, then expand **Daily model** above the chart. The swing selector includes 3–6 months, which compares the close with the previous 126 sessions and uses a 42-session invalidation window. The chart interval does not change daily inputs.

- **Breakout + model long** keeps bullish closing breakouts with a long condition on that same session. The exit condition is for an existing long. It cannot initiate a put.
- **Momentum aligned** keeps active intraday setups where momentum on the originating interval agrees with the direction. The detail shows that interval’s latest complete reading, or 15 minutes without an active setup. RSI 14 must exceed 50 and the four-bar mean of SMA 6 minus SMA 13 must be positive. For downside momentum both inequalities reverse. A mixed reading is neutral.
- The filters change only the visible list. Trade eligibility, alerts, exits and the paper Risk Agent retain their existing rules. A watch, closed session or failed risk check cannot become actionable through these filters.

## What is reproduced

CVX Model columns AZ–BF award one point for each condition. The displayed score is the mean of five consecutive full daily totals. The five visible yes/no values explain the latest day. They need not sum to the smoothed score.

| Daily test | Calculation |
| --- | --- |
| RSI | Simple rolling 21-change RSI ≥ 50, with flat prices at 50 |
| VCF | HV 63 minus HV 21 > 0 |
| Volatility z-score | Latest index close below its 21-day average, with nonzero sample deviation |
| Fast volatility gap | Five-day mean of index close minus HV 5 > 0 |
| Moving averages | Five-day mean of SMA 5 minus SMA 21 > 0 |

HV uses the sample deviation of simple close-to-close returns × √252 × 100. For the tactical sheet, the terminal substitutes VIX for the spreadsheet’s historical volatility-index column, labeled VXAPL even on the CVX tab. This is an explicit broad-market proxy. The separate ticker-specific indicative IV estimate remains under volatility and is never spliced into these histories.

The MT2 sheets use RVX minus **21**-return HV after warmup, despite the HV-5 header. Column AH uses 21 observations on CVX and 50 on LUNR. Both smoothings and zero crossings are calculated on every symbol. Days and weeks highlight 21, while the two longer views highlight 50. Neither is a required entry filter. A price or index gap never borrows the following day’s value.

The final regime workbook selects the longer calculation when the fast volatility gap is positive, otherwise the shorter one. Longer requires RSI 21 above 50 and positive SMA 12 minus SMA 26 smoothed over 9 sessions. Shorter uses RSI 14 and the 6/13/4 calculation. Each eligible constituent contributes one or zero. The largest 19-session mean vote share wins.

| Regime | Constituents | Sheet condition |
| --- | --- | --- |
| Disinflation | QQEW, NVDA, IWO | Long if score ≥ 1.5 |
| Reflation | XLE, BNO, SIL | Long if score ≥ 1.5 |
| Stagflation | COST, NEM, PEP | Exit long if score ≥ 3.5 |
| Deflation | UUP, VIXY, TLT | Exit long if score ≥ 3.5 |

These are the workbook’s basket labels, not economic forecasts. The live calculation uses COST data, despite a note describing a YXI substitution in the original. At least two consistently available constituents per basket are required over all 19 vote dates. Missing tickers are listed. Ties or inadequate coverage suppress the condition. A new condition requires a different known prior state.

## Data and checks

Daily bars use the existing adjusted Alpaca IEX feed and paper exchange calendar. Each board refresh that needs new daily inputs shares the same basket and two public index histories. Index closes must match the session date and are withheld for at least 20 minutes after the equity close. Unavailable index data leaves the corresponding votes blank. Demo prices do not mix with real index data. Results are available in the existing opportunities and swings endpoints under `tactical`, with intraday `pulse` on the frame. The server has no dependency on any local workbook.

[Cboe VIX FAQ](https://www.cboe.com/tradable_products/vix/faqs) and [Cboe index methodology](https://cdn.cboe.com/resources/indices/governance/Volatility_Index_Methodology_Selected_Broad_Based_Index_Equity_and_ETF_Volatility_Indices.pdf) describe the underlying index expectations. The differences here are in volatility points. They do not measure an individual stock’s option premium or the variance premium studied in [Federal Reserve research](https://www.federalreserve.gov/econres/ifdp/variance-risk-premium-components-and-international-stock-return-predictability.htm).

With the source sheets’ own input columns, the implementation matched the cached CVX tactical scores on 1,803 rows, LUNR 50-session gaps on 916 rows, and CVX 21-session gaps on 2,503 rows after the 72-row warmup check. This checks formula translation, not the live proxy or trading profitability.

## Historical comparison

Run `backend/.venv/bin/python scripts/replay_tactical.py` from the project root with paper market data configured. The fixed universe is the 16 names in `scripts/replay_swings.py` plus CVX and LUNR. The following means are net underlying returns, with counts in parentheses. Each row compares the same baseline sequence of bullish breakouts with usable scores and regimes to its subset meeting the long condition.

| Planned hold | 2022–24 covered | Model long | 2025–Dec 24, 2026 covered | Model long |
| --- | ---: | ---: | ---: | ---: |
| 3 sessions | −0.188% (918) | −0.305% (485) | −0.036% (634) | +0.091% (350) |
| 10 sessions | +0.606% (214) | +0.792% (131) | +0.807% (156) | +1.270% (96) |
| 42 sessions | +6.382% (40) | +5.644% (27) | +7.235% (18) | +8.289% (11) |
| 84 sessions | −6.084% (8) | −3.431% (5) | +22.020% (15) | +24.794% (12) |

The later 10-session median moved from −0.270% to +0.229%. Requiring a positive 50-day gap as well reduced the mean to −0.358% over 50 cases. The baseline replay uses one observation per symbol and horizon at a time, including watches and both directions, then groups the breakout observations. It does not free a slot when the filter would reject an observation. Entry is the next open. Invalidation, adverse gaps and 10 bp round-trip friction follow the [swing replay](swing-replay.md).

For the separate intraday diagnostic, the first eligible raw 15-minute setup per symbol per session entered at the next bar’s open and exited at the second bar’s close. October 1 through December 24, 2026 covered SPY, QQQ, NVDA, MU, CVX and LUNR. The mean after 10 bp was −0.019% across 193 observations and −0.011% across 171 with matching momentum. It does not simulate alert qualification or option fills.

These are retrospective, overlapping market exposures in a selected universe. No portfolio sizing, option spreads, taxes or borrow costs are modeled. Index publication times and revisions are not archived. Samples at the longer holds are especially small. This evidence supports keeping the filters optional.
