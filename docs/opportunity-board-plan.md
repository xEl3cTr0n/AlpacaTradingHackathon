# Automatic scanner tiles and independent candle bubbles

Approved design and implementation notes, October 4, 2026. This document replaces
the earlier combined 1m/5m/15m marker proposal. The research board, horizon
comparison and individual chart bubbles are now implemented.

Current release focus: the scanner dashboard exposes signals and cross-timeframe
alignment; the chart mirrors those events with compact labels. Additional
indicator/signal confirmation layers will be designed in a later release.
Playlist coverage, study identification and the follow-on plan are recorded in
[momox-research-notes.md](momox-research-notes.md).

Signal semantics and per-interval research criteria are now specified in
[scanner-timeframe-criteria.md](scanner-timeframe-criteria.md). That document
supersedes the initial preview's use of directional trend arrows as signal
activity: CALL/PUT requires a local confirmed setup; a ready timeframe can be
OFF with supportive or opposing background context. True active conflicts remain
visible. Numeric thresholds are proposed research hypotheses, not video-derived
proprietary formulas or validated execution rules.

## Operator workflow and layout

### October 20 intake completion and immediate priorities

Follow-up implementation: the user clarified that “make them toggleable” means
the recent layout, density and color choices. Trade → Display now stores shared
defaults and optional per-symbol overrides for scanner/chart focus, companion
visibility/symbol/independent interval, the levels/news side panel, scanner
width, chart-level/bubble/label/readout density and standard/blue-orange colors.
Compact/detailed display presets and reset actions are included. Source and
execution policy are not display preferences. See
[display control behavior](chart-display-options.md#saved-layout-density-and-color-controls)
for the implemented scope and verification.

All 100 questions are recorded in [the progress tracker](gex-chart-questionnaire-progress.md).
Later explicit revisions supersede earlier choices: 38 uses the hybrid snapshot
rule; 66 and 86 are switchable; 88 defers new calculation-change history in favor
of current source updates; 94 starts adaptive reference emphasis and then adds
a fixed-context comparison. Display preferences never restore stale evidence or
alter execution eligibility.

The first workspace is the dense scanner beside one chart with a toggleable
companion. Reduce contract-finding/inspection clicks, clean repeated chart
labels, and implement the selected hybrid zones and configurable study/marker
controls. Measure chart checks first, alongside decision time and missed valid
setups. Palette alternatives and per-symbol overrides are presentation choices.

Source provenance and reliable paper exits take priority. The October 20 audit
found and locally repaired a concrete exit-verification bug: missing broker
ratio fields blocked spreads despite completed, matching leg/parent fills.
The repair validates that evidence instead of guessing ratios. No thresholds or
DTE rules changed and no order was submitted. Live worker uptake/fills remain
unverified. Standalone long calls/puts still need an explicit managed-exit
implementation, and the existing GEX assessment's `live` label does not establish
quote/OI freshness. Details and verification are in
[the trust audit](terminal-trust-audit-2026-10-20.md).

### October 10 layout direction: dense scanner panel

The user's thinkorswim screenshot and questionnaire answers replace the initial
small-tile capacity assumption below. This is a proposed layout revision, not
an assertion that the current UI has already changed.

- Make the desktop scanner a resizable, scrollable watchlist-style panel with
  compact rows and sticky headers. Visible row count follows panel height and
  density; do not restrict the normal view to 3, 6 or 12 large cards. Keep actual
  scanned coverage distinct from how many rows fit on screen.
- Keep a CALL/PUT bubble in each row. Show ticker, per-timeframe states for all
  eight supported intervals, trigger age and visible data/liquidity status.
  Price/change and additional studies can be optional columns. Full explanations
  appear on row selection or focus, rather than repeating every value in every
  row. Preserve keyboard access, stable selection and readable compact text.
- Separate confirmed setups and developing/approaching candidates into
  collapsible groups. A premarket candidate needs an explicit session label and
  must be revalidated at the regular-session open; enabling this is future work,
  not current backend behavior.
- Pair the scanner with a primary chart and an optional second chart, as in the
  reference. Offer both replacing the primary chart and opening/pinning a second
  chart. The selected stock's own levels are the default. Allow an optional
  companion chart to retain SPY/SPX context on demand. On small screens, stack
  panels and preserve the selected symbol rather than shrinking eight columns
  into unreadable cells.
- The screenshot's squeeze YES cells are indicator activity, not inherently
  CALL/PUT direction or entry permission. Use distinct developing, CALL, PUT,
  OFF and unavailable states. Preserve genuine opposing evidence; inactivity is
  not disagreement. Decide notification conflict semantics separately; this UI
  preference must not silently change existing risk/alert rules.
- Keep the approved hybrid GEX zones/strike anchors, compact independent candle
  bubbles and on/off-chart study controls. Remove repeated right-edge labels
  first. Group details on selection, and preserve the exact original anchors.
- Target a few seconds of human inspection by precomputing and exposing setup
  validity, proximity/invalidation, actual quote age/spread/size and risk/exit
  evidence. Report feed/compute/render latency separately. Hardware improvements
  cannot make an expired quote fresh or a weak contract liquid.

### Questions 11–15: clean terminal and profile comparisons

- Offer single, dual and multi-chart layouts with a resizable scanner. Keep each
  chart toolbar concise: ticker, interval, studies, source/freshness and comparison
  controls. Pin companion charts so a new scanner selection changes only the
  active target chart. Layout changes and chart selection are research/navigation
  actions, not orders or ticket-leg selection.
- For an individual stock, show its own levels first. A comparison toggle can
  open SPY, SPX or another chosen companion. Do not require a permanent index
  summary or automatically occupy extra chart panes. Constituency alone is not
  evidence of a stable correlation or identical moves; any future relative-
  strength/correlation reading needs measured, dated evidence.
- Give each pane independent symbol, interval, studies, GEX source and price
  scale. Time/cursor linking can be enabled for comparison. Preserve separate
  source freshness and session boundaries when linking stock, ETF and cash-index
  charts. Never transfer SPX walls to NVDA's scale or invent index volume.
- Load current GEX by default with explicit snapshot date/age. A historical
  comparison toggle offers the professor's historical-window profile alongside
  it. Eventually choose a final default after evaluating methods; no final method
  choice is inferred from these answers.
- Show nearest-expiry exposure separately from combined-expiry exposure, with
  the exact expiration scope inspectable. Both are research context. Maintain
  the current executable contract gates and the research-only 2–7/8–21 DTE split.
- Use a primary GEX method in the ordinary view, a comparison toggle for alternate
  methods, and optional consensus zones. Primary method selection and consensus
  rules remain to be defined. Agreement must disclose its contributing methods,
  snapshot/expiry scopes and price-bound construction; two labels near one
  another do not establish a validated consensus. Preserve original anchors and
  show unavailable/dated evidence rather than silently merging incompatible views.
- Share symbol/history caches across visible panes, prioritize the active pane,
  and bound background requests. Verify actual multi-chart performance at the
  intended row density before claiming a few-second workflow on any hardware.

Research and paper execution remain separate. Prioritize buying single-leg calls
and puts in the product workflow; shares are a later phase. Audit the reported
profit-exit issue before claiming it is fixed. Session/volatility-dependent hold
limits require explicit criteria; the final half hour is a separate user-identified
lotto context, not permission to bypass the current entry/exit DTE gates.

### Questions 16–20: coverage, exposure and source budget

- Keep symbols with sparse option coverage visible in the scanner and explicitly
  mark “GEX unavailable.” Do not invent a profile or treat unavailable GEX as
  confirmation for a GEX-dependent setup.
- Default to net GEX under the selected method's disclosed sign assumptions.
  Offer separate call/put exposure and gross concentration as alternate views.
  Selecting a level opens an expandable breakdown of contributing expirations,
  preserving the profile's actual snapshot and expiration scope.
- Give the 2–7 DTE and 8–21 DTE research buckets separate GEX context when
  sufficient chain evidence exists. Keep partial/unavailable coverage explicit;
  these contextual views do not alter paper-entry or managed-exit DTE gates.
- Test existing connections first, then use free or already included sources
  only. Paid replacement feeds are outside the current approved scope. Show
  missing or delayed coverage honestly if the available sources cannot satisfy
  the desired freshness; do not silently substitute a stale actionable profile.

### October 11 addition to answer 19: layered GEX context

This extends the research display plan; it does not assert that these additional
profiles or a validated Gamma Flip calculation are already implemented.

| View | Proposed expiration scope | Presentation |
| --- | --- | --- |
| Main combined profile | Eligible, unexpired contracts from 0 through 30 calendar DTE, inclusive | Default light hybrid zones and exact-strike anchors; expiration scope and coverage remain visible |
| Tactical component | 0DTE and 1DTE, each separately inspectable | Compact optional overlay/sidebar or profile component; no added execution eligibility |
| Structural comparison | 7–14 DTE and identified monthly expirations | Optional comparison views; exact dates and any scope beyond the main 30-day window disclosed |
| Existing horizon research | 2–7 DTE and 8–21 DTE | Keep the original two research buckets and their separate GEX context available |

- Chart candle interval, expiration scope and intended holding time are three
  independent choices. A daily candle does not itself provide rapid intraday
  confirmations. Preserve all supported scanner/chart intervals; do not infer a
  daily-only scanner or a changed execution horizon from the added text.
- Keep overlays as subsets/comparisons rather than adding them back into the
  aggregate. A contract is counted once per profile. Disclose that 7–14 DTE
  overlaps the two existing research buckets and may overlap monthly expirations.
  Separate nearest-expiry access remains available when no 0DTE contracts exist.
- Determine DTE from the exchange-local session date and actual contract metadata;
  disclose the convention. Reject expired/already-settled contracts from current
  context, including same-date AM-settled index series. Monthly expiration means
  an identified contract series/date, not any contract near 30 DTE. Exact monthly
  selection remains an open implementation decision; do not mislabel a weekly.
- Preserve source timestamps, OI dates/unknown freshness, method/sign assumptions,
  missing Greeks, pagination completeness and quote/liquidity evidence per layer.
  Same-day expiry may be unavailable for a stock. Dated professor files cannot
  supply live intraday positioning or be relabeled as today's tactical context.
- Show overlap as an inspectable concentration relationship, with contributing
  strikes, expirations and source dates. It is not automatically a high-probability
  entry or a guaranteed support/resistance level. Alignment tolerance remains
  open; questions 22–26 define the zone/strength presentation below.
- A proposed Gamma Flip needs net exposure recomputed across hypothetical spot
  prices under a documented pricing/positioning model. A sign change between two
  strike bars is not enough. Preserve model assumptions, input age, tested price
  range and any multiple crossings; return unavailable when no crossing or
  adequate inputs exist. Do not call an OI sign proxy observed dealer inventory.
  Negative modeled gamma concerns movement amplification, not necessarily a
  sell-off. Entry rules require independent price/quote/risk evidence and separate
  historical evaluation; no automatic Gamma Flip entries are authorized here.
- Preserve the paper system's original setup, invalidation and holding constraints;
  a new structural view does not turn a failed intraday position into an approved
  swing. No new holding limits or exit behavior are implemented by this plan.
- For future implementation, verify bucket boundaries, missing same-day expiries,
  monthly-series selection, settled contracts, overlap without double counting,
  partial/stale evidence and modeled zero crossings in backend tests. Verify
  profile toggles, scope/freshness labels and unchanged execution eligibility in
  frontend tests, followed by repository checks. These are acceptance criteria,
  not claims of tests run for this documentation update.

Evidence reviewed October 11: [OIC's gamma explanation](https://www.optionseducation.org/advancedconcepts/gamma)
supports higher near-expiry at-the-money gamma and positive gamma for long calls
and long puts; exposure sign depends on the position, not just option type.
[Cboe's May 2025 SPX analysis](https://www.cboe.com/insights/posts/0-dt-es-decoded-positioning-trends-and-market-impact)
found balanced 0DTE activity with small net market-maker hedging exposure in its
studied sample, so volume/concentration alone does not establish dominating flows.
[SpotGamma describes Gamma Flip](https://support.spotgamma.com/hc/en-us/articles/15413261162387-Gamma-Flip)
as estimated dealer positioning. These sources support the distinction between
model context and an entry signal; they do not validate this system's profitability
or an optimal 30-day aggregation window.

### Questions 22–26: concentration zones and exposure strength

- Construct proposed price zones from clusters of neighboring exposure
  concentrations and retain original strike anchors. The numerical concentration
  threshold, maximum gap, sign compatibility and exact boundary calculation need
  a documented method before implementation. Do not arbitrarily widen rectangles
  to fill empty chart space or imply that every intervening strike contributes.
- Selecting a zone offers an expandable original-strike contribution breakdown,
  alongside the already requested expiration breakdown. Preserve inspectable
  source, scope and method details without always labeling every strike on-chart.
- Offer a separate optional adjustable alert-proximity buffer. Visually distinguish
  its bounds from the calculated zone and expose its configuration. Distance units
  and default size remain undecided. Changing this research alert buffer must not
  change zone construction, eligibility, entry sizing or managed exits.
- Exact-strike anchors retain a constant thin screen-space stroke through zoom
  changes. The zone's upper/lower prices remain fixed in data coordinates and
  scale with the price axis; line thickness is not an extra price tolerance.
- Encode stronger exposure with both longer horizontal profile bars and increased
  zone opacity, bounded to retain candle readability. Exposure magnitude and sign
  remain distinguishable. Disclose normalization and units so independently
  normalized tactical/structural views do not imply directly comparable size.
  Numerical opacity limits and cross-profile scaling remain implementation choices
  requiring visual review, rather than implied probabilities or confidence scores.

This is a design-plan update. Frontend verification of zoom, selected strike
details, independent buffer controls and readable magnitude encoding belongs to
the eventual implementation; no UI or execution behavior changes in this update.

### Questions 27–31: uncluttered zones and current-profile placement

- When neighboring zones overlap, display the strongest zone and retain the
  other zones in selected details. This is visual prioritization, not deletion of
  their source contributions or conflicting evidence. Define a reproducible
  strength measure, common normalization and tie-break before implementation;
  do not compare independently normalized profiles as if their size were equal.
- Use light fills with clear upper/lower edges. Exposure strength still affects
  bar length and bounded opacity, per question 26; keep candles and thin anchors
  readable. The exact palette and opacity limits require visual review.
- Keep the main original-strike anchor visible; reveal additional contributing
  strikes on selection. Document the main-anchor selection rule. Do not substitute
  a cluster midpoint or weighted average and present it as an observed strike.
- On selection, show lower/upper bounds, main anchor and a short construction-
  method explanation together. Expand strike and expiration breakdowns for
  detail. These are selected-zone details, not permanent labels on every zone.
  The user chose “Everything together” after reviewing the three-layout preview.
- Default to a separate current-profile region to the right of the candles,
  aligned with the chart's actual price scale. Reserve its space so it does not
  overlap candles or become another crowded column of axis labels. Label it as
  current context with source, scope and snapshot age, not a forecast or a claim
  that the displayed profile existed throughout the visible candle history.
- Offer a history toggle that places each profile according to when its snapshot
  became available. An opening profile may start at session open only when an
  opening snapshot supports that placement; later snapshots cannot be projected
  backward. Historical replacement endpoints and prior-wall visibility follow
  questions 32–36 below. Respect each pane's independent source and
  profile scope in multi-chart layouts.

These choices revise the planned presentation; they do not establish that the
application has already implemented this current-profile region or detail panel.
Verify overlap prioritization without evidence loss, stable zone selection,
expandable details, price alignment through zoom and resize, and historical
snapshot boundaries when implementing the frontend and backend changes.

### Questions 32–36: historical changes and after-hours context

October 20 revision (88): new calculation-change capture/timeline work below is
deferred for this phase. Historical display is limited to actual existing source
files/snapshots; current source updates cannot reconstruct missing history.

- In history mode, the newest zone ends at the latest displayed candle; do not
  extend it into a blank future margin. The normal view keeps the separate
  current-profile area chosen in question 31, with explicit snapshot age.
- Retain a faint prior wall in history view only. Preserve the old snapshot's
  actual time span; fading it is comparison styling, not renewed validity. End
  the old zone when a replacement snapshot becomes available instead of drawing
  its rectangle through session close. Keep source identity and profile scope
  consistent when determining replacement.
- Show a compact moved-from/to note with an expandable timeline of actual saved
  changes. Preserve original snapshots, availability times and method versions.
  Missing observations remain gaps. Do not invent intraday movement from two
  daily files or silently call a scope/method change a price-wall movement.
- After hours, retain the last available profile with explicit session/date/age.
  Call it a closing snapshot only when its provenance supports that description.
  Fetch time or download time cannot reset quote/snapshot/OI age. The after-hours
  display choice does not establish an overnight range, overnight index trading,
  live hedging flows or fresh option-entry evidence.

Implementation checks should cover causal snapshot replacement, gaps, changed
profile scopes, faint history styling, latest-candle endpoints and after-hours
age labels. This remains planned chart research behavior; freshness/liquidity,
deterministic risk and existing paper-entry/managed-exit DTE gates are unchanged.

### Questions 37–41: replay, snapshot selection and visible levels

- During replay, explicitly show “Historical GEX unavailable” when no historical
  snapshot supports the selected time. An optional current-context panel remains
  separate and clearly dated; never overlay newer inputs as earlier evidence or
  use that panel to score a historical setup.
- Question 38's updated hybrid approach preserves the selected GEX snapshot when
  switching chart intervals and automatically loads the latest available snapshot
  when a new trading session begins. This balances historical consistency with
  current market relevance. Identify a new session using the trading calendar,
  rather than treating midnight or an interval change as a refresh trigger.
  A new scanner selection still uses that symbol's latest profile unless its
  snapshot is pinned, per question 40. “Latest available” does not mean live:
  preserve actual source timestamps, session/date labels and incomplete/unavailable
  states when the latest available data is still from an earlier session.
- Offer a visible temporary snapshot pin with one-click unpin. The plan interprets
  the explicit freeze choice in question 39 and exception in 40 as taking precedence
  over automatic selection in 38 while pinned; this interpretation was stated to
  the user. A pin freezes presentation only. Age keeps increasing, and current
  quote/liquidity/risk checks use their existing inputs and rules.
- Keep pins associated with their symbol, source and expiration/method scope;
  never reuse another ticker's levels after scanner selection. Historical replay
  selection always respects availability at replay time, even when normal current
  mode would select a newer snapshot. Explicit historical inspection must remain
  distinguishable from current mode rather than silently mixing those clocks.
- Default to the nearest relevant zone above and below current price, with more
  levels available on expansion. Respect strongest-first overlap presentation.
  Define relevance and evidence-quality thresholds before implementation; do not
  label nearby but unavailable/stale inputs as fresh confirmation. An inside-zone
  state must remain inspectable without implying price is above or below it;
  the exact inside-zone presentation is an implementation choice to review.

Verify current-mode refresh, explicit pin/unpin, per-symbol selection, stale
latest snapshots, missing historical data, replay availability and nearest-level
selection independently of the execution pipeline when implementing these views.

### Questions 42–43: distant levels and interior names

- Keep less relevant levels faint and fade them with distance from price, while
  emphasizing the nearest relevant zone above and below price. This refines
  question 41's normal view rather than hiding every other available level.
  Define distance scaling and minimum useful opacity during implementation;
  faint styling is visual relevance, not missing data or a confidence score.
- Place names inside their zones, as explicitly selected in question 43 after
  the three-placement preview. Keep names readable without obscuring the thin
  original-strike anchors or overflowing narrow rectangles. Preserve selected
  details for the full name, bounds, method and breakdowns. Overlapping-name and
  offscreen behavior follow questions 44–46 below.

These are recorded design choices; the illustrative preview is not a live-data
chart or a claim that the application has already changed.

### Questions 44–46: label collisions and offscreen levels

- Combine colliding visible names into one expandable label while retaining
  separate original price anchors and contributing-zone details. This is text
  grouping, not a new GEX calculation or a merger of unrelated source evidence.
  Preserve question 27's strongest-zone display choice for overlapping zones;
  expansion exposes suppressed names and their actual sources/prices.
- Show a compact “more levels” count with click-to-expand when references cannot
  be displayed because of overlap or available space. Count actual hidden
  references consistently, without counting a displayed faint zone as hidden
  solely because it is deemphasized. Expansion must work by keyboard and touch.
- Show compact edge pointers for levels outside the visible price range, aligned
  to the correct above/below direction and available on selection for exact
  level/source details. Pointer density, clustering and labels need visual review
  to avoid recreating the crowded right-side column. An edge pointer must not
  imply the offscreen level is located at the chart boundary or change autoscaling
  solely to force every reference on-screen.

Verify label grouping without anchor loss, hidden-count accuracy, stable expansion,
offscreen direction, exact-price inspection and resize behavior during frontend
implementation. These display choices do not alter signals or paper risk gates.

### Questions 47–51: profile sizing, scanner priority and other references

- Show horizontal GEX-by-strike profile bars by default in the separate current-
  profile region, with a bar-visibility toggle. Bar lengths and zone opacity retain
  the strength encoding selected in 26. Hiding bars is a presentation action,
  independent of the profile's source details and calculation evidence.
- Automatically size the reserved profile area to the available window. Preserve
  readable chart and profile contents; do not overlay candles to compensate for
  a smaller window. Exact width limits and narrow-screen behavior need visual
  review. This replaces the proposed resizable-divider default for this area;
  the surrounding scanner and chart workspace may still be resizable.
- Leave a small adjustable blank margin after the latest candle, in addition to
  the separate profile area. Treat it as display space, not fabricated future
  candles or a GEX forecast. Keep history-zone endpoints at the latest candle.
- Prioritize a larger scanner showing more opportunities when space is tight,
  including smaller windows and multi-chart layouts. The user suggests widget-
  style panels: record movable/resizable scanner/chart/study panels as the design
  direction, with exact controls and breakpoints still to be designed. Preserve
  useful chart inspection rather than shrinking everything into unreadable rows.
  Automatic profile sizing belongs inside its chart widget and does not imply
  another manual divider. Workspace arrangement must preserve the selected ticker,
  pinned comparison charts, accessible controls and source/freshness visibility.
- Default to prior-day levels, opening range, VWAP, value area and expected move
  when valid input evidence exists. Define session scope, opening-range duration,
  value-area construction and expected-move method/horizon before implementation;
  this answer does not select numerical parameters. Missing volume cannot support
  volume-based VWAP or value area; retain cash-index volume unavailability instead
  of manufacturing it. Keep calculated/approximate references and dated inputs
  distinguishable from observed prices. Default visibility does not turn a
  reference into an entry confirmation or relax execution gates.

Future checks should cover automatic profile sizing, bar visibility, candle
margin independence, scanner priority in narrow/multi-chart layouts and supported
versus unavailable reference data. These are planned changes, not a claim that
widgets or all five reference layers have been implemented in the application.

### Questions 52–53: value area and expected-move styling

- Show value area as one lightly shaded, fully outlined region with its POC
  inside. Keep the upper/lower prices and POC inspectable. This selects display
  styling, not a value-area algorithm, coverage percentage or session window.
- Show expected-move high and low as boundary lines only, without envelope fill.
  Center `EMH` and `EML` inline in their respective lines, with a gap around the
  text, matching the user's `-------------EMH-------------` example. Measure
  label width and split the line around it instead of drawing a stroke through
  the text. Preserve exact boundary prices through zoom/resize; text positioning
  must not move the calculated levels.
- Expose full expected-move high/low names, source, snapshot time, calculation
  method and horizon in inspection/accessibility details. These compact labels
  do not establish a probability, validated price target or executable trade.

The reference-style preview demonstrates these choices with illustrative data.
It does not change the running application's calculations or execution rules.
Verify the outline/fill distinction, POC visibility, centered gaps, label contrast
and responsive geometry during the actual frontend implementation.

### Questions 54–56: reference styles and study readouts

- Distinguish daily and intraday references with different line styles and
  source labels. Labels describe the reference's source interval, independently
  of the selected chart interval; keep their meaning inspectable without color.
- Display supported VWAP bands with light fill and boundary lines. Missing or
  unsuitable volume remains unavailable; this styling does not select a band
  calculation or authorize substituting volume for cash indices.
- Keep moving-average lines plotted on the chart and place their numeric values
  in a small legend inside the chart. The user selected numeric-readout placement,
  not removal of the plots. Preserve candle readability and distinguish study
  names/periods in the legend. These are planned UI changes, not implemented
  application behavior or changes to signal/execution policy.

### Questions 57–61: study panes and developing signals

- Default momentum to a separate pane below the chart, retaining the option to
  move it on/off the main chart with an independent oscillator scale. When RSI
  and momentum are both enabled, give them independent panes and controls.
- Collapse study-status badges into an expandable summary; keep numeric
  moving-average readouts in the inside-chart legend selected in 56.
- Control plot/pane visibility independently from related signal markers.
  Hiding a study's plot must not implicitly hide its markers or alter signal
  calculations or execution eligibility.
- Also display hollow developing timeframe bubbles on the chart, visibly
  distinct from confirmed events. Confirm only after the source timeframe's
  candle closes; changing the displayed chart interval does not confirm an
  unfinished source candle. Developing evidence can change or disappear and
  must not be presented as a confirmed historical event or bypass execution
  gates. Preserve one bubble per supported timeframe, CALL below and PUT above
  the candle, stacking same-candle bubbles as previously chosen. Stack ordering,
  density and additional state labeling remain to be selected in 62–66.

These are recorded design choices; implementation and frontend verification of
pane controls, marker independence and developing-to-confirmed transitions remain
future work. Existing paper-entry and managed-exit DTE rules remain unchanged.

### Questions 62–66: bubble state, stacking and inspection

- Add a small `DEV` label to hollow developing bubbles, distinguishing state
  through text as well as fill. Confirmation still requires source-candle close.
- Order same-candle stacks with the shortest timeframe nearest the candle, for
  all supported intervals, independently above PUT and below CALL candles.
- Adapt the visible stack count to available space and provide an expandable
  count for additional bubbles. Do not discard the underlying events. Exact
  density thresholds remain an implementation detail to review at narrow widths.
- Selecting a bubble reveals trigger conditions, source candle time and state.
  Retain source evidence rather than inferring a trigger from the displayed
  chart's interval. Plot and marker visibility remain independent under 60.

- Make bubble labels switchable between timeframe only and timeframe plus a
  tiny trigger-type symbol, per the October 20 revision to 66. Retain the prior
  explicit symbol choice as the default (interpretation stated to the user).
  Keep the DEV cue from 62 in both modes and show
  the full trigger name in accessible/inspection details. The production symbol
  mapping needs a consistent legend and must remain distinct from CALL/PUT
  direction and developing/confirmed state. The preview's breakout/breakdown
  and retest symbols demonstrate density, not new signal definitions or
  execution criteria. No application code changes are claimed.

### Questions 67–71: inactive events, opposing evidence and ranking

- Retain confirmed events as faded, explicitly inactive bubbles after their
  setup stops being active; keep original event evidence inspectable. This does
  not convert an expired developing preview into a confirmed historical event.
- Use dim `OFF` scanner cells when data is valid and no active setup exists.
  Preserve separate missing/stale data states rather than treating them as OFF.
- Show genuine active signals in both directions, with a compact opposing-
  signal badge. A timeframe difference or background bias alone is not an
  opposing active signal or an automatic rejection; existing risk gates remain.
- Rank opportunities with a disclosed combination of freshness, active
  alignment and relevant-zone proximity. Define and expose the actual inputs,
  missing-input handling and ranking rules before implementation. Ranking is
  not evidence of profitability and cannot grant execution eligibility.

- Make GEX interaction styling switchable between a separate context marker
  beside the bubble and a distinct bubble edge. Default to the separate marker,
  selected after visual comparison in 70. Both retain timeframe/trigger labels,
  developing/confirmed state and inspectable zone/snapshot evidence. A supported
  zone interaction is context, not automatic confirmation; preserve source
  availability and never attach current GEX retrospectively to an earlier signal
  as known evidence. The preview's purple accent and zone-touch example do not
  finalize production color semantics or interaction criteria.

### Questions 72–76: scanner focus and opportunity lifecycle

- Emphasize CALL/PUT direction and trigger age in each stock row, retaining the
  other inspection fields and individual timeframe cells. Trigger age is not
  quote freshness or the time of the last HTTP fetch.
- Show approaching-zone opportunities and confirmed reactions as distinct
  states; approaching a zone is not a confirmed entry. Reaction definitions and
  valid-source requirements remain explicit work before implementation.
- Update the same row for repeat signals and append events to an inspectable
  history. Preserve event identity/timeframe and prevent duplicate refreshes
  from becoming new events or resetting trigger age.
- Expire developing opportunities according to setup-specific limits and
  invalidation/staleness. Define the actual limits before implementation;
  expired/stale evidence cannot retain eligibility by staying visible in
  history. Existing paper-entry and managed-exit rules are unchanged.
- Keep the inspected stock pinned until the user unpins or selects another
  stock. Continue updating data, age, status and ranking evidence; pinning
  preserves attention rather than freezing eligibility or GEX snapshot state.
  This scanner focus pin is distinct from the explicit GEX snapshot pin in 39.

### Questions 77–81: attention cues and source age

- Use a quiet visual pulse for a new confirmed opportunity, with an optional
  sound toggle. Respect reduced-motion preferences and avoid repeated pulses
  on unchanged polling responses; exact duration and deduplication need design.
- Provide individual follow-up alert toggles for stronger alignment, lost
  alignment, broken zones and stale data. Initial toggle defaults were not
  specified. Muting an alert never hides the actual state change or bypasses
  source validation/risk gates. These are application alert preferences, not
  authorization to create an external automation or messaging connection.
- Temporarily highlight the selected signal's source candle and supported
  nearby level. Keep missing historical context explicit; a current GEX profile
  cannot be presented as known evidence at an earlier candle. Highlight timing
  remains to be chosen and must not fight normal chart navigation.
- Show the short opportunity explanation only on hover or selection. Provide
  selection/touch/keyboard access so essential evidence never requires hover.
  Avoid a permanent summary line that adds scanner clutter.
- Keep a small source/age badge always visible. Distinguish trigger age, source
  timestamps and retrieval time; a successful refresh does not make old data
  new. The badge must preserve unavailable/unknown freshness and allow detailed
  timestamp inspection rather than imply all inputs share one age.

### Questions 82–86: source status and level explanations

- Keep unknown-freshness GEX candidates visible in the scanner as `Research
  only`, selected after examples in 82. Suppress actionable GEX alerts until
  freshness is verified. Neither scanner visibility nor a recent fetch can
  qualify unknown-age GEX as fresh entry evidence or bypass data/risk checks.
- After a feed disconnects, retain its last known zones with faded styling,
  explicit disconnected/last-known labels and original timestamps. Do not imply
  the displayed profile is updating or silently reset its age on reconnect.
- In source inspection, show last fetch, option quote timestamp and open-
  interest date separately, including unknown values. Retrieval time is not
  quote time, and OI may represent a different observation date.
- Disclose partial coverage with contract/expiry counts and a warning. Show a
  percentage only when its expected total and scope can be verified; successful
  retrieval or pagination alone does not prove complete market coverage.
- Make the one-click “Why this level?” explanation configurable for chart,
  scanner or both, per the October 20 revision to 86. Retain the user's prior
  chart-only choice as the default (interpretation stated to the user). Scanner
  trigger/source inspection remains independent of this placement setting.
  Level explanations preserve the same source contributions and construction
  method in either location, without promising guaranteed price behavior.

### Questions 87–91: evidence classification and current-profile updates

- Use compact source/type cues and expose full observed/calculated/approximated/
  unavailable classification in details (87).
- Revision in 88: prioritize automatic current-profile updates as new source
  data arrives, and leave calculation-change history off for this phase. The
  user explicitly prefers current updating instead of saving changes. This
  defers the earlier proposed new wall-change capture/timeline work in 33–35
  where recording would be required. Existing dated source files/snapshots can
  still support their actual historical intervals; do not invent past values or
  backfill a current profile into earlier replay candles.
- Refreshing is not evidence of a live source: preserve quote/source times,
  OI date, coverage and availability. A daily professor file remains daily until
  a newer file arrives. Real-time data access, supported refresh cadence and
  entitlements still need verification under the free/already-included budget.
  Follow incoming updates in the normal unpinned current-profile view, keeping
  explicit snapshot pins and intentional historical inspection separate. Never
  let this UI preference weaken execution or quote-freshness checks.
- Give manual drawings distinct styling and a `Manual` label (89). Moving a
  drawing cannot change system-calculated evidence or execution rules.

- Defer chart/evidence export for now (90).
- Perfect the scanner beside one main chart, with a toggleable companion chart,
  first (91). Preserve the broader multi-chart direction as follow-on work and
  the already selected dense scanner/widget layout goals.

These are recorded build priorities and source constraints, not a claim that
live feed integration or auto-refresh was added.

### Questions 92–96: preferences, context comparison and density

- Use shared display defaults with optional per-symbol overrides (92). Separate
  preferences from market/source data; never carry another symbol's values or
  snapshot evidence through an override.
- Start with a shared baseline and offer optional scalping/slower intraday
  display presets (93). Presets control layout and study visibility, not entry
  DTE permissions, deterministic risk limits or managed exits.
- Start by automatically emphasizing context relevant to the selected chart
  interval, then make that behavior switchable against preserved/fixed cross-
  timeframe references for comparison (94). Keep each reference's source
  timeframe visible; changing emphasis does not recompute a daily reference as
  intraday or alter the separate GEX snapshot-selection rule in 38.
- The user wants to evaluate setup accuracy under the two context choices.
  Define comparable signals, outcomes and available source evidence before
  claiming improvement; avoid changing unrelated signal/risk rules during that
  comparison. Current rendering cannot supply missing historical GEX evidence,
  and the calculation-history deferral in 88 still applies.
- Provide separate density controls for levels, bubbles, labels and indicators
  (95), preserving marker/plot independence and text/state inspectability.
- Restore the last workspace layout and offer reset to defaults (96). Restore
  presentation preferences, then refresh and validate current source/status
  data; persisted layout is not a fresh-data or execution-eligibility cache.

### Questions 97–100: readability, workflow friction and acceptance

- Keep standard readable contrast and text/shape cues, with an optional
  color-distinguishable alternative palette (97: interpretation of “1/3 ...
  maybe toggle,” stated to the user). No particular impairment, exact palette
  or text-size requirement was specified.
- Prioritize reducing clicks to find and inspect an option contract (98).
  Scanner-to-contract evidence should expose side, expiration/DTE, quote age,
  spread/liquidity and relevant risk/horizon evidence before any paper action.
  Avoid an extra manual chain search for every opportunity. Contract research
  visibility must remain separate from deterministic paper-entry permission.
- Measure chart checks, decision time and missed valid setups, with fewer chart
  checks as the priority (99). Define a session baseline and what counts as a
  valid missed setup before reporting improvement. Fewer interactions alone do
  not establish more accurate or profitable signals.
- Treat all four trust failures as unacceptable (100): invented/stale data
  presented as current, confirmed signals silently changing, missing/late
  signals without warning, and execution ignoring rules or failing to manage
  exits. User specifically reports positions already not exiting; prioritize
  provenance and paper-exit inspection/tests before visual polish. Do not call
  that report reproduced or repaired without evidence.
- The calculation-history deferral in 88 is a display/storage priority, not
  removal of structured decision records, execution journals or broker-order
  reconciliation required for inspectable paper trading.

The 100-question design intake is complete. Build the scanner/main-chart/
toggleable-companion workspace first, with source trust and paper-exit behavior
verified before presenting it as ready for a low-attention trading workflow.
Existing deterministic risk, paper-entry and managed-exit DTE rules remain.

The original tile design remains a compact/mobile fallback and current
implementation reference:

Opening Trade automatically discovers and scans liquid optionable US stocks and
major ETFs. No watchlist configuration, manual scan, or options-context loading
is required. Scanning is demand-driven while the app is visible; this release
does not provide an unattended worker or external notifications.

- Replace the existing narrow scanner rail with a 380px default panel, resizable
  from 340–440px where the chart still fits. Preserve the existing workspace.
- One clickable tile per underlying: ticker, price, CALL/PUT headline, freshness,
  Developing/Confirmed status, and individually labeled 1m/5m/15m/30m/1h/2h/4h/1D
  badges. Explicit OFF means no active setup; unknown data, background bias and
  developing candidates are separate readings.
- CALL uses green and an up arrow; PUT uses red and a down arrow. Developing
  signals use an outline; stale values dim and show a stale label. Text carries
  meaning independently of color. Genuine opposing setups remain visible;
  background trend alone never lights an opposing signal badge.
- A headline summarizes the highest-ranked active signal, prioritizing an alert
  readiness transition, newest confirmation time, then shorter interval for ties. It
  must not imply all timeframe badges agree.
- Hover/focus gives a short evidence and freshness preview. Click/tap selects the
  ticker, loads its chart, and opens the trade map and horizon evidence. Essential
  direction/status is never hover-only.
- Expand tiles opens a two-column grid in the scanner area; selecting a tile
  reveals its detail/chart. Narrow screens stack tiles and chart. Preserve
  selected ticker and keyboard focus through automatic updates.
- Developing candidates appear quietly. New confirmed opportunities briefly
  highlight. Keep confirmed tiles ahead of developing tiles, using the headline
  ranking above; reorder on snapshots without changing selection.

## Discovery, clocks, and signal events

- Add a discovery adapter: active, tradable, exchange-listed Alpaca equities with
  `has_options`, excluding OTC and prices below $5. This asset attribute is only
  a hint; verify currently listed contracts during option research.
- Refresh discovery once per New York trading session. Rank by 20 completed
  sessions' observed average dollar volume; select at most 100 names. Reserve places for qualifying SPY, QQQ, IWM, DIA and sector ETFs, and index options, not limited to but including SPX and NDXP. Expose discovery,
  selection, warmed-up and unavailable counts. Do not claim whole-market coverage.
- Keep existing feeds first; label IEX as partial-market volume and option feed
  provenance accurately. Research ranking does not relax execution liquidity
  thresholds. Credentials remain server-side; never commit source responses.
- Batch/paginate histories; warm 120 daily sessions, 65 sessions of 15m history
  and 21 sessions of 1m history for causal same-session-offset RVOL comparisons,
  extending only when necessary for 60 completed bars or required volume samples.
  Paginate/budget this warm-up; report warming rather than inventing volume.
  Derive intraday intervals with an exchange-calendar-aware aggregator.
  Incrementally update cached histories instead of repeatedly loading all bars.
- Use regular sessions, normally 09:30–16:00 America/New_York; respect holidays,
  early closes and DST. Aggregate from session open; record actual duration for
  truncated final hourly bars. Do not invent bars for missing trades.
- Separate the new research engine from the existing execution scanner. Keep
  its EMA18/EMA50 profile and thresholds intact. Add a versioned original
  EMA9/21, structure, RSI, ATR and RVOL research profile as specified in the
  criteria document; do not transplant daily percent-based scores into 1m.
  Preserve CHOP as distinct context and use explicit timeframe clocks. Minimum
  warm-up is 60 completed bars plus required RVOL samples. Scores are not
  calibrated probabilities; deterministic local predicates determine confirmation.
- Recompute after each completed minute; the visible board polls every 15s.
  Credential-isolated caches and in-flight deduplication serve multiple viewers.
  Stop demand-driven updates after five minutes without an active board. Handle
  rate limits with bounded retry/backoff; retain original timestamps and visibly
  mark partial/stale results. Pause alerts outside regular sessions.
- Every timeframe event has a stable ID from symbol, timeframe, direction,
  pattern and originating bar; carry source-bar start/end, confirmed-at time,
  signal evidence, trade map, and validity. Never infer signal time from fetch
  time. Intraday research events expire after three subsequent scheduled
  timeframe closes or session end, with earlier structural invalidation; daily
  events have a separately labeled three-session validity. Historical markers
  remain. A reached trigger is distinct from setup confirmation.

## Individual chart markers — corrected requirement

Each confirmed timeframe generates its own event and bubble independently, for
**all eight timeframes: 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1D**. There is no combined
marker and no requirement that multiple timeframes agree before drawing one.

- PUT bubbles appear above candles; CALL bubbles below. When multiple events map
  to the same candle, stack separate bubbles vertically without merging labels.
  Maintain independent above/below stacks when that candle has mixed directions,
  sorted by timeframe duration with the shortest nearest the candle.
- Use compact visible labels such as `1m ↓` or `4h ↑`, with direction explained
  in the legend and the full CALL/PUT name in accessible labels and hover/tap
  details. Start at 11px text, 20px visual height and 4px vertical separation;
  preserve legibility instead of shrinking further when the chart gets crowded.
  Touch interaction can select the candle and list its individual events without
  forcing eight large overlapping tap targets over the candles.
- On a 1m chart, attach each bubble to the completed candle whose close matches
  the event's knowable confirmation time. Never place a higher-timeframe signal
  on an earlier candle before its source bar finished.
- On other chart intervals, map an event to the containing display candle. If
  that display candle is still forming, defer its bubble until it closes. Retain
  the actual event/confirmation time in hover details; do not imply the larger
  candle caused the event. Do not map events into missing chart candles.
- Use chart-coordinate primitives/overlays for collision-safe bubbles with
  leader lines, including existing study markers. Reposition on zoom, scroll,
  resize and price-scale changes. Keep independent stable event IDs and sorted
  times; switching ticker clears the previous ticker's events.
- Hover/focus/tap identifies timeframe, direction, confirmation time, trigger,
  invalidation, freshness and supporting/conflicting context. Historical confirmed
  markers remain inspectable; the tile shows current validity, not perpetual
  eligibility. A research confirmation never means broker approval.
- The tile, chart and notifications consume the same backend events. Chart
  appearance is independent of whether an event qualifies for an alert.
- Sound/popups follow the explicit interval-chain and trade-map rules in the
  criteria document. A higher timeframe can be OFF with supportive bias; all
  eight simultaneous signals are not required. Missing required context or a
  genuine opposite event suppresses notification, not the chart marker. Quiet
  higher/daily context and retracement labels are distinct from active conflict.
  Deduplicate by event ID; coalesce simultaneous same-stock,
  same-direction notifications. Initial load/reconnect never replays old alerts.
  Sound requires one browser-compatible enable action.

## Options comparison and broker connections

- Add `GET /api/v1/scanner/opportunities` for discovery/coverage, feed/session
  state, grouped signals, maps, event IDs and read-only markers. Synchronize
  backend models with `frontend/lib/types.ts` in the same change.
- Add `GET /api/v1/scanner/options-horizons?symbol=...`, limited to the research
  universe. Use a separate research-provider method rather than widening the
  existing executable option-chain interface.
- Compare inclusive 2–7 and 8–21 DTE buckets. Choose the common call/put expiry
  nearest 7 or 14 DTE, breaking ties earlier; choose a shared near-ATM strike,
  breaking ties toward the lower strike. Missing pairs remain unavailable, with
  no substitution outside a bucket. Failure in one bucket preserves the other.
- Include actual bid/ask and sizes, spread, original quote timestamps/age, OI/date
  where supplied, IV/Greeks, midpoint premium reference and expiry move. Missing
  evidence remains unknown; sanitize upstream errors. Explain same-session hold
  versus contract expiry. Expiry moves are not intraday targets; midpoint is not
  an executable fill. Reuse quote checks only as research diagnostics.
- Automatically enrich the top ten confirmed names, then selected/developing
  tiles as they enter view, with two concurrent requests and a 30s cache. The
  selected tile takes priority; one failure does not block the board. Recompute
  displayed freshness from original quote timestamps, never retrieval time.
- Robinhood and Webull MCP are optional future research/data adapters. Connect
  one first and inspect its read tools, quote timestamps, bar intervals, coverage,
  entitlements, rate limits and unattended authentication before using it for
  scanner data. A connector in Codex does not automatically authenticate the
  application's backend. Keep provider provenance; do not mix volume feeds
  silently. Expose only read operations to research; do not add live execution.
- No broker connection is needed for preview or the initial Alpaca implementation.
  The October 10 source audit recommends testing Robinhood's current official
  MCP read tools first, then other free/included access if coverage is insufficient.
  Question 20 excludes new paid feeds from the current scope; Webull's separate
  API entitlement must be verified rather than assumed included in app access.
  See `index-option-data-sources.md`. OAuth/account steps are completed by the user. Do not
  require connecting both to design or build the scanner.

## Execution invariants and verification

Keep the existing scanner/evaluation/worker universe and permissions unchanged;
new discovered names and timeframes are research-only. Retain all current
paper-entry DTE checks (including manual 7–60 DTE and CLI XSP 21–45 DTE), account
risk gates, managed-exit cutoffs and entry-day protection. The 2–6 DTE comparison
does not make those contracts executable. No automatic same-day liquidation,
order creation, or ticket leg selection is introduced. Underlying-only chain
handoff, preview, operator authorization and explicit paper confirmation remain.

Backend tests cover discovery/ranking, pagination/cache isolation, all timeframe
clocks, incomplete/missing bars, holidays/early closes/DST, alignment/conflicts,
event deduplication, map expiry, partial failures and DTE/quote edge cases.
Frontend tests cover selection races, grouped badges, automatic option loading,
individual events with mixed directions, all eight separate bubbles on one candle,
non-backdated mapping on larger chart intervals, marker collision ordering,
freshness and reconnect notification suppression.

Verify browser tile selection, hover/focus/tap, expansion, individual marker
inspection, zoom/resize, keyboard navigation, reduced motion and mobile layout.
Run backend `pytest`, frontend `npm test`, lint and production build. Use fake
brokers for boundary regressions; no order is placed to test the interface.
Document research validation limits; new timeframes need independent historical
validation before any future execution-policy change.
