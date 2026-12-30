# SPX entry research

Run the following from the project root with the paired prior close files and the original frozen study in place. Supply the prior close date, next session and verified prior SPX cash close. Check the exchange calendar when changing dates. Omit `--replay` to build only the map. The command makes no network requests.

```sh
backend/.venv/bin/python scripts/spx_entry_levels.py 2026-12-22 2026-12-23 7318.07 --replay
```

In `.research/spx-entry`, the dated CSV lists SPXW contracts expiring on the target day within 3% of the prior SPX close. Volume and ordinary OI are the values supplied in the source snapshot. Its timestamp does not establish the OI clearing date. T1OpenInterest is ignored. High OI marks the largest tenth of combined call and put OI by strike, including ties. Compare the same option symbol across snapshots to calculate changes, never across rolled expiries.

Gamma columns use millions of dollars per 1% move. Each leg uses the supplied prior gamma × OI × 100 × spot² × 0.01. Zero IV rows contribute no exposure. Gross adds both legs and net subtracts puts from calls. The separate top-ten column uses the [existing 0–7 day profile](SPX-turns.md). A blank in that column means outside the top ten. These conventions differ from the daily workbook's scaling. The sign is a modeling assumption. Neither dealer positions nor intraday gamma are observed.

The replay starts with the original qualified sweep, gamma and SPXW premium cases. It compares tightening gamma distance to three points, adding proximity to a high-OI level, and requiring both distances to be within three points of the wick. The two nearest strikes can differ. Each rule recomputes overlap and costs. The script requires the original simulated fills to reproduce. The median miss covers signals including skipped entries. See `comparison.csv` and `cases.csv`. This retrospective test excludes the new v3 conditions box.

For paper observation, check whether SPX sweeps and reclaims a mapped level, then breaks the rejection candle in the reversal direction. Record continuation through a level separately. Use only completed candles and record whether v3 blocked the setup. For ES, establish the contemporaneous ES minus SPX basis during overlapping hours. Do not project cash levels directly onto overnight futures.

For options-flow research, record contract, event time, receive time, trade condition, price, size, and the last valid preceding bid and ask with their timestamps. Leave stale, ambiguous and complex prints unclassified. Report the fraction of volume classified. Without synchronized quotes, use unsigned volume and premium change only. Avoid using the ending volume of the same day as a live feature.
