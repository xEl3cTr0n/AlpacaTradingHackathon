# GEX and chart audit — October 8, 2026

## Current status

The application retrieves option inputs from Alpaca and calculates a GEX proxy locally. It does not download a finished professor/SpotGamma GEX map, and it does not measure actual dealer inventory. A fresh response timestamp is not evidence that open interest or Greeks are fresh. The local backend was not running during this audit, so these are verified code-path findings, not a claim about a currently connected feed.

The user has selected the professor's calculations and layout as the reference, with workbook repair taking priority. The **hybrid** display is approved: an exact strike inside a shaded range whose endpoints and construction rule are known. Four illustrative previews cover price ranges, exact strikes, time-bounded zones, and a hybrid. They are not market data or trading signals. Time boundaries complement the hybrid; they record when a snapshot became available and when it was superseded, rather than projecting today's context onto older candles.

No trading policy, DTE gate, chart calculation, or production rendering code was changed in this audit. Paper-only execution and the deterministic Risk Agent remain mandatory. The existing 2–7 / 8–21 DTE comparison remains research-only.

## Workbook inspection and repair status

Source: the user-supplied `GEX_NN_Copy.xlsm`. Nine sheets, no worksheet formulas; the calculations live in VBA. Initial inspection read cached cells and extracted VBA statically. The embedded setup instructions were treated as documentation, not permission to run commands. Subsequent native tests ran only in the separately named repair copy, with the user's approval.

Computer control initially found Excel paused in VBA on `Set strikeIndex = CreateObject("Scripting.Dictionary")`. This is a Windows scripting dependency. The same workbook also uses `Scripting.FileSystemObject`, ADO/ACE/Jet in its diagnostic module, and Windows path separators. The paused macro was reset. The initial activation blocker was subsequently resolved by the user; licensed editing and Save became available. No original workbook edits were saved.

Config B4 and B10 refer to external Windows CSV paths. Those CSVs are not embedded in this workbook. The school-profile Drive folder was located and the October 8 SPX/SPXW files were retrieved as local CSVs. SqueezeMetrics source history referenced by B10 has not been retrieved.

The repair is installed and saved in `.research/gex-audit/GEX_NN_Mac_Repair.xlsm`. Native helpers, gamma profile, daily engine, diagnostics, and chart creation remove Windows scripting/ADO dependencies, match CSV headers by name, parse quoted CSV and US/ISO dates, close files on failure, reject missing/ambiguous fields, retain prior results until aggregation succeeds, and restore prior application settings. A sixth, local-only verification module contains fixture and real-data comparisons. Saved VBA was re-extracted and matches the prepared executable code, allowing Excel's case and numeric-literal formatting. Professor wall scoring, GIV, CR(x), and normalization procedures remain unchanged.

A separate repair copy was initially opened with macros disabled. The user approved enabling its macros and running reviewed local tests. Computer use replaced modules only in the repair project. Saving and reopening cleared the earlier object-library error; neither global macro security nor VBA object-model trust was changed. The copy is now a tested and saved daily-data research workbook, with all three generated profile charts on `Oct 8 Research Charts`.

### October 9 configuration saved through Excel

After the user reopened the repair copy, these settings were entered through computer control, saved with Excel's Save button, and independently verified in the saved workbook XML:

| Setting | Saved value |
|---|---|
| `Config!B4` | Local `.research/gex-audit/data/` folder, absolute Mac path with trailing slash |
| `Config!B8:B9` | October 8, 2026 for both dates |
| `Config!F4:F5` | October 8, 2026 for both profile dates |
| `Config!F6:F7` | 6600–8940 |
| `Config!F8` | 10 |

The original window had pending changes, so its close/save prompts were cancelled and the window was hidden instead; no pending changes were discarded and the original file was not overwritten. The repair copy's saved outputs now correspond to the real October 8 files. Read-only comparison confirms all 5,313 historical `Results1` rows and the original `Read Me` values are preserved. `Results` contains the recalculated October 8 daily row. The original history remains separately available in `Results1`.

AppleScript was used only to bring Excel forward and inspect window/menu names. Module replacement and native tests used computer use. Excel's normal folder/file access prompts were granted only for local research fixtures, the local SPX/SPXW CSVs, and the independent comparison CSV. The source Google Sheets were not modified.

### October 9 native test results

- `TestGEXCompatibility`: **10 checks passed in Excel**, including quoted CSV fields, OI/gamma header mapping, US/ISO timestamps, invalid dates, missing gamma, duplicate gamma, and CR/LF header normalization.
- `ConfigureTinyGEXFixture` → `RunGammaProfile` → `VerifyTinyGEXFixture`: **8 checks passed in Excel**, covering spot, five independent expected levels, and call/put GEX totals. Six option rows were processed successfully.
- `TestProfileFixtureMatrix`: **5 comparison cases passed** after establishing a valid baseline. Reordered columns reproduce outputs; missing gamma, duplicate gamma, malformed rows, and no matching date are actually rejected, with prior Gamma/OI/levels retained and application settings restored. The harness checks failed status as well as output retention.
- `TestEngineFixtureMatrix`: **6 cases passed**. Independently calculated tiny daily GEX and directional volumes agree; reordered columns agree; four invalid inputs are rejected while preserving `Results` and restoring settings.
- Real `RunGammaProfile`: **29,968 rows read across two files**. `VerifyOctober8Profile` passed for average spot, all five levels, and GEX/OI/delta at **234 populated buckets**. Stored prices are rounded to cents; stored exposures to whole units. Comparisons allow at most half a stored unit plus 0.000001 numerical tolerance, accounting for VBA/Python half-unit floating-point differences without changing financial arithmetic.
- Real `RunGEXCalculator_Full`: **two files, one distinct trading date completed**. Independent checks of the saved daily row reproduce GEX 618903, VEX 827321, GEX+ 1446224, NCD 187702.9626, NPD −184613.3648, and VGR −157.747915541355. GEX/VEX/GEX+ use the workbook's /1000 output scale. GIV is blank and CR(x) is zero with this one-day input; neither is a validated risk signal.
- `DiagnoseFirstFile` runs natively with named-column indexes and no Windows driver. A reserved `cDate` variable was renamed to fix its compile error.
- `RepairHistoricalCRXReference` runs successfully. Saved chart XML confirms the third series points to `Results1!M1`, `A2:A5314`, and `M2:M5314`; no chart formula contains `#REF!`.
- `GetCharts` generated GEX, OI, and composite charts. Option 0 removed the generated charts only on the research worksheet; option 9 recreated them. Repairs shorten the prompt below Excel's 255-character limit, distinguish numeric zero from Cancel, remove illegal numeric labels before `Case`, color axis titles after creation, and label the average source spot accurately. The saved workbook contains these three charts plus the original historical chart.
- Saved-file verification and saved-VBA extraction **passed**. Computer control intermittently times out when exposing the dense chart sheet; the final chart save was completed through Excel's Save button and verified independently on disk. This is separate from calculation evidence.

Local evidence is in `.research/gex-audit/excel-verification-2026-10-09.json`, `saved-workbook-verification.json`, and `saved-vba-verification.json`. Read-only verification scripts reproduce persisted-output and executable-code comparisons. Daily source files, workbook copies, fixtures, and extracted VBA remain ignored local artifacts. FULL was run only on the repair copy. Multi-day GIV/CR(x), optional SqueezeMetrics/VIX history import, and the application adapter remain unverified or unimplemented.

## October 8 source verification

Sources: [L3 SPX October 8](https://docs.google.com/spreadsheets/d/1TVkzt10_Akl_bJYATA-4lUOxyy0XnMYF1ppzrufcXDA/edit) and [L3 SPXW October 8](https://docs.google.com/spreadsheets/d/1vsOjQowKIrf7bCS6hPMqrzDB-Gsa1YRCkKYu3ZMD2dk/edit), located in the school-profile daily Level 3 folder. Native Sheets values were read in bounded chunks and written locally under ignored `.research/gex-audit/data/`; no cloud source was changed. Trailing empty rows are excluded from CSVs.

| Source | Populated option rows | DataDate | UnderlyingPrice |
|---|---:|---|---:|
| SPX | 9,866 | 10/08/2026 16:00 | 7,765.3599 |
| SPXW | 20,102 | 10/08/2026 16:00 | 7,762.05 |

All 29,968 rows have unique option-symbol/date keys, expected call/put types, parseable dates/numeric calculation fields, nonnegative gamma/OI/IV, and delta magnitude at most one. This verifies structural integrity, not correctness of the vendor's Greeks, historical trading performance, or intraday freshness. The source's timestamp timezone and actual publication time remain unverified. Expirations span 0–1,898 days: the professor's full-file profile is not equivalent to the application's chain capped at 45 DTE.

The retrieved schema places Type at zero-based index 4, OpenInterest at 12, IVMean at 14, Delta at 17, Gamma at 18, and Vega at 20. The original importer assumed Type 5, OI 13, Delta 15, Gamma 16, Vega 18, and also assumed different quote-date/strike indexes. It could read T1OpenInterest as OI and IVAsk as gamma. Matching field names is essential; a successful file-open alone does not validate calculations.

An independent calculation using the professor's original arithmetic, a single quote date, 6,600–8,940 strike limits, and 10-point buckets produces these research results. Native Excel and saved-file comparisons now reproduce the spot and five levels, plus all populated buckets at the workbook's stored precision:

| Value | Expected |
|---|---:|
| Profile rows accepted | 16,105 |
| Average source spot (one valid spot per file/day, as in VBA) | 7,763.70495 |
| Put wall | 7,160 |
| Call wall | 8,560 |
| Key gamma | 7,760 |
| Key delta | 7,000 |
| Hedge wall | 8,000 |
| Call GEX, profile units | 3,838,607,588.703216 |
| Signed put GEX, profile units | −3,374,425,938.728031 |

The independent daily-engine calculation accepts 21,742 rows under its positive-IV/nonexpired rules and produces net GEX 618,902,707.293135 and VEX 827,321,366.500657 before the workbook's /1000 display scaling. It deliberately differs from the bounded profile's universe. One day cannot validate the rolling historical GIV/CR(x) calibration. These expected artifacts are kept locally in ignored `.research/gex-audit/`; no source CSV or copied API response should be committed.

## What the workbook actually calculates

Original workbook's cached source cells before repair:

- `Config!F4:F8`: January 1–February 13, 2026; strike limits 4500–7500; 10-point buckets.
- `Config!F10:F15`: average spot 6920.24; put wall 6520; call wall 7160; key gamma 7000; key delta 6000; hedge wall 7000.
- `Gamma by Strike!A1:H272`: cached strike-bucket GEX and OI values.
- `OI Profile!A1:J272`: cached OI, delta, notional, and cumulative values.
- `Read Me!A59:A80`: units and stated assumptions, including missing dealer directional OI.

The profile module accumulates every matching CSV observation across the selected quote-date window. It does not create a current intraday snapshot. It rounds strikes to the nearest configured bucket. A 10-point bucket centered at 7000 collects strikes from 6995 inclusive to 7005 exclusive, before edge clipping to the configured strike range. That interval is an aggregation bin, not a validated support zone or confidence interval.

Per-contract profile GEX is `gamma × open interest × 100 × spot`, positive for calls and negative for puts. The daily Results engine divides GEX by 1000 when writing its output. Profile and daily sheet values therefore use different displayed scales. A calculation quoted per 1% underlying move would also use different units; values from unlike definitions must not be compared directly.

The README statement that dealers are short all OI conflicts with the call-positive/put-negative sign convention. The executed arithmetic is the basis of this audit. Actual dealer positions are unknown. The workbook's GIV and CR(x) are approximations/calibrations, not exact replicas of the externally referenced SqueezeMetrics methods.

The original CRXs chart included a broken `Results!#REF!` reference and mismatched last rows. Those references are repaired and verified in the repair copy; its historical source data is preserved.

## Confirmed app/workbook mismatch

| Item | Supplied VBA | Current application |
|---|---|---|
| Profile window | Accumulates rows over selected historical quote dates; expirations in those files | Current sampled chain, through 45 DTE, strikes within ±15% of spot |
| Strike grouping | Configurable buckets, currently 10 points | Exact strikes |
| Put wall | Below average spot; put OI > call OI > 0; maximize `(put OI / call OI) × total OI` | Below spot; put GEX > call GEX; maximize `put GEX × put OI / max(call OI,1)` |
| Call wall | Above average spot; call OI > put OI > 0; maximize `(call OI / put OI) × total OI` | Above spot; maximize `total OI × gross GEX`, without the OI-dominance condition |
| Key gamma | Largest absolute net GEX within ±15% | Same scoring concept, different inputs |
| Hedge wall | Largest absolute put GEX within ±15% | Largest gross call + put GEX within ±15% |
| Key delta | Largest absolute net delta within ±15% | Largest absolute net delta over all received rows |
| Directional-bias levels | Not part of the supplied profile level picker | Additional call/put bias scores |

I independently reranked the workbook's saved buckets using its VBA rules and reproduced all five Config levels. Applying the application's scoring to those same cached buckets changes the call wall from **7160 to 7000**. This isolates a scoring mismatch; it is not a current-market comparison. It does not validate raw CSV parsing, upstream Greeks, historical profitability, or every workbook calculation.

Relevant implementation: `backend/src/regimeshift/domain/gamma_profile.py`. Its current description as a port of the supplied scoring is inaccurate for this workbook version.

## Data provenance and freshness

`services/options_data.py` uses Alpaca contract metadata for open interest and chain snapshots for Greeks. It caps contract collection at 3000 and combines expirations. The GEX request does not explicitly record/select its returned feed. The separate contract-horizon research path explicitly requests the indicative feed; that is a different path.

`domain/microstructure.py` computes exposure, labels sufficiently populated results `live`, and stamps calculation time. It drops source OI dates and individual Greek/quote timestamps. Data-quality scoring measures coverage, not quote freshness. Missing volume becomes zero in its strike aggregation, which can be mistaken for an observed zero. Strike IV is overwritten by the last encountered row, while average IV mixes nearby strikes and expirations without horizon weighting. These need explicit provenance and missing-data semantics before stronger claims of current GEX are appropriate.

When the configured provider is unavailable, the application returns an unavailable assessment rather than manufacturing a sample GEX map. Chart context suppresses unavailable microstructure levels.

[Alpaca's option-data documentation](https://docs.alpaca.markets/us/docs/historical-option-data) distinguishes OPRA from indicative data. Indicative quotes are modified and its trades are delayed. A future source badge must disclose the actual feed rather than imply OPRA entitlement from a successful request.

## Chart findings

| Finding | Why it matters | Required correction |
|---|---|---|
| Rectangles are 12-pixel highlights | Their height has no price meaning; they still read as labels/lines | Distinguish exact-strike emphasis from an object with explicit lower/upper price bounds |
| Today's context extends across all history | Earlier candles appear to have levels that were not known then | Current snapshot area by default; historical areas only from stored, timestamped snapshots |
| Labels get pushed away from levels | Position can imply a different price; some overflow and disappear | Short inline text, exact anchors, deliberate priority, accessible detail on selection |
| Exact-price overlaps are grouped, nearby objects are not | Congestion persists near spot | Group overlapping display labels without silently merging the underlying evidence |
| “Session VWAP” is derived from daily bars in chart context | With one bar in the session it approximates that day's typical price | Compute real intraday session VWAP or rename/hide this context value |
| Volume profile uses daily-bar typical prices | It is not a trade-by-trade or session volume profile | Label the approximation and window; build a proper intraday profile separately |
| “Session” IV range is one calendar day; weekly range uses blended IV | Names imply a more specific horizon than inputs establish | Match IV expiry and time basis, disclose anchor, retain actual horizon |
| Kijun/structural calculations use daily bars | A 5m chart can imply 5m indicator context | Identify source timeframe on each study |
| Momentum/RSI overlay has an independent scale | It should not be read against the underlying's dollar axis | Dedicated oscillator lane inside the chart or separate pane; persistent placement control |

Current rendering: `frontend/lib/context-levels-plugin.ts`. Context calculations: `backend/src/regimeshift/services/chart_context.py` and associated domain helpers. Existing display documentation: `docs/chart-display-options.md`.

## Research: what can and cannot inform the design

[This Reddit trade example](https://www.reddit.com/r/Daytrading/comments/1pogna0/how_i_use_gex_to_find_higherprobability_entries/) uses concentration levels as locations of interest and describes refreshing them as conditions change. Its comments acknowledge that dealer direction is inferred from call/put OI, not observed. Its profitability is self-reported and unverified; the narrative's hedging claims should not become automated rules.

[SpotGamma's own profile description](https://support.spotgamma.com/hc/en-us/articles/15413307516819-Gamma-Profile) distinguishes walls, zero gamma, and other modeled references. These names are not interchangeable and vendor methods are not automatically the professor's method.

[SqueezeMetrics' methodology guide](https://squeezemetrics.com/monitor/static/guide.pdf) uses dealer directional open interest and defined exposure units. The workbook does not have that directional input. Neither ordinary OI nor an attractive heatmap resolves that missing information.

Design inference: retain an exact strike as an auditable anchor; display a shaded range only when its endpoints and construction rule are available. A zone can represent a strike bucket or a documented cluster of neighboring concentrations. An ATR-based proximity buffer can be useful as a separate alert region, but should not be labeled measured GEX. A wide “profitable zone” cannot be inferred from forum anecdotes.

## Proposed implementation sequence

1. **Completed:** activate Excel, install native Mac-compatible modules in a separate repair copy, test importer/calculation/error handling, and verify October 8 real-data parity and saved code/output. No global security change or FULL run on the original.
2. **Completed for the available date:** repair historical chart references, preserve history, generate and save all three real-data profile charts. Obtain multiple daily snapshots before testing rolling risk calibration or historical-window parity.
3. Add an explicitly versioned professor-method adapter. Keep current-snapshot and historical-window modes separate. Preserve formulas and units, add bucket bounds, retain coverage and freshness metadata. Update backend tests and frontend types together.
4. Introduce typed chart objects: exact level, bounded price zone, time-bounded zone, and profile bar. Store method, input window, price bounds, effective time, invalidation time, and source evidence. Missing bounds render an exact level, not invented zone geometry.
5. Render fills behind candles; exact anchors above fills; independent timeframe bubbles closest to candles. Keep right-axis price ticks uncluttered. Show nearest material levels by default; detail reveals the full inventory and source data.
6. Keep oscillator placement independent of enable/disable: separate pane, dedicated inside-chart lane, hidden. Persist settings and provide an easy reset.
7. Fix source-timeframe labels, VWAP input period, volume-profile approximation, and IV horizon semantics before presenting them as comparable confirmations.
8. Validate price/time anchoring during zoom, pan, log scale, resize, timeframe changes and symbol switches. Test coincident levels, stale/missing source data, historical replay, and dense signal stacks. Run backend tests, frontend lint/build, and focused rendering tests. Verify all execution boundaries remain unchanged.

Acceptance: a user should identify the relevant exact strike, any genuine price range, source age, and current signal state without reading a pile of price-axis badges. The display must not imply stronger evidence than its inputs provide.

## October 9 application integration

The saved repair workbook is now connected to the read-only SPX chart context through `services/workbook_gex.py`. Save-aware invalidation, professor-score consistency checks, explicit aggregation bounds, and a dated SPX hybrid price map are implemented. The chart primitive no longer invents 12-pixel price bands or backpaints current context across older candles. SPX stock-feed substitution is rejected explicitly; an independent informational Yahoo adapter now supplies actual SPX/NDX/DJI/RUT/VIX candles with delayed/unverified timing, price structure only and no execution signals. Observed stock extended-hours ranges are separate partial evidence; SPX overnight OHLC remains unavailable. This supersedes the earlier "application adapter pending" implementation status above. Detailed operation and boundaries: [Saved workbook bridge](workbook-chart-bridge.md).
