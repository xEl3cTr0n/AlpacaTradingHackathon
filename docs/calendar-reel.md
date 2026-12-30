# Choose the options structure after specifying the thesis

[Instagram reel Dg-snGXArCL](https://www.instagram.com/reel/Dg-snGXArCL/) reviewed December 24, 2026 using a [Supadata transcript](https://supadata.ai/instagram-transcript). Speech only. The visuals, trade date, fills, specific expirations and strikes could not be verified.

- **00:00–00:34** Decide what you expect the stock or ETF to do and over what horizon. Skipping trades is an option. The stated frequency of sitting out is anecdotal.
- **00:38–01:14** The speaker cites low USO implied volatility rank and percentile and expects oil headline risk to lift volatility over the next few months. The transcript gives no reproducible valuation model.
- **01:14–01:53** The speaker weighs a [long straddle](https://www.optionseducation.org/strategies/all-strategies/long-straddle) against selling nearer options and buying later ones in a call pair and a put pair. With matching strikes within each pair, those legs form a double calendar.
- **01:53–02:17** The strategy names in the transcript conflict. A [calendar](https://www.optionseducation.org/strategies/all-strategies/long-call-calendar-spread-call-horizontal) uses the same strike across maturities. A [diagonal](https://www.fidelity.com/learning-center/investment-products/options/options-strategy-guide/double-diagonal-spread) changes strikes as well. The research below assumes calendars.

## Does low USO implied volatility tend to rise?

[Cboe OVX](https://www.cboe.com/us/indices/dashboard/ovx/) estimates 30-day volatility from USO options. It can differ from the creator's platform. In the [daily history](https://cdn.cboe.com/api/global/us_indices/daily_prices/OVX_History.csv) through December 23, 2026, each trailing 252-close window includes the observation day. Rank measures location in the window's min–max range. Percentile measures the fraction of closes strictly below today's value.

On December 10, OVX was 36.71 with rank 8.98 and percentile 7.54. It rose to 38.04 on December 23. This illustrates the premise without assuming a recording date.

I chose 63 sessions to approximate three months. Take the first day with both metrics below 10, then wait at least 63 sessions before sampling again. Only complete horizons count. From September 2010 through September 2026 there were 24 such observations. OVX rose in 16 with a median change of +1.76 volatility points across all 24, ranging from −5.30 to +106.56. Across all 4,027 eligible rolling dates, 1,810 rose and the median change was −0.98. Those rolling windows overlap. This descriptive comparison lacks an independent control group. The index rolls to maintain 30 days, so its change cannot establish the return on a fixed set of contracts.

## What could execution cost?

An independent illustration uses the professor's local SPXW closing snapshots, unrelated to the USO dates. These are hypothetical one-lot marks in dollars with the [SPX multiplier of 100](https://www.cboe.com/tradable-products/sp-500/spx-options/spx-specifications). Use the nearest expirations to 7 and 35 calendar days, each within two days. For each calendar sell the front and buy the back at the same strike. Choose shared strikes closest to 99% of spot for the put and 101% for the call. Also mark one long 35-day ATM straddle. Hold the original contracts to the following weekday close, including Friday to Monday.

The sample covers 20 valid quote pairs from November 11 to December 22, 2026. Missing pairs were omitted and November 27 failed the two-sided quote check. All 20 calendars opened with positive net theta and vega and negative gamma using the supplied Greeks. The straddles had positive vega and gamma and negative theta.

| Structure | Fill assumption | Positive | Mean P&L | Median P&L |
| --- | --- | ---: | ---: | ---: |
| Double calendar | Midpoint | 10/20 | −$145.50 | +$17.50 |
| Double calendar | Cross each leg | 6/20 | −$494.50 | −$190 |
| Long straddle | Midpoint | 8/20 | +$334 | −$265 |
| Long straddle | Cross each leg | 7/20 | +$60.50 | −$430 |

Crossing buys at the ask and sells at the bid on both entry and exit. That reduced average calendar P&L by $349. Neither assumption represents actual fills. There is no modeling of size, impact, commissions or assignment. The structures have different debits and risks, and a single +$7,050 crossed straddle result materially affected the mean. This one-session illustration cannot validate a multi-month strategy on USO.

## Terminal implications

The existing volatility percentile in `domain/regime.py` uses realized returns. The one-expiry estimate in `domain/options_thesis.py` cannot measure a calendar's term structure. For MU, NVDA, SPY or QQQ, keep each symbol's own fixed-tenor implied volatility history separate. Show unavailable if history is missing. Compare front and back volatility changes independently, net Greeks, event dates and round-trip spread costs. Positive theta assumes other inputs stay unchanged. A sharp spot move or front-month volatility jump can hurt a short-gamma calendar even when longer-dated volatility rises. Keep this analysis separate from directional chart triggers.

## Reproduction

Run `backend/.venv/bin/python scripts/calendar_review.py` from the project root with the Cboe CSV at `.research/calendar-review/ovx.csv` and local SPX and SPXW files in `.research/gex-audit/data` or `.research/gex-daily/source`. The [script](../scripts/calendar_review.py) writes derived episode and structure rows locally under `.research/calendar-review/`. No orders or changes to signal logic.
