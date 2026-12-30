# Chart display options

Studies → Level labels offers Inside chart (default), Price axis (classic), or
Hidden. Coincident prices share an in-chart label; references outside the
visible price range remain available in the Chart levels disclosure. Inside
chart removes contextual axis badges while preserving ordinary price ticks and
LAST. GEX highlight boxes are optional and mark the exact wall/gamma strike.
Their 12px height is visual padding, not a measured support/resistance range.

Momentum and RSI each offer On chart, Below chart, or Hidden. On chart uses an
independent, hidden oscillator scale in a reserved vertical band; oscillator
values must not be read from the candle price axis. A separate-scale label and
study readout identify the units. Below chart retains its own pane and scale.
Placement changes preserve the visible candle range; preferences persist across
tickers/reloads. Older preferences retain visibility and gain safe placement
defaults. Reset studies also resets placement and level display.

Context levels come from the latest matching, read-only symbol snapshot; they
are not historical per-candle GEX. Failed or mismatched context clears overlays.
No signal calculations, paper-entry gates or managed-exit rules change.

Verified with preference migration/roundtrip and coincident-level tests,
frontend lint/build, and browser placement controls/rendering.

## Saved workbook hybrid integration (October 9)

SPX now has a dated professor-workbook price map with exact anchors inside actual aggregation bins, a near-source-spot view and full-level view. Save `RunGammaProfile` results to refresh it. Canvas fills require explicit price bounds/construction and follow the price scale; unsupported sources remain exact levels. Current context is time bounded from availability rather than drawn over older candles. Actual SPX/NDX/DJI/RUT/VIX candles now use a Yahoo research adapter with delayed/unverified timing; index GEX remains saved-workbook-only for SPX. Cash-index overnight OHLC remains unavailable. Stock overnight evidence uses observed partial IEX extended-hours bars only. See [workflow and execution boundary](workbook-chart-bridge.md).

## Saved layout, density and color controls

The follow-up clarification limits these controls to the recent layout, density
and color choices. **Compact chart** and **Detailed chart** are directly above
the scanner/chart, beside **Display settings**. The selected preset is highlighted;
custom combinations leave both unselected. These buttons update the current
symbol's override when one exists, otherwise shared defaults. Compact changes
chart density, not the chart's dimensions. Open **Trade → Display settings** for
the individual controls.

- Layout: scanner plus chart or chart focus; companion chart on/off with its own
  saved ticker and interval; levels/news side panel on/off; saved scanner width.
  The companion is a separate chart with its own data requests and scale, stacked
  beneath the main chart. Changing its interval does not change the main chart.
- Density: all supplied chart levels, nearest exact anchors above/below current
  price, or hidden; compact/larger/hidden signal bubbles; compact/full/hidden
  level names; expandable/full/hidden indicator readouts. Hiding names keeps
  exact-price lines/zones. Hiding readouts keeps indicator plots. Bubble hiding
  removes their hit targets/autoscale padding without changing event eligibility.
  Nearest is a price-distance display filter, not a GEX-quality or trade ranking.
- Colors: standard green/red or blue/orange for candles, volume, momentum and
  directional markers/bubbles, with corresponding scanner states and readouts.
  Text, direction and marker shapes retain their meaning across palette changes.
- Persistence: shared defaults with optional symbol-specific overrides; a ticker
  inherits shared fields it does not override. Compact/detailed presets affect
  display density only. Reset shared display preserves symbol overrides; “Use
  shared defaults for [ticker]” removes that ticker's override. Existing study
  calculation settings remain in Studies. The display parser accepts no broker,
  order, credential, source-freshness or execution-eligibility fields.

The existing source/freshness displays and paper gates remain active. These
controls do not make missing GEX available, synthesize developing chart events,
implement the pending adaptive-context experiment, or change entry/exit rules.

Verification: 52 frontend tests, lint and production build passed. Browser checks
in an isolated, explicitly opted-in demo instance with paper orders disabled
confirmed reload persistence, per-symbol isolation, independent companion
intervals, panel visibility, reset and narrow-window fit. The display interactions
made zero API mutations. An existing favicon 404 and development font-preload
warnings were observed; neither was a display-control failure. No test/demo
configuration was saved to the normal app environment.

Discoverability follow-up: verified the visible Compact/Detailed buttons on
localhost:3000, including preset switching, reload persistence and a 360px
viewport. All 52 frontend tests, lint, type checking and an isolated production
build passed; the normal development server remained running.
