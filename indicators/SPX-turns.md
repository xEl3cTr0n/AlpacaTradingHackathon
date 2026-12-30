# SPX gamma and premium research

Run from the repository root with the configured backend environment. The command reads market data directly and writes only local research files. It has no broker order path. The 0DTE experiment does not change the terminal's eligibility rules or risk gate.

```sh
backend/.venv/bin/python scripts/spx_turns.py
backend/.venv/bin/python scripts/spx_turns.py --offline --budget 5000
backend/.venv/bin/python -m pytest -q scripts/test_spx_turns.py
```

The first command refreshes available index history and uncached option minutes. The second replays the local sample. It needs the same chain files. The project environment supplies pandas, NumPy, httpx and the installed regimeshift package. Open `.research/spx-turns/replay.html` directly in a browser. Select a period and rule, then click a ranked case or candle marker. The CSV contains accepted and rejected candidates plus the separate confirmation sample. The JSON includes normalized bars and all reported metrics. Keep these local data files private.

**Chart use.** The generated `.research/spx-turns/spx_gamma.pine` contains dated levels and calculates price sweeps on standard SPX five-minute bars. Triangles are candidates. They do not imply that a contract passed the premium check. The table displays the prior chain date or an unavailable message. The scanner and the chart use different cash feeds, which can disagree. The Python report is authoritative for the tested rule. Use the generated file, never the unfilled template.

**Refresh.** Follow [the paired chain procedure](../docs/daily-gex-refresh.md) to add each completed SPX/SPXW CSV pair under `.research/gex-daily/source`. Rerun the first command, replace the Pine draft with the regenerated file and update the chart. Historical levels expire at session end. There is no automatic TradingView sync or ongoing monitoring. The command uses a rolling Yahoo Finance history, so a later online run can drop older sessions. Archive the local output before refreshing if a fixed comparison matters. Completed option minutes are cached by date and contract. Copy the existing research directory aside before rebuilding with revised data.

## Data and time

- Index bars come from the project's informational Yahoo Finance ^GSPC adapter. Each complete session has 78 consecutive five-minute regular-session candles. Bar labels are starts, signal times are closes, all Eastern. The current session uses a 16-minute lag and stays outside statistics until 16:20 ET. Market feed availability in real time was not established.
- The study requires paired Level 3 snapshots for the preceding index trading date. It checks identity, duplicate option IDs, reported 16-hour timestamps, numerical validity and proximity to the daily close. SPX must agree within 0.05% and SPXW within 0.5%. The actual snapshot publication time and any data revisions are unknown. The November 13 SPX file differed from the daily reference by 10.99 points, excluding November 16. Missing prior pairs are skipped. The audit folder contributes October 8 and November 9.
- Exposure in dollars per 1% move equals gamma × ordinary open interest × 100 × prior SPX close² × 0.01. Calls count positively and puts negatively. This estimates exposure under an assumed sign convention. Actual dealer inventory is unknown. It differs from the workbook's scaling and maturity window. The sample uses positive IV, OI and gamma for expirations 1–7 calendar days out plus same-day SPXW, excluding same-day AM contracts. The ten largest absolute net strikes within 3% of prior spot define the levels. Net exposure includes the full selected expiry window. T1OpenInterest is excluded because the [vendor](https://historicaloptiondata.com/data-structure-level3/) describes a later update.
- [Alpaca option bars](https://docs.alpaca.markets/us/reference/optionbars) provide one-minute contract trades. Quotes, latency, routing and queue priority are unobserved. The paired price check is a rough consistency screen for asynchronous trades.

## Fixed rule and audit

1. From 10:05 through 14:55 ET, a five-minute candle breaks the prior six-bar high or low and closes back through it. Reject double sweeps. Require a recovery of at least 40% of the candle's range and at most 1.2 times the mean range of the previous six bars. The wick must be within the larger of five points and 0.75 mean ranges of a selected strike.
2. Choose the same-day SPXW call for a low or put for a high, at the nearest five-point strike to the signal close. Both sides must be listed in the prior chain, have at least five contracts in the final minute and have prints two minutes earlier. Require strike + call − put to be within five points of spot. The selected premium must rise over two minutes and outperform the opposite side.
3. The exploratory confirmation variant additionally requires the very next five-minute close to clear the other edge of the signal candle without breaching its wick. Recheck the same pair at that later close. This variant was introduced after reviewing the original results.
4. Exit at a close beyond the original wick, a retracement of 1.5 mean ranges after at least one favorable mean range on closes, or 60 minutes, whichever comes first. The SPX metric uses signal close to exit close. The option simulation takes the first trade of the minute starting one minute after each decision. Add 2% on entry, subtract 2% on exit, round adversely to cents and charge $1 per side. Reject entry above 105% of signal premium rounded up to cents. Missing exit prices receive zero proceeds. The default $5,000 hypothetical premium cap permits at most one contract, with no overlap. These assumptions cannot establish executable fills.
5. For each signal measure distance from the signal close to the directional extreme over three preceding bars, the signal bar and twelve subsequent bars. Capture is the signed SPX move to exit divided by the distance between that extreme and the best favorable price over the next twelve bars. It is a hindsight range benchmark. The extrema can occur out of order. A negative value means an adverse exit. Daily matches count each side once if a corresponding signal closes within five points of the full session extreme. Five points is a tolerance, far wider than an exact tick. Overlapping signals are included in timing metrics.

## December 21 snapshot

22 nonconsecutive sessions from October 9 through December 16, 2026 passed the checks. December 21 was partial. The chronological split is descriptive, with 15 earlier and seven later sessions. The later set showed 1/21 within five points for the combined rule versus 5/57 for price alone. The five combined cases below met both proximity and at least 50% capture criteria. All other outcomes remain in the report.

| Date and close ET | Turn | Miss in points | Capture | Simulated entry |
|---|---|---:|---:|---|
| Nov 10 10:10 | High | 4.70 | 57.31% | Above limit |
| Nov 12 12:55 | High | 3.78 | 74.24% | Above limit |
| Dec 1 14:40 | Low | 4.92 | 55.85% | Filled |
| Dec 2 13:00 | High | 4.91 | 70.92% | Already in position |
| Dec 9 13:40 | High | 4.03 | 67.85% | Filled |

The original simulation lost $6,060 over 35 fills. The confirmation variant gained $2,894 over five fills, with $3,994 from a single winner. The evidence does not support automatic execution.
