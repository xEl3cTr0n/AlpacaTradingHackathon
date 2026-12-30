# RegimeShift ICT Reversals v3

Use standard time candles on a futures contract or the underlying for an option. The chart symbol supplies the prices, tick size, ATR and timestamps. A low watch on NVDA concerns the stock. The option can move differently with implied volatility, time decay and spreads. There is no options pricing, GEX, order routing or position sizing in this study.

## Stocks and ETFs

Use the same layout across stocks and ETFs. The combined edition adds dated options levels only for SPX itself. A symbol change recalculates the ICT triggers and market conditions from the chart's own candles. On one-minute charts, Auto uses the tight tick cap. For less restrictive ATR-based filtering, select Balanced.

The optional lower-right RSP/SPY panel compares the equal-weight and cap-weight S&P 500 funds on standard intraday USD stock and ETF charts. It shows the peer selected for ICT, the ratio's date, its position between the lowest and highest of 20 completed daily ratios and its five-session change. The chart uses the prior completed daily reading relative to the displayed session. Check the printed date, especially before the next session opens. The ratio uses price closes, so fund distributions can affect it. Hide it under Market conditions. The panel changes no entry or risk rules.

## Market conditions

The top-right box reads the last closed candle. It is independent of ICT. Light red shading shows past blocked bars on supported intraday charts. Raw ICT marks, alerts and the timing audit still include blocked setups. Use **No trade begins** and **No trade ends** for state changes. A block ending may lead to caution.

- **NO TRADE** flags repeated chop, a range shock and its cooldown, a flat range, or compressed range together with thin volume. It also covers unsupported charts, insufficient range data and times outside the optional New York session if enabled.
- **CAUTION** flags low efficiency, quiet range or thin volume alone.
- **CLEAR** means no condition tripped. It offers no trade direction. These are adjustable research thresholds without validated profitability. The script has no calendar, spread or order book feed.

Efficiency divides absolute 12-bar displacement by total absolute close-to-close travel. At 22% or less, three or more crossings of the 10 EMA in 12 bars indicate chop. Zero travel also counts. Range compares mean true range over five bars with the preceding 20. Volume compares three bars with the preceding 20. Defaults flag ratios below 0.60 and 0.50 respectively. A dash means unavailable. Index volume is deliberately excluded from this filter. A shock starts at 2.5 times the prior 14-bar ATR and blocks one additional bar by default. Ratios use adjacent periods, without time-of-day adjustment.

If the box is missing, choose **Move tables to chart** in the Pine Tiles menu. Use **Show no-trade box** and **Shade no-trade bars** independently.

## Support, resistance and colors

Under **Structure and liquidity**, toggle **Nearest support and resistance**. Teal S and violet R show the nearest surviving confirmed lows and highs. The defaults require five bars on each side, keep 160 bars of confirmations and show levels within six ATR. A close through a level retires it. A thicker line and ×2 or higher count how many same-side pivots sit within 0.2 ATR. A missing side means no qualifying level. Lines show the current map and are separate from the dated SPX options levels.

Amber in the box means CAUTION. Red in the box or background means NO TRADE. An orange horizontal line marks invalidation. An orange LS marks a bearish liquidity sweep. A coral triangle marks a high watch and DN marks a confirmed break. Dotted red SPX strike lines show a negative signed GEX proxy. The direction of the next candle is uncertain.

## Reading the chart

- A teal triangle below a candle marks a low watch. A coral triangle above marks a high watch. The watch is known only at that close. The triangle sits beside the candle for visibility. Measure timing from the **close**, never from the triangle or wick.
- The blue level is the other end of the watch candle. UP requires a later close above its high. DN requires a later close below its low. The amber wick is the invalidation level.
- A strict breach of the wick, a gap in intraday bar timestamps, or three bars without confirmation ends the watch. A breach takes precedence over a confirming close. A close on the third bar can still confirm. There is one pending setup at a time, no new watch on a resolution bar and five quiet bars after a same-side watch.
- The lower-left panel shows the most recent state and the active prices. Once resolved, it displays the age and contributing factors. Data Window exposes watch and confirmation direction (+1 low/up, −1 high/down), factor count and close distance in ticks. Only closed candles generate events.
- FVG, inverse FVG and order blocks share a four-box display budget. The chart keeps the closest zones within four ATR of the last close, skipping overlapping zones and those separated by 0.15 ATR or less (minimum one tick). Visible history is capped at 100 bars. Labels default off. Display filtering leaves all tracked zones available for touch, flip and invalidation logic.

For a fresh installation, paste [the Pine source](ict_confluence.pine) into a blank TradingView indicator and choose **Add to chart**. For an existing copy, open its source, replace it and select **Update on chart**. Keep this file as a backup if the account cannot save another standalone script. For notifications, choose **Low watch**, **High watch**, **Up confirmed**, **Down confirmed** or **Watch cancelled** and **Once Per Bar Close**. Existing alerts need to be recreated to pick up new code or inputs. Check market data delays on both instruments.

## How a watch qualifies

The candle must take out the low or high of the previous 12 bars by at least one chart tick and close strictly back inside that boundary. A bar taking both sides is excluded. The close must be within 0.85 of the previous bar's ATR(14) from the new extreme. The optional New York filter gates new watches by opening time (default window 09:30–11:00). It is off by default. Pending setups can resolve outside that window.

| Mode | Required recovery from the wick | Extra limit at the watch close |
| --- | --- | --- |
| Tight | At least 25% of the candle range | 4 ticks, or 12 for NQ / MNQ |
| Balanced | At least 55% | ATR limit only |

Auto selects Tight for one-minute or faster intraday time charts and Balanced for slower charts. Both caps are configurable. With a one-tick sweep, a strict reclaim on tick-aligned prices needs at least two ticks of recovery. A cap of one tick will suppress those watches. The cap bounds distance to the current wick only. Price can make another extreme later.

Default watches require at least one of four supporting factors. Increase the minimum to demand more evidence. The effect on performance is untested.

| Factor | Low watch | High watch |
| --- | --- | --- |
| RSI | Previous RSI(14) ≤35 or current RSI above RSI at the prior low | Previous RSI ≥65 or current RSI below RSI at the prior high |
| VOL | Volume ≥1.2 times the preceding 20-bar mean | Same |
| PEER | Peer stays above its prior 12-bar low | Peer stays below its prior 12-bar high |
| ICT | Bullish swing sweep, active zone touch, bullish inversion or intraday prior-day low reclaim | Bearish equivalents at highs |

The peer uses matching chart sessions where supported. ES/MES use NQ1!, NQ/MNQ use ES1!, SPY and SPX use QQQ. NDX, QQQ, and other USD stocks and funds use SPY. Other markets use the manual fallback (NDX by default). Disable auto-pairing to set another positively correlated comparison. PEER requires the current and previous 12 peer bars to be present. Missing data scores zero. The panel reports bar availability, which cannot detect a delayed feed or guarantee synchronized updates. Volume is feed-specific and the comparison is a rolling mean without time-of-day adjustment.

## Context and legacy alerts

Turn on extra layers in settings. Hiding a layer keeps its calculations active.

- **BOS / CHoCH** uses a close through a previously unbroken pivot confirmed with five bars on either side. The first and continuation breaks are BOS. The first opposite break is CHoCH. A sweep wicks through an unbroken pivot and closes back across it, once per pivot.
- **SMT** labels compare peer highs or lows at consecutive chart pivot times. The label appears on the confirmation bar. The faster PEER factor uses rolling extremes independently.
- **FVG / iFVG** uses a three-bar wick gap of at least 0.1 current ATR. A close through the far edge flips the zone once. Another invalidation removes it. **OB** uses the full range of the last opposing candle within 12 bars before a structure break. A close through the far edge removes it. Boxes start on detection or inversion. Only the newest 30 active zones are tracked by default. Touches exclude creation and invalidation bars. Deleted boxes disappear from history, so use bar replay to reconstruct past context.
- Prior-day levels use the previous completed daily candle. The midpoint uses the latest confirmed swing high and low. The original confluence alerts still use trend, recent sweep, recent pivot SMT, valid current zone touch and recent break. A threshold crossing (default 3/5) can count trend and break together. This comparison uses v2's corrected sweep handling, peer selection and always-active zones.

## Timing audit

The panel grades closed signals only after six more chart bars. The calculations read the signal from six bars ago. Future outcomes never affect historical markers or alerts. The default reference is the lowest low for bullish signals or highest high for bearish signals from three bars before the signal through six bars after it, inclusive. The pre-window follows the confirmation setting. The audit counts chart bars across gaps, so this can span sessions.

- **Score**, **Watch** and **Confirm** are separate samples. Score excludes simultaneous opposite crossings and uses the same warm-up and session eligibility as watches. Confirm is measured from the confirmation close.
- **N** counts matured observations. **Avg ticks** measures mean absolute distance from signal close to reference extreme. **≤4t** reports the percentage within the selected tolerance, independent of the watch cap.
- **Held** measures whether the directional extreme from the pre-window through the signal survived the next six bars without a strict breach. **1 ATR** counts a favorable move of one pre-signal ATR from the signal close before that breach, within six bars. A same-bar tie counts as failure. This boundary can be farther away for a late signal, so the rows have different risk distances. Neither percentage is a trading win rate.

### TradingView check on December 21, 2026

The final Pine v6 source compiled and ran on the loaded one-minute histories below with Auto and default inputs. Each pair shows Score / Watch. These are historical chart calculations during development. Samples overlap, cover different amounts of history and update as charts load. No holdout, order fills or option contracts were tested.

| Chart | Observations | Mean distance in ticks | Within 4 ticks | 1 ATR before breach |
| --- | ---: | ---: | ---: | ---: |
| ES1! | 498 / 136 | 19.6 / 10.9 | 5.2% / 30.9% | 44.8% / 31.6% |
| NQ1! | 503 / 33 | 112.1 / 38.2 | 0.2% / 0.0% | 45.7% / 24.2% |
| NVDA | 881 / 69 | 37.6 / 22.8 | 3.0% / 15.9% | 45.1% / 20.3% |

The watches reduced average distance on these samples while showing less follow-through. ES displayed a ten-minute delay and NQ was also marked delayed. Continuous contracts can include roll effects. Evaluate on the specific contract, feed and session you use before treating these alerts as confirmation.

See TradingView's [repainting guide](https://www.tradingview.com/pine-script-docs/concepts/repainting/) and [alert documentation](https://www.tradingview.com/pine-script-docs/concepts/alerts/), and the Options Industry Council's [option pricing overview](https://www.optionseducation.org/optionsoverview/options-pricing).


## Optional swing panel

Enable **Swing panel · days, weeks and months** in the risk settings. The 5D, 15D and 63D rows show prior daily range lookbacks. Hover for the level and invalidation. See [swing rules and timing](../docs/swing-replay.md). The panel is informational and independent of the intraday alerts.
