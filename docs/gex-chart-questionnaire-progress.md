# GEX questionnaire progress

The user requested batches of five on each subsequent prompt, until the questionnaire is answered. Use selection prompts with suggested options (`request_user_input_async`), with free-text answers available for nuance; do not replace these with a plain numbered list. Ask missing questions from the current batch before advancing; silence is not an answer. Continue independent authorized work while waiting. Preserve previously established choices and avoid asking answered questions again. Full question text is in `gex-chart-100-questions.md`.

Question timing preference (October 10): present any needed clarification at the end of completing the user's requested work, or at the very start when necessary. Do not inject prompts midway through work. While a batch is pending, do not advance until it is answered or explicitly deferred. The questionnaire is now complete; allow additions/corrections without automatically asking more batches.

## Questionnaire complete: 100/100

All questions have answers as of October 20, including revisions to 38, 66, 86 and 88. Do not reopen a question batch automatically. Remaining numerical parameters, source availability and implementation details are not implied approvals or verified behavior.

Follow-up: user clarified “make them toggleable” as the recent layout, density
and color choices. Implemented Trade → Display controls with saved shared
defaults, optional symbol overrides, companion chart/interval, independent
levels/bubbles/labels/readout density, palette choice and reset/presets. This
does not claim all 100 design requirements are implemented; source validation,
execution policy and signal calculations remain separate.

## Completed batch: 97–100

Final four answers received October 20. User emphasizes invented data and positions reportedly not exiting as current trust failures; inspect/test these before visual polish, without claiming the reported exit failure is already reproduced or repaired.

| Question | Topic | Answer |
| --- | --- | --- |
| 97 | Readability/accessibility preferences | User says “1/3 not biased maybe toggle”: standard readable contrast/text cues plus an optional color-distinguishable alternative palette. Interpretation stated to the user; no specific impairment, fixed colors or sizes asserted |
| 98 | Most unnecessary chart clicks | Finding and inspecting the option contract |
| 99 | Paper-session success criteria | Track fewer chart checks, faster decisions and fewer missed valid setups, with fewer chart checks as the priority. Define baseline and valid-setup evidence before claiming improvement |
| 100 | Most serious trust-breaking behavior | All four: stale/invented data presented as current, confirmed signals silently changing, missing/late signals without warning, and execution ignoring rules or failing to manage exits. Especially invented data and positions reportedly already not exiting. Follow-up reproduced and locally repaired missing-ratio exit verification against completed leg/parent fills; no order submitted and worker uptake/fills unverified. Source-freshness classification and standalone-option management remain outstanding; see terminal-trust-audit-2026-10-20.md |

## Completed batch: 92–96

All five answers received October 20. Question 94 requests adaptive context first, followed by a switchable comparison rather than assuming improved accuracy.

| Question | Topic | Answer |
| --- | --- | --- |
| 92 | Shared versus per-symbol display preferences | Shared defaults with optional per-symbol overrides; keep symbol-specific source data and freshness separate. Explicitly selected October 20 |
| 93 | Scalping versus slower-intraday presets | Shared baseline plus optional display presets; presets affect layout/study visibility, not entry DTE rules or risk limits. Explicitly selected October 20 |
| 94 | Reference visibility across chart intervals | Start with option 2 (automatically emphasize context relevant to the selected chart interval), then option 3 (switchable) to compare against fixed/cross-timeframe references and evaluate whether either yields more accurate setups. Preserve original source labels and the separate GEX snapshot rule in 38; no accuracy improvement is assumed. Explicitly answered October 20 |
| 95 | Density controls | Separate controls for levels, bubbles, labels and indicators; explicitly selected October 20 |
| 96 | Remembered workspace versus clean default | Remember the last layout, with a reset-to-default action; persisted layout does not restore stale data as fresh or execution eligibility. Explicitly selected October 20 |

## Completed batch: 87–91

All five answers received October 20. Question 88 revises earlier capture/history priorities toward current source updates; source freshness and causal historical evidence remain required.

| Question | Topic | Answer |
| --- | --- | --- |
| 87 | Observed/calculated/approximated/unavailable inputs | Compact source/type cues, with full classification in details; explicitly selected October 20 |
| 88 | Calculation refresh history | User requests live updating instead of history. Prioritize automatic current-profile updates as new source data arrives; calculation-change history off for this phase. Explained that daily files cannot become live through refreshing and replay/history is limited to actual historical sources/snapshots. This supersedes earlier requests to build a new saved wall-change timeline where capture would be required; source-backed existing history and explicit snapshot pins remain distinct. No live-feed connection or implementation is claimed |
| 89 | Manual drawing distinction | Distinct style and a Manual label; moving a manual drawing cannot alter calculated evidence or execution rules. Explicitly selected October 20 |
| 90 | Chart and evidence export | No export needed for now; explicitly selected October 20 |
| 91 | First workspace to perfect | Scanner beside one chart, with a toggleable companion chart; explicitly selected October 20 |

## Completed batch: 82–86

All five answers explicitly received October 20. Question 82 selected after visual examples; 86 subsequently revised to configurable placement.

| Question | Topic | Answer |
| --- | --- | --- |
| 82 | Unknown freshness and GEX alerts | Option 1: visible in the scanner as research only; suppress actionable GEX alerts until freshness is verified. Explicitly selected October 20 after visual examples |
| 83 | Disconnected-feed zone display | Keep last known zones faded with disconnected/last-known labels and original timestamps; explicitly selected October 20 |
| 84 | Separate source/fetch timestamps | Show last fetch, option quote timestamp and open-interest date separately, including unknown values; explicitly selected October 20 |
| 85 | Partial chain-coverage disclosure | Contract/expiry counts plus a warning, and a percentage only when the expected total is verifiable; explicitly selected October 20 |
| 86 | Why-this-level explanation | Revised October 20: configurable for chart, scanner or both. Retain the previously selected chart-only placement as the default, an interpretation stated to the user; scanner trigger/source inspection remains available independently |

## Completed batch: 77–81

All five answers explicitly received October 20. Question 78 selects individual toggles for all four follow-up alert categories; initial toggle defaults were not specified.

| Question | Topic | Answer |
| --- | --- | --- |
| 77 | New-signal attention cue | Quiet visual pulse, with optional sound toggle |
| 78 | Changes deserving a follow-up alert | Option 2 with separate toggles: stronger alignment, lost alignment, broken zone and stale data. Initial toggle defaults remain unspecified; state and risk checks continue regardless of alert preferences |
| 79 | Automatic candle/level highlighting | Yes, temporary highlight of relevant source candle and supported nearby level; retain explicit replay/missing-history handling |
| 80 | Compact opportunity explanation | Only on hover or selection; do not keep a summary line permanently visible |
| 81 | Data-age visibility | Small always-visible source/age badge; trigger age and source age remain distinct, with timestamps inspectable |

## Completed batch: 72–76

All five answers explicitly selected October 20.

| Question | Topic | Answer |
| --- | --- | --- |
| 72 | Scanner opportunity emphasis | CALL/PUT direction plus trigger age stand out first; other fields remain available |
| 73 | Approaching-zone versus confirmed-reaction discovery | Show approaching and confirmed-reaction states separately; approaching a zone is not entry confirmation |
| 74 | Repeat signal handling | Update the same stock row and append events to its history |
| 75 | Developing opportunity expiry | Setup-specific expiry plus invalidation/staleness; actual limits remain to be defined and do not weaken existing checks |
| 76 | Pinning the inspected stock | Pin until the user unpins or selects another stock; data and signal state continue updating |

## Completed batch: 67–71

All five answers explicitly selected October 20. Question 70 selected after visual comparison; display mode is switchable with the separate GEX marker as the default.

| Question | Topic | Answer |
| --- | --- | --- |
| 67 | Inactive signal history visibility | Keep the confirmed event faded and marked inactive after it stops being active; original event evidence remains available. Explicitly selected October 20 |
| 68 | Inactive timeframe cell styling | Dim cell marked OFF when data is valid but no active setup exists; missing/stale data retain separate states. Explicitly selected October 20 |
| 69 | Opposing active signal presentation | Show both directions plus a compact opposing-signal badge; a timeframe difference alone is not an automatic rejection. Explicitly selected October 20 |
| 70 | GEX interaction presentation | Make it switchable between a separate GEX-context marker beside the bubble and a distinct bubble edge, with the separate marker as the default. Explicitly selected October 20 after visual comparison; context does not automatically validate a trade |
| 71 | Scanner ranking priorities | Disclosed combination of freshness, active alignment and relevant-zone proximity; exact inspectable ranking rules remain to be defined and cannot bypass data/risk gates. Explicitly selected October 20 |

## Completed batch: 62–66

All five answers explicitly selected October 20. Question 66 selected after comparing timeframe-only and timeframe-plus-symbol visual previews.

| Question | Topic | Answer |
| --- | --- | --- |
| 62 | Additional developing-state identification | Small DEV label in addition to the hollow developing bubble; explicitly selected October 20 |
| 63 | Timeframe stack order | Shortest timeframe closest to the candle, for all supported timeframes; explicitly selected October 20 |
| 64 | Visible bubble stack capacity | Adapt to available space, with an expand control and a count for collapsed bubbles; explicitly selected October 20 |
| 65 | Selected bubble evidence | Show trigger conditions, source candle time and state; explicitly selected October 20 |
| 66 | Bubble label content | Revised October 20: make timeframe-only and timeframe-plus-trigger-symbol labels switchable. Retain previously selected option 2 (timeframe plus symbol) as the default, an interpretation stated to the user; preserve DEV and selected evidence in both modes. Example breakout/retest symbols do not define production trigger criteria |

## Completed batch: 57–61

All five answers explicitly selected October 15. Hollow developing chart bubbles are distinct from confirmed events; source-candle close is required for confirmation.

| Question | Topic | Answer |
| --- | --- | --- |
| 57 | Default momentum placement | Separate pane below the chart, with the option to move it on or off the main chart; oscillator scale stays separate from price. Explicitly selected October 15 |
| 58 | RSI and momentum pane organization | Independent panes and controls when both studies are enabled; explicitly selected October 15 |
| 59 | Study status badge placement | Collapse study-status badges into an expandable summary; moving-average numeric values remain in the small inside-chart legend from 56. Explicitly selected October 15 |
| 60 | Study visibility versus signal markers | Independent plot/pane and signal-marker visibility controls; hiding a plot does not automatically hide its related markers. Explicitly selected October 15 |
| 61 | Confirmed versus developing timeframe bubbles | Also show distinct hollow developing bubbles on the chart. Confirmed bubbles appear after their source candle closes; each timeframe has its own bubble, stacked when they share a candle. Explicitly selected October 15 |

## Completed batch: 52–56

Questions 52–53 selected October 14 after visual examples; 54–56 answered October 15. Question 56 concerns numeric readouts; moving-average lines remain plotted on the chart.

| Question | Topic | Answer |
| --- | --- | --- |
| 52 | Value area and POC presentation | Light shading plus a full outline, with the POC inside. Explicitly selected October 14 after comparing visual styles |
| 53 | Expected-move bounds presentation | Boundary lines only, without fill; centered inline EMH/EML text in a gap in the corresponding line (user example: `-------------EMH-------------`). Explicitly selected October 14; expand names to expected-move high/low in accessible/inspection details |
| 54 | Daily versus intraday line styles | Yes, distinct line styles plus source labels so the source interval remains recognizable |
| 55 | VWAP-band presentation | Light fill with boundary lines when supported volume data is available |
| 56 | Moving-average value placement | Small legend inside the chart for numeric values. Keep moving-average lines plotted on the chart; explicitly selected October 15 after clarifying that the question concerns readouts, not removing the lines |

## Completed batch: 47–51

All five answers received October 14. Questions 47–48 refined profile-bar visibility and reserved-area sizing, respecting the separate right-side area already chosen in 31. Question 50 includes the user's widget-style layout suggestion.

| Question | Topic | Answer |
| --- | --- | --- |
| 47 | Profile-bar default visibility | Horizontal GEX-by-strike bars visible by default in the separate right-side profile area, with a hide toggle |
| 48 | Reserved profile-area sizing | Automatically size the separate GEX profile area to the window; keep it beside the candles rather than overlaying them |
| 49 | Blank margin after latest candle | Small, adjustable blank margin after the latest candle, separate from the reserved GEX profile area |
| 50 | Layout priority at normal window size | Option 3: larger scanner showing more opportunities when space is tight. User suggests widget-style layout and asks whether this applies when reducing the window; clarified that it covers smaller windows and shared space in multi-chart layouts. Record movable/resizable workspace panels as design direction; exact panel controls and breakpoints remain undecided |
| 51 | Default non-GEX reference levels | Prior-day levels, opening range, VWAP, value area and expected move visible by default when supported by source data. Exact calculation windows/methods still need definitions; unavailable inputs must remain explicit |

## Completed batch: 42–46

Question 42 answered October 13; 43 explicitly selected October 14 after examples; 44–46 answered October 14.

| Question | Topic | Answer |
| --- | --- | --- |
| 42 | Less relevant levels: fade versus hide | Keep them faint, fading with distance from price. Nearest relevant zones remain emphasized per 41; opacity must preserve inspectability and candle readability |
| 43 | Zone name placement | Inside the zone (option 2), explicitly selected October 14 after reviewing examples. Preserve readable interior names and original thin strike anchors; less relevant zones still fade per 42 |
| 44 | Overlapping names and expandable labels | Combine into one expandable label, preserving original price anchors separately |
| 45 | Hidden-level count | Yes, compact “more levels” count with click-to-expand for references hidden by overlap or limited space |
| 46 | Offscreen references: pointers versus details | Show compact edge pointers toward levels outside the visible price range; pointer density/grouping remains an implementation choice to review |

## Completed batch: 37–41

All five answers received October 13. Pin precedence is interpreted from the explicit freeze behavior in 39 and exception in 40: automatic latest is the unpinned default. This interpretation was stated in commentary; do not apply latest current snapshots over earlier replay candles.

| Question | Topic | Answer |
| --- | --- | --- |
| 37 | Missing historical GEX during replay | Show “Historical GEX unavailable,” with optional separate current-context panel; never overlay current snapshots as historical evidence |
| 38 | Snapshot selection across date/interval changes | Updated October 13 to Option C — Hybrid Approach: preserve the selected GEX snapshot when switching chart intervals; automatically load the latest available snapshot when a new trading session begins. Balance historical consistency with current market relevance. Preserve actual source date/age; normal unpinned selection follows this rule, with explicit pin/replay behavior kept separate under 39–40 |
| 39 | Temporary snapshot pinning | Yes, visible snapshot pin with one-click unpin; freezes displayed profile only, without freezing its age or bypassing execution checks |
| 40 | Profile refresh when selecting a new scanner signal | Latest available for the selected symbol unless that symbol's snapshot is pinned; do not carry another ticker's pinned levels across symbols |
| 41 | Default number/relevance of visible levels | Nearest relevant zone above and below price, with expansion for more levels and strongest-first overlap styling. Relevance/quality thresholds remain to be defined |

## Completed batch: 32–36

All five recommended choices explicitly selected October 13.

| Question | Topic | Answer |
| --- | --- | --- |
| 32 | Latest zone endpoint / future display margin | At the latest candle in optional history view; no future extension selected |
| 33 | Earlier wall visibility after a move | Faint prior location in history view only; normal current-profile area stays uncluttered |
| 34 | Superseded historical zone endpoint | End old zone at its replacement snapshot |
| 35 | Timeline versus moved-from/to note | Compact moved-from/to note with an expandable timeline, only for actual saved snapshot changes |
| 36 | After-hours closing snapshot visibility | Retain the last available profile with explicit last-session/date labeling and original age; do not relabel dated daily data live |

## Completed batch: 27–31

Questions 27–29 were answered October 12. Questions 30–31 were selected October 13 after explanations and a three-layout visualization for question 30.

| Question | Topic | Answer |
| --- | --- | --- |
| 27 | Overlapping neighboring zones | Show only the strongest overlapping zone; retain the others in details. Strength ranking/normalization still needs a defined method; hidden zones are not discarded from research evidence |
| 28 | Zone fill and boundaries | Light fill with clear upper/lower edges; retain exposure-based opacity from answer 26 within a range that preserves candle readability |
| 29 | Exact-strike anchor visibility | Main anchor visible; other original strikes on selection. Main-anchor choice needs a documented rule and must preserve an actual contributing strike |
| 30 | Selected zone construction details | Everything together: lower/upper bounds, main anchor and short construction-method explanation on selection, with expandable strike/expiry breakdowns. Explicitly selected October 13 after viewing the three-layout preview; details are not permanent chart labels |
| 31 | Where current GEX begins along the time axis | Separate current-profile area right of candles, with a history toggle. Explicitly selected October 13 after the timing explanation; preserve snapshot availability in history and disclose current profile age |

## Completed batch: 22–26

All five answers received October 12. Question 21 was already answered (hybrid).

| Question | Topic | Answer |
| --- | --- | --- |
| 22 | Zone edges: strike bucket versus concentration cluster | Cluster nearby concentrations, retaining exact strikes; concentration thresholds, permitted gaps and boundary construction still need explicit definitions |
| 23 | Original strikes in selected zone details | Yes, expandable breakdown of original strikes and their contributions when a zone is selected |
| 24 | Separate alert proximity buffer | Yes, separate optional adjustable proximity buffer; it must not change calculated GEX zone bounds or execution rules. Units/default distance remain undecided |
| 25 | Exact-strike visual thickness when zooming | Yes, constant thin visual anchor; surrounding price-zone bounds still scale with the price axis |
| 26 | Exposure strength encoding | Both profile-bar length and zone opacity encode exposure magnitude, with readable candle contrast and inspectable normalization; sign is separate from magnitude |

## Completed batch: 16–20

All five answers received. Questions 16–19 used the suggested choices; question 20 explicitly limits sources to free/included access after testing existing connections.

| Question | Topic | Answer |
| --- | --- | --- |
| 16 | Sparse option/GEX coverage | Keep the stock visible with “GEX unavailable”; unavailable exposure must remain explicit rather than inferred or fabricated |
| 17 | Default exposure representation | Net GEX by default, with separate call/put exposure and gross concentration available as alternative views; retain the chosen method's sign assumptions |
| 18 | Expiry contribution details | Selecting a GEX level offers an expandable breakdown of contributing expirations |
| 19 | Separate GEX context for the research DTE buckets | Separate GEX context for 2–7 DTE and 8–21 DTE research comparisons. October 11 addition: main combined 0–30 DTE profile; separate tactical 0DTE/1DTE components; optional structural 7–14 DTE and monthly-expiration views, with overlapping concentrations inspectable. Gamma Flip is desired research context subject to a defined model and sufficient inputs. No guaranteed magnets, directional sell-off prediction or validated high-probability entry is inferred; existing paper-entry and managed-exit DTE rules remain unchanged |
| 20 | Paid feed scope if existing connections are insufficient | Test existing connections first, then use free/included sources only. Paid replacements are outside current scope |

## Completed batch: 11–15

Presented after the October 10 screenshot/layout discussion, as selection prompts. All five answers received.

| Question | Topic | Answer |
| --- | --- | --- |
| 11 | Current chain versus historical-window GEX | Current profile first, with toggle access to the historical view while evaluating methods; eventually settle on one final/default update. Keep source/date labels explicit, and do not automatically blend methods before that choice is defined |
| 12 | Expiration aggregation | Show nearest expiry and combined expiries separately; these remain chart research views and do not change executable DTE gates |
| 13 | Historical/current profile comparison | Current profile by default, with a historical-comparison toggle offering both views |
| 14 | Disagreement between GEX methods | Primary method by default, comparison toggle and optional consensus zones. Which method is primary and the exact agreement/consensus construction remain undecided; retain underlying source/method evidence |
| 15 | SPX context alongside individual stocks | Selected stock's own levels by default (option 3), with optional SPY/SPX comparison charts on toggle. Wants a clean TradingView-style terminal with dual/multi-chart layouts. Interpret the added text as allowing companion charts on demand, not an always-visible index context panel or transferred SPX levels on the stock's scale |

After questions 16–20, acknowledge question 21 is already answered (hybrid) and present questions 22–26 as the next five unanswered questions.

## Completed batch: 6–10

Prompt-window behavior: ending the assistant turn closes the selection window before the user can finish. After opening a batch, keep the turn active and wait for the user's answers (or explicit dismissal); do not immediately send a final response. The user explicitly corrected this behavior. Use brief waits that can be interrupted by user input. Do not replace the requested native prompt with an HTML questionnaire.

Presented October 10, 2026, as selection prompts. Responses received, including the follow-up thinkorswim screenshot for question 6. Batch complete; next batch is 11–15.

| Question | Topic | Answer |
| --- | --- | --- |
| 6 | Number of visible opportunity tiles | Thinkorswim-style dense scanner/watchlist panel with many visible rows and scrolling; capacity follows available panel space, rather than a fixed small tile count. Exact row density and width remain to be refined |
| 7 | Desired chart-check duration | A few seconds, with concern about hardware dependence. Surface precomputed setup validity, location/invalidation, quote/liquidity and risk evidence so checks are quick; UI speed alone is insufficient |
| 8 | Chart action when opening a tile | Offer both replacing the main chart and opening a second chart |
| 9 | Immediate setup rejection reasons | All three can matter. Timeframe disagreement alone should not automatically reject a setup. Some spread is acceptable; severe spread or poor liquidity should cause a pass. Numerical thresholds remain undecided |
| 10 | Chart elements to hide first | Repeated labels and crowded right-side data |

Do not create a recurring automation: the requested cadence is tied to user prompts in this conversation.

## Previously answered

| Question | Answer | Evidence |
| --- | --- | --- |
| 1 | Broad market coverage, as many charts/tickers as practical; no fixed three-symbol watchlist chosen | User response October 10, 2026 |
| 2 | Holding time depends on setup, time of day and volatility; explicit situation-specific limits needed. User regards trades in the final 30 minutes as lotto plays | User response October 10, 2026 |
| 3 | Prioritize buying single-leg calls/puts; shares later. Spreads are not the preferred workflow. User reports possible failures to sell profitable positions; needs investigation | User response October 10, 2026 |
| 4 | Full regular session, 09:30–16:00 ET / 06:30–13:00 Pacific, with time-of-day biases supported by evidence | User response October 10, 2026 |
| 5 | Include premarket opportunity discovery so signals can carry into the open, beyond context alone | User response October 10, 2026 |
| 21 | Hybrid: price zones with exact-strike anchors | User: “yes the hybrid one is good” |

When a future batch reaches question 21, acknowledge the existing answer and select the next unanswered question to keep the batch to five new questions.

## Product implications and open work

- Broad automatic discovery should still disclose actual symbol/data coverage; market-wide coverage is a target, not a claim about the current scanner.
- Calls/puts means buying to open and selling to close existing long positions. Audit actual paper order/fill/exit wiring before changing strategy defaults or claiming profitable exits are fixed.
- Build inspectable setup/session/volatility-dependent holding limits; do not infer numerical limits from these answers. Preserve the existing deterministic risk gate and DTE rules. Final-half-hour preferences do not authorize lotto execution.
- Premarket signals are discovery candidates, not fresh option-entry confirmations. Revalidate setup, regular-session option quotes, liquidity and risk at the open; do not carry a stale actionable state forward.
- Chart UI is still unresolved. User will return to the visual fixes with clarifying questions. Previous visualization selection events are useful context but do not override the explicit hybrid approval.
- Distinguish a few-second human inspection target from quote/feed/render latency. Precompute inspectable checks so the user can assess setup validity, price location, actual liquidity and risk quickly; do not imply hardware upgrades replace those checks.
- Preserve genuine opposing signal evidence while distinguishing an inactive interval from a contrary signal. A contextual mismatch is not automatically a failed setup; deterministic risk/entry gates remain unchanged.
- Answer 19's added GEX expiration layers are independent of chart candle interval and intended holding time. Keep 0DTE and 1DTE contributions separately inspectable, do not double-count overlapping profile scopes, and do not silently replace the existing 2–7/8–21 research comparison. The monthly scope and Gamma Flip model need explicit definitions before implementation; the added text's stronger trading claims remain hypotheses requiring validation.
