# SPX turns with ICT, gamma and option prices

## What changed

The three-minute ICT watch came closest to **local turns** by median price distance in the 14-session comparison. Seven of eight watches fired before the eventual extreme. The only one of these eight that came within five points and one to five minutes after the extreme exceeded the simulated debit limit. No three-minute ICT watch with the three-point gamma filter matched a session high or low within five points. This is an exploratory watchlist tool. There is no order path.

Open `.research/ict-study/replay.html` locally. Choose a rule, period and chart interval. Select individual signals to inspect the candles, source date, premium evidence, outcome and simulated fill. **Hide future** removes subsequent candles and individual outcomes. The summary tables remain visible. All chart times are New York time. The chart displays one-minute candles for consistent comparison.

## Reproduction

Run from the repository root with the [original SPX study](SPX-turns.md) and its local data in place. Preserve the original `.research/spx-turns` folder. The comparison reads the saved report, index files, chain pairs and settled option minutes. A refreshed original changes the sample. Archive both research folders together before changing the source dates.

```sh
backend/.venv/bin/python scripts/spx_ict.py
backend/.venv/bin/python scripts/spx_ict.py --offline
backend/.venv/bin/python -m pytest -q scripts/test_spx_turns.py scripts/test_spx_ict.py
```

The first command obtains missing Yahoo Finance SPX and NDX index history and [Alpaca SPXW trade bars](https://docs.alpaca.markets/us/reference/optionbars) using the existing configuration. Minute history has a limited retrieval window. The offline run reuses the local caches. Results stay under `.research/ict-study`.

- `original.csv` compares the original fills. `original_replay.csv` contains each full-sample filter replay, with newly computed overlap and paper fills.
- `candidates.csv` includes rejected setups. Premium checks are skipped away from gamma levels. Retests have a nonempty setup timestamp.
- `cases.csv` contains eligible signals for each independent variant. A case can appear in multiple variants. Never sum results across variants.
- `summary.csv` includes period splits, unique session matches, entry-minute distance, missing exits and net P&L after removing the largest winner or best day. `study.json` powers the replay.
- `spx_ict.pine` is generated from the existing ICT v2 source and the dated levels. On a standard SPX chart, it marks balanced ICT watches within three points of a prior gamma strike. It disables markers on unsupported charts and days without a chain. It has no SPXW premium or execution feed. Use the Python results to check those gates. Chart provider, history length, holidays and input changes can affect signals. Rebuild after updating the original chain report. No automatic refresh or deployment is configured.

## Original 22-session replay

The saved 35 fills reproduced by time and P&L. The original test used 22 nonconsecutive sessions from Oct 9 through Dec 16, 2026. The Dec 21 partial session was excluded here. Of 59 signals, 12 exceeded the limit and 12 overlapped. Seven wins include one gain of $4,014.

| At the original decision | 7 wins | 28 losses |
|---|---:|---:|
| Median distance from wick to prior gamma strike | 1.05 | 3.74 |
| Median distance from wick to signal close | 4.03 | 7.27 |
| Median mean range of six prior 5m bars | 5.56 | 11.32 |
| Median smaller call or put minute volume | 338 | 152.5 |
| Median two-minute directional change in call–put spread | 1.60 | 3.94 |
| At or after noon ET | 6 | 12 |
| Put setups | 5 | 11 |
| Same-side ICT watch at that close | 2 | 10 |

These are descriptive differences. Lower volatility, lower premium and later trading hours may overlap. The positive gamma sign convention is a proxy for positioning. No dealer inventory was observed.

| Filter on the original rule | Signals | Median miss | Within 5 | Wins / fills | Paper net | Without best fill |
|---|---:|---:|---:|---:|---:|---:|
| Original | 59 | 13.42 | 11 | 7 / 35 | −$6,060 | −$10,074 |
| Wick within 3 of gamma | 34 | 12.10 | 8 | 7 / 21 | −$732 | −$4,746 |
| Noon onward | 35 | 7.10 | 10 | 6 / 18 | +$1,367 | −$2,647 |
| Both minute volumes ≥ 200 | 26 | 6.89 | 5 | 5 / 15 | −$1,294 | −$1,826 |
| Same-side ICT | 14 | 31.66 | 1 | 2 / 12 | −$899 | −$4,913 |
| Same-side ICT and 3-point radius | 7 | 21.26 | 1 | 2 / 6 | +$2,368 | −$1,646 |

The three-point radius was selected after reviewing these winners. The reported splits also overlap prior analysis. These are retrospective comparisons and cannot establish future performance.

## Matched intraday study

Fourteen sessions from Nov 30 through Dec 21, 2026 had matching history, an earlier session for indicator initialization, a prior chain pair and complete minute bars. Nov 27 was a shortened day and was omitted from the minute series. The six earlier and seven later sessions follow the original split date of Dec 8. Dec 21 was rerun with the complete day and is shown separately. The same minutes are aggregated into all six timeframes. This differs from the original provider's native five-minute history.

| Balanced ICT with 3-point gamma radius | Signals | Median miss | Within 5 | Timely | Wins / fills | Paper net | Without best fill |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 min | 6 | 17.30 | 1 | 1 | 1 / 5 | −$1,525 | −$3,815 |
| 2 min | 17 | 10.13 | 2 | 1 | 3 / 11 | −$1,937 | −$2,318 |
| 3 min | 8 | 6.12 | 3 | 1 | 2 / 4 | +$2,124 | −$887 |
| 5 min | 6 | 8.77 | 1 | 1 | 3 / 5 | +$5,268 | +$1,254 |
| 10 min | 0 | — | 0 | 0 | 0 / 0 | — | — |
| 15 min | 1 | 9.27 | 0 | 0 | 1 / 1 | +$157 | — |

The one-minute result includes an unpriced exit charged as a total premium loss. On the same 14 dates, the five-minute sweep with the original gamma radius had 44 signals, a median miss of 11.34 and 11 within five points. The three-minute sweep had 52 signals, a median miss of 8.23 and 13 within five. Tightening ICT improved the median for selected three-minute cases and reduced the number of close matches. Across the tight three-minute signals the 15, 30 and 60-minute median misses were 5.60, 5.60 and 6.12. Two of three low watches and one of five high watches were within five points at 60 minutes.

### Cases worth replaying

- Dec 1, 14:39 ET. The three-minute call watch followed the 14:36 low by three minutes and missed by 2.91 points. The debit limit blocked the simulated fill.
- Dec 9, 13:36 and 13:40 ET. The three-minute put watch preceded the 13:38 high by two minutes. The five-minute watch followed it by two minutes. Both profited from the same reversal. Counting the two as independent wins would overstate the evidence. The original one-minute sweep at 13:39 was the closest signal of the entire matched study, just 1.28 points from the high. Its simulated entry exceeded the debit limit.
- Dec 10, 12:35 ET. The five-minute call wick was only 1.41 points from a node. SPX continued lower and the watch missed by 46.34 points. The simulated loss was $315.
- Dec 21, 11:00 ET. The five-minute put watch missed by 7.75 and gained $1,868 in simulation. On this date the sole three-minute tight signal fired 30 minutes before the low and exceeded the debit limit.

## Timing and costs

The sweep variant uses a prior 30-minute range and the original rejection test. The ICT variant uses the balanced 12-candle sweep, at least 55% rejection, a maximum of 0.85 prior Wilder ATR and at least one of RSI exhaustion or divergence, NDX non-confirmation, or a location factor. Location includes confirmed swing sweeps, prior-day reclaims, order blocks and fair value gaps or inversions. Pivots require five right bars before use. The three-bar watch state and five-bar cooldown carry forward. SPX volume is disabled. The watch is the event, with no requirement for a later structure break. Both requires the two rules on the same close. Retest waits up to five minutes for a one-minute close within a point of the unbroken wick and checks premium at that time. It yielded only three signals, two losing fills and one skipped entry across all intervals.

Eligible decisions close from 10:05 to 14:55 ET with 30 preceding regular-session minutes before the setup bar. Gamma uses the original prior-close concentration proxy and option checks. The exit is evaluated at five-minute increments after each decision until wick failure, a trailing exit or 60 minutes. The first trade of the minute starting one minute after each decision is the premium proxy, subject to 2% adverse adjustment, adverse cent rounding, $1 per side, a 105% entry limit, a $5,000 cap, and one contract at a time. Missing exits get zero proceeds. These are transactions aggregated by minute, without bid/ask, queue or routing evidence.

Miss uses the signal close and the directional extreme from 20 minutes before to 60 minutes after it. Timely means within five points and one to five minutes after the extreme minute began. The entry proxy uses SPX at the start of the simulated fill minute. Session matches compare against the entire day, including times outside the entry window. Capture uses the signed index move to the exit divided by the hindsight distance from the directional extreme to the best subsequent-to-signal price. The extrema may occur in reverse order. These hindsight measures never gate entries. A point is much larger than a single index tick.
