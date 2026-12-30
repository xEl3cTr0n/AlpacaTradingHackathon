# SPX entry research

Open Trade in the terminal and search for SPX. The Entry research card sits below the chart. Expand the ten strikes to inspect the estimates. The JSON view is at `/api/v1/research/spx-entry`. It has no broker actions. All times below are New York time.

## Read the two signals separately

* The terminal starts with 3-minute bars. During the 10:05–14:55 window it looks for a sweep of the previous 12 complete bars, a close back inside with a 55% rejection and a wick within three points of a selected strike. WATCH requires a clear risk filter and an aligned NDX series that did not make the same extreme. BREAK requires a later completed 5-minute close past the trigger, evaluated on the 3-minute clock. A breached wick cancels it. The watch lasts up to three additional bars. The 15-minute direction is the change over three completed 5-minute bars. WAIT means there is no qualifying sweep. NO TRADE includes missing data, caution, chop and shocks.
* TradingView retains ICT Reversals v3 and the original 5-minute gamma candidates. Use a standard SPX 3- or 5-minute chart for the options panel. ICT + gamma requires a later ICT confirmation on the chart timeframe, a watched wick within three points of a mapped strike and clear conditions. Legacy markers can still appear during a block. The combined alert conditions are available to select, with no alert subscriptions created. TradingView and the terminal use different confirmation rules and clocks. The current chart feed reports a 10-minute delay. Pine processes the most recent 1,200 bars to stay within the plan limit.
* The options model uses calls minus puts in millions of dollars per 1% move. The prior map selects the ten largest absolute 0–7 day exposure strikes within 3% of the prior SPX close. High OI means top decile by combined OI among nearby strikes for that afternoon's SPXW expiry. Model gamma reprices just that expiry at the cash price with prior IV and OI, zero rates and dividends, and a 16:00 expiry. Use regular full sessions only. These assumptions can be particularly inaccurate near expiry and on early closes. This differs from the professor's workbook normalization.
* The terminal reads five aligned, completed minutes of same-strike near-ATM SPXW call and put trades at least 16 minutes behind the request time. It compares successive two-minute changes in call minus put price. Last-minute volume below five on either leg or a strike plus spread more than five points from cash makes the sample unreliable. These trades cannot identify aggressors, dealer holdings or order routing. They never trigger an entry. Yahoo cash data is informational and can lag.

## One-minute opening range observation

In Trade → SPX → Entry research, **Failed breakout** means SPX and NDX both closed above their respective 09:30–10:00 highs, then closed back inside those ranges and below their respective previous one-minute lows on the same minute. **Failed breakdown** reverses the test at the range lows. The price check uses completed cash bars during 10:05–14:55. It needs no strike, gamma profile or option prints. The API exposes it separately as `range_failure`. It cannot change WATCH, BREAK, the risk gate or orders.

The card shows the event's minute **end**. A refresh may arrive later. It drops the note after five minutes, on a break of the two-bar SPX extreme, on a gap, or when the latest common minute is at least two minutes old. The desk polls while visible. It does not send a push alert.

### December 28, 2026 replay

At 10:18 both indexes had made a new high over the prior twelve 3-minute candles, so the earlier SPX rejection lacked NDX divergence. At 10:32 SPX closed at 7,403.71 below its opening high of 7,404.06. NDX closed at 27,814.45 below 27,815.52. Both also broke their previous one-minute lows. The SPX retest peaked at 7,405.67, below the 7,408.61 swing high. The three-minute filter showed Caution and the December 28 gamma profile was unavailable. The new note appeared in replay with NO TRADE intact.

The 7,405 same-day put opened the following minute at $9.50 and last traded at $18.10 in the minute ending 11:10. That endpoint was chosen from the screenshot. Actual fills, delivery latency and an exit rule were not established. A one-minute delay changes the entry reference to $11.00. The separate delayed options calculation would first have access to the 10:32 sample at 10:48.

For a comparison, replaying 21 earlier complete SPX/NDX sessions from November 23 through December 23 produced six occurrences. From the following minute's open, SPX moved in the indicated direction in three cases after 15 minutes and two after 30 minutes. Only one earlier case was a failed breakout, and SPX rose 13.35 points over the next 15 minutes. This is a small descriptive check of index direction, with no options profitability claim.

## Refresh the local data

Use the paired closing files described in [Daily GEX refresh](daily-gex-refresh.md). Supply the verified source session, the following full trading session with a PM expiry, and the official source close. This example rebuilds the December 23, 2026 map from the December 22 close.

```sh
backend/.venv/bin/python scripts/build_spx_desk.py --day 2026-12-22 2026-12-23 7318.07
```

The builder uses local CSVs and writes private dated JSON and `.research/spx-entry/combined.pine`. Run without arguments to regenerate Pine from the latest 25 cached profiles. The optional `--history` flag rebuilds historical profiles from the local turns report. Update the existing chart script in Pine Editor with the generated file and save the layout. Pine cannot read the local folder directly. The terminal loads a matching daily file on refresh. Missing days disable the dated options layer.

## Ideas from the reel

[Original reel](https://www.instagram.com/reel/DhN6hA-gl45) reviewed through a [public transcript](https://supadata.ai/instagram-transcript). The creator describes selling near-the-money volatility on calm afternoons, comparing directional and neutral premium sales after opening-range breaks, and testing month-end volatility purchases. The transcript also warns of outlier dependence, fees and changing results over time. There were no complete execution rules or independently verifiable returns.

The range label uses two closes outside the first 30 minutes or, when neither direction qualifies, a high-to-low range of at most 0.5% of price after 13:00. These thresholds are project assumptions. The labels are descriptive. No premium selling, month-end automation or performance claim was added. Test any proposed rules with time-ordered holdouts, realistic bid/ask costs, max losses, early closes and a check that results survive removing the largest days.
