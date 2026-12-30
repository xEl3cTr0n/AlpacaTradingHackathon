# 100 questions for the GEX chart and scanner

Answer five questions at a time using selection prompts with suggested options and an available free-text response. You can say “use your recommendation” for a group. Ask the next five at each subsequent user prompt after the current batch is answered; keep unanswered questions pending. Track progress in `gex-chart-questionnaire-progress.md`. These are a design questionnaire, not 100 prerequisites for progress.

Already established: match your professor's calculations/layout as the reference; fix the Excel workbook first; prioritize day trading and automatic discovery; preserve separate, compact, stacked timeframe bubbles for all intervals; retain paper-only execution and current DTE gates. The hybrid of price zones and exact-strike anchors is approved (question 21); timing and density preferences remain open. No question below asks to weaken those execution rules.

For the first design pass, answers to **1, 2, 3, 11, 12, 21, 31, 41, 61, and 91** matter most. Excel activation and the CSV location are separate immediate questions already asked in chat.

## Market and workflow

1. Which three symbols should we use to judge whether the redesigned chart is useful?
2. For your day trades, is the usual holding time under 5 minutes, 5–30 minutes, or 30 minutes to the close?
3. Is your primary action buying calls/puts, trading shares, or evaluating both on the same scanner?
4. Which session do you usually trade: opening hour, midday, closing hour, or several of these?
5. Do you want premarket opportunities included in discovery or only used as context for regular hours?
6. How many opportunities should the scanner surface at once before it feels distracting?
7. How long should a chart check ideally take after a tile appears: a few seconds, 15 seconds, or up to a minute?
8. Should opening a tile replace the current chart, open a second chart, or offer both actions?
9. What chart information do you currently use to reject a trade immediately?
10. Which current chart elements do you never use and would prefer hidden by default?

## GEX inputs and method

11. For day trading, should the first GEX view use the current day's chain or the professor's accumulated historical-date window?
12. Should the default exposure view isolate the nearest expiration, combine the next few expirations, or show both separately?
13. Should the professor's historical profile appear alongside the current profile so changes are visible?
14. When two methods disagree, should the chart show both anchors, show a disagreement badge, or require choosing one method?
15. Do you want SPX-based market context displayed beside individual-stock GEX, or only the selected stock's own profile?
16. If a stock has sparse option coverage, should it remain on the scanner with “GEX unavailable” or be excluded from GEX-dependent views?
17. Would you prefer the default profile to show net GEX, separate call/put exposure, or gross concentration?
18. Should expiry contributions be visible as a breakdown when you select a level?
19. Should the 2–7 and 8–21 DTE research comparisons each have a separate contextual GEX view?
20. Is a paid market-data feed within scope if the current feed cannot support the freshness you expect?

## Rectangle meaning

21. After viewing the examples, which default is closest: price ranges, exact strikes, time-bounded boxes, or the hybrid?
22. For a price zone, should its edges follow a single strike bucket or a cluster of neighboring concentrations?
23. Should a strike-bucket zone show the exact original strikes inside it when selected?
24. Would you like a separate adjustable proximity buffer for alerts, visibly distinct from a GEX-derived zone?
25. Should an exact-strike band stay a constant visual thickness as you zoom?
26. Should stronger exposure change a zone's opacity, its horizontal profile-bar length, or both?
27. When neighboring zones overlap, should they remain separate or have a combined visual outline with individual details?
28. Should a zone be filled throughout, outlined only, or filled lightly with emphasized upper/lower boundaries?
29. Should the exact strike remain visible through the center of every zone?
30. On selection, should the zone expose its lower bound, upper bound, anchor strike, and construction method together?

## Time and history

31. Should current GEX begin at the snapshot time, at the session open when supported by an opening snapshot, or in a dedicated space to the right of candles?
32. Should a zone extend to the latest candle or into a small future margin?
33. When a wall moves, should the prior wall remain faintly visible for comparison?
34. Should historical zones end at their replacement snapshot or remain until the session closes?
35. Would a timeline of intraday wall changes be useful, or would a single “moved from/to” note be sufficient?
36. Should after-hours charts retain the closing snapshot or hide the zones until a new session snapshot exists?
37. During replay, should missing historical GEX leave the chart blank or show a clearly separate current-context panel?
38. Should crossing midnight or changing the chart interval preserve the selected snapshot?
39. Would you want to pin a snapshot temporarily while evaluating an opportunity?
40. Should the chart automatically return to the newest snapshot when a new scanner signal is selected?

## Clutter and chart sections

41. Should the normal view show the nearest level above and below price, the top three concentrations, or all major walls?
42. Should less relevant levels fade with distance from price or disappear until expanded?
43. Should names sit inside zones, at their left edges, or only appear on selection?
44. Should overlapping names combine into one expandable label while their price anchors stay separate?
45. Would you like a compact “more levels” count when some references are hidden?
46. Should distant offscreen levels appear as edge pointers or only in a detail list?
47. In the separate right-side profile area chosen in question 31, should horizontal GEX-by-strike bars be visible by default, on expansion, or through a remembered toggle?
48. How should that reserved profile area be sized: a resizable divider, a fixed narrow width, or automatic sizing? The separate placement was already chosen in 31.
49. Should the normal view leave more empty space after the most recent candle for labels and upcoming levels?
50. What matters more at your usual window size: taller candles, wider time coverage, or a larger scanner?

## Other levels and indicators

51. Which non-GEX references should be visible by default: prior-day levels, opening range, VWAP, value area, or expected move?
52. Should value area be one shaded region with POC inside it, rather than three separate labels?
53. Should expected-move bounds form a lightly shaded envelope or remain two boundary lines?
54. Should daily and intraday levels use distinct line styles so their source timeframe is obvious?
55. Should the VWAP band be filled, outlined, or shown only when price reaches it?
56. Should moving-average values appear in a compact legend or only when inspecting a candle?
57. For momentum, which default placement do you prefer: separate pane, a dedicated lane inside the chart, or hidden?
58. Should RSI and momentum share one study area or have independent panes and controls?
59. Should study status badges above the chart stay visible, collapse to a summary, or move into the chart legend?
60. Should hiding a study also hide its related signal markers, or should those controls be independent?

## Signals and alignment

61. Should a timeframe bubble appear only after that timeframe's candle closes, with any developing state shown separately?
62. With hollow developing bubbles already selected in 61, should they also carry a short DEV label, use a dashed outline, or rely on the hollow style plus inspection details?
63. When several timeframe bubbles share a candle, should shorter or longer intervals be closest to that candle?
64. What is the largest stack you want shown before additional bubbles collapse behind a count?
65. Should selecting a bubble reveal its exact trigger conditions and source candle time?
66. Should each bubble carry only the timeframe or also a tiny symbol for the trigger type?
67. Should a signal that is no longer active remain as a faded historical event or disappear from the current view?
68. Should inactive timeframe cells be blank, dim, or explicitly marked “waiting”?
69. If an interval produces a valid opposite-direction signal, should it be shown as separate evidence or suppress the combined actionable tile?
70. Should a GEX interaction change the bubble's appearance or appear as a separate confirmation beside it?

## Scanner and attention

71. Should the scanner prioritize fresh triggers, strongest alignment, proximity to a relevant zone, or a clearly disclosed combination?
72. Should the first tile emphasize direction, trigger age, distance to the next level, or liquidity?
73. Should an opportunity appear when approaching a zone or only after a confirmed reaction there?
74. Should repeat signals on the same stock update its tile or create a new event in a history list?
75. How long should an unconfirmed opportunity remain visible before it drops into history?
76. Should a stock stay pinned while you inspect it even if another opportunity ranks higher?
77. Would you prefer sound, a quiet visual pulse, a desktop notification, or no interruption for new actionable signals?
78. Which changes deserve a second alert: stronger alignment, lost alignment, broken zone, or stale data?
79. Should opening a signal tile automatically highlight the relevant candle and nearby level?
80. Would a short tile explanation such as “5m trigger; 15m aligned; approaching call concentration” reduce your need to open charts?

## Trust and inspection

81. Where should data age remain visible: always on the chart, in a small source badge, or in the selected-level detail?
82. Should unknown input freshness hide GEX-based alerts or leave them visible with a “research only” state?
83. When the feed disconnects, should existing zones remain faded or be removed immediately?
84. Should the detail panel distinguish the last fetch time, option quote time, and open-interest date?
85. Should partial option-chain coverage be shown as a percentage, contract count, or plain-language warning?
86. Would a one-click explanation of “why this level exists” be useful on both the chart and scanner?
87. Should the chart show which inputs are observed, calculated, approximated, or unavailable?
88. When a calculation changes after a refresh, should its previous value be recorded in an inspectable history?
89. Should manual drawings be visually distinct from system-calculated levels?
90. Would you use an export of the chart and its source/method details to review an opportunity later?

## Preferences and acceptance

91. Which view should we perfect first: a narrow scanner-plus-chart workspace, a large single chart, or a multi-chart layout?
92. Should display choices be shared across symbols or saved separately for each symbol?
93. Should scalping and slower intraday trading have different display presets?
94. Should chart interval changes automatically adjust visible context levels or preserve a fixed selection?
95. Would you prefer one global density control or separate controls for levels, bubbles, labels, and indicators?
96. Should the app remember your last layout or always open in a clean default view?
97. Are there color combinations or small-text sizes that are difficult for you to read?
98. What specific chart interaction currently takes the most unnecessary clicks?
99. What would demonstrate success after one paper-trading session: fewer chart checks, faster decisions, fewer missed setups, or fewer misleading alerts?
100. What is the single behavior that would make you stop trusting this system even if the chart looked excellent?
