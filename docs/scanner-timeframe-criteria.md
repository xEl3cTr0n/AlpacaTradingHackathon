# Timeframe signal criteria and alignment

Research profile, October 4, 2026. The EMA/structure/RVOL defaults below are
implemented as `mtf_structure_v1`; they are unvalidated trading hypotheses.
Additional squeeze and indicator confirmations remain planned. This supersedes
the signal/alignment interpretation in the first tile preview. The execution
scanner, paper-entry DTE rules, Risk Agent and managed exits remain unchanged.

## What the video actually supports

Reviewed the linked video's description and selected timestamped YouTube
transcript passages, not all 258 playlist videos or every minute of this recap:
[Nov24 Apprentice X Mon SPY Recap/Insights w Clark, Trading Alphas](https://www.youtube.com/watch?v=z2SQu0s-GYQ).

Gemini was opened in a new Chrome tab and asked to analyze the URL. Its response
said the video was inaccessible because of access restrictions. The video is
marked unlisted on YouTube. Direct YouTube transcript review supplied the
evidence below; Gemini's refusal is not a video summary. A follow-up attempt to
submit verified notes was interrupted by browser control changes and was not
verified as submitted. No account connection is needed for the proposed design.

| Video passage | Observed teaching | Design implication (our inference) |
| --- | --- | --- |
| [1:42–2:30](https://www.youtube.com/watch?v=z2SQu0s-GYQ&t=102s) | Daily bearish context comes from EMA9 below EMA21. | Trend context and a fresh PUT setup need separate fields. |
| [2:39–4:59](https://www.youtube.com/watch?v=z2SQu0s-GYQ&t=159s) | Intraday higher lows may be a retracement inside a bearish daily trend. | A CALL can coexist with a bearish daily backdrop; label the backdrop explicitly. |
| [5:14–7:53](https://www.youtube.com/watch?v=z2SQu0s-GYQ&t=314s) | Retracement zones supply possible price destinations. | Check room to the next obstacle before alerting; do not infer certainty. |
| [12:13–15:10](https://www.youtube.com/watch?v=z2SQu0s-GYQ&t=733s) | Squeeze rows cover 5m/15m/30m/1h; price structure matters. | Compression alone is not a directional signal. |
| [21:20–25:38](https://www.youtube.com/watch?v=z2SQu0s-GYQ&t=1280s) | Higher lows, prior-high breaks and two-way contraction are discussed. | Separate forming structure from confirmed expansion. |
| [39:33](https://www.youtube.com/watch?v=z2SQu0s-GYQ&t=2373s), [46:12–47:48](https://www.youtube.com/watch?v=z2SQu0s-GYQ&t=2772s) | Entry signals follow context; a squeeze alone can mislead. | Confirmation needs price evidence and timeframe context. |

These passages do not supply a complete proprietary MomoX formula, a validated
per-interval threshold table, or an alert-lifetime specification. Do not turn
the author's frequency/return claims into measured probabilities. The public
[MomoX description](https://www.tradingalphas.com/pages/momox) explains its use of
multi-timeframe momentum but does not publish reproducible equations. The
numeric rules below are our original, testable research hypotheses.

## State model: a timeframe need not take a side

Store three separate readings per timeframe:

1. **Setup:** `off`, `developing_call`, `developing_put`, `confirmed_call`,
   or `confirmed_put`. Each confirmed event separately records active, expired,
   invalidated or target-reached validity. Only a still-valid confirmed event
   lights a solid CALL/PUT badge. Merely being above/below an EMA does not.
2. **Background bias:** `bullish`, `bearish`, or `neutral`, with source bar,
   evidence and timestamp. A supportive bias can exist while setup is OFF.
3. **Data health:** `ready`, `warming`, `missing`, or `stale`. Missing/stale data
   is UNKNOWN, never OFF or neutral. A forming higher bar does not make its
   previous completed reading stale.

Each event carries a direction; alignment is calculated relative to that event,
not an intrinsic permanent label for the stock. CALL is not the logical negation
of PUT: both sets of predicates can be false. Never manufacture an opposite
signal to fill a badge. Do not hide a real opposite event to make tiles agree.

| Other timeframe reading | Relationship to a CALL event |
| --- | --- |
| Valid confirmed CALL | Active alignment |
| OFF, with bullish bias | Supporting context; signal remains OFF |
| OFF, with neutral bias | Inactive; no vote |
| OFF, with bearish bias | Opposing background; no active PUT signal |
| Developing PUT | Developing opposition; not confirmed conflict |
| Valid confirmed PUT | Active conflict |
| Stale/missing/warming | Unknown; excluded from alignment counts |

Reverse the direction for a PUT event. Display separate counts, such as
`2 active aligned · 1 supporting · 5 off`; never turn inactive or unknown
timeframes into votes. This counts strongly correlated observations, not
independent statistical confirmations or a success probability.

## Original research profile: closed-bar structure plus momentum

Version this profile as `mtf_structure_v1`. Keep the existing EMA18/50 execution
profile intact, and show any legacy score separately with its own methodology.
Do not reuse its daily percent-slope normalization or 0.55 threshold as an
all-timeframe classifier. The new profile uses EMA9/21 to reflect the video’s
publicly stated trend context; this is an adaptation, not a MomoX replication.

Common calculations use valid regular-session OHLCV only, at least 60 completed
bars per interval, Wilder ATR14, and EMA9/21 on closes. Zero/nonfinite
ATR, invalid OHLC, or insufficient history yields UNKNOWN. The older diagnostic
uses a mean of true ranges; distinguish that from this profile's Wilder ATR.

For a bullish background, require EMA9 above EMA21 by the interval's minimum
ATR-normalized separation, EMA9 rising by at least 0.10 ATR over three completed
bars, and close above EMA21. Bearish is the sign-reversed condition. Otherwise
background is neutral. These deadbands suppress tiny EMA differences. Evaluate
each interval independently; daily bias does not determine its intraday side.

A **confirmed CALL** requires all of the following local evidence:

- Bullish local background and a completed close in the upper 30%
  of that candle's high-low range. A zero-range candle cannot qualify. Mirror
  these conditions for PUT: bearish background, bottom 30%.
- One of two identified price events. **Breakout:** close exceeds the maximum
  high of the previous 20 completed bars by at least max(price tick, 0.10 ATR).
  **Pullback reclaim:** within the previous three completed bars price touched
  EMA9, the preceding close was at/below its EMA9, and the confirming close is
  above both EMA9 and the preceding candle's high plus the same buffer. The
  current low must remain above the pre-existing structural invalidation.
  Mirror lows, inequalities and reclaim direction for PUT. Thresholds, ATR,
  EMA touch references and invalidation for a candidate are computed and frozen
  before its confirmation bar; latest closed EMA and candle location assess directional strength.
- Volume passes the interval-specific RVOL floor below. Intraday RVOL compares
  that session-offset bar with the median of the same offset and actual duration
  in the previous 20 sessions; require at least ten valid comparable samples.
  Daily RVOL uses the prior 20 completed sessions, excluding the confirming
  session. Use one provider consistently. Partial-market RVOL remains labeled.
- The structural trade map has a positive risk distance and valid positive
  prices. Missing required evidence fails confirmation; return the reason.

**Developing** means an identified price event is approaching its trigger within
0.25 ATR with local directional background on a completed bar. Incomplete bars
are context only. It is an outlined candidate, quiet, never a
confirmed marker. It becomes OFF if the candidate conditions disappear; do not
backfill intrabar developing history from OHLC alone. RSI is removed from this active profile as of October 22, 2026; no RSI gate or overbought/oversold marks are used. This change is not evidence of profitability.

Compression/CHOP is supporting research evidence, not an entry on its own.
Continue exposing the existing CHOP reading; reserve additional squeeze,
Fibonacci, VWAP and proprietary-indicator confirmations for later. Do not call
CHOP an exact implementation of the video's squeeze study. ATR scales distances
but supplies no direction, consistent with [Fidelity's ATR definition](https://www.fidelity.com/learning-center/trading-investing/technical-analysis/technical-indicator-guide/atr).

## Interval roles and initial thresholds

Every row can independently generate a chart event. The role controls alerting,
not whether its confirmed bubble is drawn. A higher interval need not produce
a same-direction entry event: its ready, completed supportive bias is enough
for context. All thresholds are fixed research defaults to validate, not claimed
optimal settings. CALL/PUT use symmetric numeric thresholds.

| Interval | Primary role | Minimum EMA gap / ATR | Minimum RVOL | Required supporting bias for a day-trade popup | Additional context |
| --- | --- | --- | --- | --- | --- |
| 1m | Precise entry timing; strict noise filter | 0.15 | 1.50 | 5m **and** 15m | 30m backdrop |
| 5m | Main day-trading setup | 0.15 | 1.20 | 15m | 30m backdrop |
| 15m | Intraday continuation/expansion | 0.15 | 1.10 | 30m **and** 1h | 2h backdrop |
| 30m | Session structure and larger moves | 0.20 | 1.10 | 1h | 2h backdrop |
| 1h | Broader intraday structure | 0.20 | 1.00 | Quiet by default | 2h anchor, 4h backdrop |
| 2h | Session-scale structure | 0.20 | 1.00 | Quiet by default | 4h anchor, daily backdrop |
| 4h | Larger structure/context | 0.20 | 1.00 | Quiet by default | Daily backdrop |
| 1D | Prior completed session context | 0.20 | 1.00 | Quiet by default | No weekly dependency in this release |

1m/5m/15m/30m events remain confirmed local events if their higher context fails;
their tiles/bubbles show them quietly with an explanatory alignment state.
Missing or neutral required bias means `waiting_for_context`, not active conflict.
An opposite bias in a required anchor means `countertrend_to_anchor`. A farther
backdrop with opposite bias means `retracement_context`. An opposite live event
anywhere in the configured chain means `active_conflict`. No voting majority
can override the distinction.

Popup policy: fresh local confirmation + required supportive biases + no
opposite live event in the listed supporting/context chain + usable trade map.
Farther background opposition without an actual opposing event does not alone
block an otherwise aligned intraday popup; include the retracement label and
the next known obstacle. Unknown farther context blocks popups until available.
SPY/sector agreement is evidence for later ranking, not an invented mandatory
entry signal. It never changes the unchanged execution council's policy.

An OFF 15m with bullish bias can support a 5m CALL. A neutral 15m cannot. This
avoids both requiring three simultaneous crosses and interpreting silence as
agreement. Evaluate all affected intervals at a timestamp before emitting
coalesced notifications so coincident closes use a consistent snapshot.

## Timing, validity and the trade map

- Session-open anchors: 5m first closes 09:35, 15m 09:45, 30m 10:00, 1h 10:30,
  2h 11:30, 4h 13:30 ET on a normal session. Daily completes 16:00. Respect the
  exchange calendar. Until the first new completed bar, previous-session bias
  may be labeled carried context; the opening 1m/5m popups wait for current-session
  required anchors. A new large-timeframe signal need not exist at the open.
- Retain truncated final hourly bars with their actual duration for chart/data
  inspection. They cannot generate a new confirmed signal in this profile;
  comparable-duration volume history is insufficient and close-time day-trade
  alerts provide little usable time. Previous full-bar context remains visible.
- A confirmed intraday event stays ON for the next three completed bars of its
  own interval, bounded by session end. Count expiry by scheduled completed
  interval boundaries, even if a bar is missing; missing data also marks health
  UNKNOWN and suppresses alerts. OFF at session end, with its historic bubble
  retained. Daily events are quiet historical/context events; their current
  validity lasts at most three completed daily sessions, explicitly labeled.
- Stop ON earlier if a subsequent OHLC bar touches the fixed invalidation or
  target 2, a completed close loses EMA21 in the opposite direction, or a new
  opposite setup confirms. Record the exact reason; never delete the historic
  event. If both target and invalidation occur in one OHLC bar, ordering is
  ambiguous; expire it and conservatively use invalidation for outcome research.
- Do not mint another event for the same continuing setup each poll/bar.
  Rearm after expiry/invalidation plus a new identified pullback, or a new
  breakout beyond a separately frozen 20-bar level; impose three own-bar minimum
  spacing between new events. An opposite event invalidates the old one.
- Local confirmation is distinct from `alignment_as_of` and `alert_ready_at`.
  Higher context becoming supportive may light an alignment label later without
  moving the bubble backwards. It can alert only while the event is at most
  one own interval old, still valid, and not already notified; never on initial
  load/reconnect. A new event initially known after that deadline stays quiet.
- New day-trade popups require at least 45 minutes left in the regular session.
  This is a research notification cutoff, not an order deadline or forced exit.
- Freeze trigger, invalidation and target 1/2 at confirmation. Use the most
  recent causally confirmed swing (two bars left, two right) available before
  the confirming bar, or the preceding five-bar extreme if no swing is available;
  add a max(tick, 0.10 ATR) buffer beyond it. Never move the stop closer merely
  to manufacture a better reward/risk ratio. Maps with risk outside 0.25–2.0 ATR
  remain research evidence but do not qualify for popup. Targets are 1R and 2R
  underlying references, not promised fills or option-premium returns.
- Also report the nearest known obstacle in the intended direction from prior
  session high/low and causally confirmed 30m/1h swings. A known obstacle before
  1.5R blocks popup (`insufficient_room`); missing obstacle history means UNKNOWN,
  not unlimited runway. Daily expected move and option-expiry expected move
  must be separate labeled quantities and cannot replace the intraday map.

Completed higher bars become available only at their close, consistent with
[TradingView's timeframe-close guidance](https://in.tradingview.com/support/solutions/43000591555-leveraging-multi-timeframe-analysis/)
and [repainting documentation](https://www.tradingview.com/pine-script-docs/concepts/repainting/).
Source start/end, confirmation availability, received-at, alignment-evaluated-at
and snapshot-evaluated-at are recorded separately. A future event stream will
also need sequence numbers. A delayed bar does not authorize a backdated alert.

## Tile and chart implications

The eight badges primarily show **setup activity**. Solid arrow = valid confirmed
CALL/PUT; outlined arrow = developing; `off` = ready but no active event; `?` =
unknown data; expired events appear in details rather than as active arrows.
Hover/focus/tap exposes background bias independently. Use compact alignment
text below the badges; do not color every inactive timeframe red or green.

Example: 1m CALL, 5m CALL, 15m OFF with bullish bias, 30m OFF, 1h OFF, 2h OFF,
4h OFF, daily OFF with bearish bias. Tile reads `CALL · 2 active aligned · 15m
supporting · daily retracement context`. It does not show a daily PUT bubble
unless a daily PUT event actually confirmed. If 15m instead has a live PUT,
show `Active conflict: 15m` and suppress the lower-chain popup.

Chart labels continue to cover all eight intervals independently and stack
above/below the same candle. They depict newly confirmed events, not background
bias, compression or every ON-state refresh. Historical opposite bubbles may
remain after their events are OFF; hover identifies their current validity.
The original mixed-direction preview was a marker-layout stress test, not a
realistic statement that every stock always has opposing signals.

## Validation required before implementation acceptance

Backend fixtures must cover bullish/bearish symmetry, flat/near-equal EMAs,
OFF versus neutral versus unknown, forming bars, tick buffers, prior-only level
construction, causal swings, zero ATR/range, same-offset RVOL minimum samples,
truncated bars, scheduled expiry across gaps, simultaneous closes, late delivery,
opposite event invalidation and first-current-session anchor warm-up. Confirm
that EMA bias alone produces no event and opposite background alone produces no
PUT/CALL marker. Test all eight interval clocks, session calendars and daily TTL.

Frontend tests must show OFF badges with supportive bias in details, active
conflict versus retracement text, accurate counts, no stale/developing alerts,
event stability, independent stacked bubbles and late alignment without moving
the origin marker. Keep research quote/horizon and execution-boundary regressions
from the parent plan, including refusal to execute 2–6 DTE contracts.

Replay the fixed profile on a representative liquid stock/ETF sample and then
untouched later sessions. Report alerts per stock/hour, false breakout rate,
time to 1R/2R/invalidation, maximum adverse excursion, invalidation-before-target
rate, missing/stale coverage and additional delay from each alignment gate.
Separate timeframe, pattern, time of day, trend/retracement context and provider.
Include conservative spread/slippage estimates and ambiguous-bar handling;
underlying outcomes are not options profitability. Compare with the unchanged
legacy profile and a local-only baseline. Tune on training periods only, record
every version, and reserve later periods for validation. No claim of a low-chart-
attention trading edge follows from the video or these proposed thresholds.
