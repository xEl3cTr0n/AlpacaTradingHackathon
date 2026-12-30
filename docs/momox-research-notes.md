# MomoX playlist and Thinkorswim study map

Research date: October 4, 2026. This is a source map and a plan for later
confirmation layers. The implemented `mtf_structure_v1` scanner uses original
EMA/price-structure/RVOL criteria; it does not implement MomoX's squeeze engine
or claim to reproduce its proprietary CALL/PUT rules.

## What was accessible

The [supplied playlist](https://www.youtube.com/playlist?list=PLq8nsuGBliBGFm86UcnogxG2QiOZVbBvS)
has **258 indexed videos**. The completed caption/index pass recovered **256**,
about **206.6 hours** of timestamped material. All 256 were keyword-indexed for
EMA, squeeze, structure, Fibonacci, momentum, volume/OI, levels and confirmation.
Focused passages were examined in the game-plan, squeeze, contraction and
OI lessons below; this is not a claim that every minute of every video was watched.

The initial API collector recovered 51 transcripts, then encountered repeated
`IpBlocked` failures. On October 4, YouTube's stored site data was cleared in the
Chrome research session and the page was hard-reloaded without cached resources.
The API remained blocked. YouTube's visible browser transcript panel provided
205 additional transcripts. Each browser capture was checked for nonempty text,
ordered timestamps and a final caption within two minutes of player duration;
this detects truncated panels but does not validate auto-caption accuracy.
Page-loading failures were retried and saved caches were preserved.

**All 258 entries were checked. Two expose no public captions:**

- [85: Dec 4 Apprentice✘ Recap w/ Gaby](https://www.youtube.com/watch?v=MtsRyuaiSFQ)
- [230: Jan2 & Dec29 Apprenticeship✘- Daily recap](https://www.youtube.com/watch?v=oFZ9vBkk4dM)

Both expanded descriptions had no transcript control and the player reported
captions unavailable. They remain explicit gaps, not reviewed sources. Gemini's
earlier response said it could not access an unlisted lesson; it supplies no
trading evidence.

`scripts/research_playlist.py` provides a repeatable public-only workflow:
optional `yt-dlp` and `youtube-transcript-api`, a full playlist inventory,
timestamped topic passages, cached transcripts and a stop after repeated
access/rate failures. Raw files live under ignored `.research/momox/`; they are
not committed. The collector does not read browser cookies, sign into accounts
or download video media. Browser fallback used the visible transcript controls,
with its source method and per-video outcome in `browser-collection-log.jsonl`.

Rebuild the entire saved inventory offline with:

```sh
python3 scripts/research_playlist.py --index-only
```

This mode needs no optional dependencies or network access. It writes all 258
entries to `.research/momox/topic-index.json`, preserving collected, unavailable
and not-collected statuses. The completed readable coverage table is saved at
`.research/momox/playlist-index.md`. Never treat auto-transcribed numbers or
names as verified settings. Keyword matches locate passages for later review;
they do not recover proprietary formulas or establish strategy performance.

## Focused source index

| Lesson | Examined passage | Contribution |
| --- | --- | --- |
| [Nov 24 recap](https://www.youtube.com/watch?v=z2SQu0s-GYQ) | [1:42](https://www.youtube.com/watch?v=z2SQu0s-GYQ&t=102s), [2:39](https://www.youtube.com/watch?v=z2SQu0s-GYQ&t=159s), [12:13](https://www.youtube.com/watch?v=z2SQu0s-GYQ&t=733s), [46:12](https://www.youtube.com/watch?v=z2SQu0s-GYQ&t=2772s) | Separate daily trend, intraday retracement and local squeeze-chain context. A squeeze label alone is insufficient. |
| [Jun 16 MomoX Gameplan](https://www.youtube.com/watch?v=ke9aOPMX3oo) | [7:01](https://www.youtube.com/watch?v=ke9aOPMX3oo&t=421s), [10:13](https://www.youtube.com/watch?v=ke9aOPMX3oo&t=613s), [16:40](https://www.youtube.com/watch?v=ke9aOPMX3oo&t=1000s), [37:10](https://www.youtube.com/watch?v=ke9aOPMX3oo&t=2230s) | EMA9/21 daily bias, manually anchored 50% retracement levels, squeeze histogram/chain relationship and OI levels. |
| [Apr 28 Multi-Timeframe Squeezes Deeper](https://www.youtube.com/watch?v=4CTct1ERUVk) | [3:03](https://www.youtube.com/watch?v=4CTct1ERUVk&t=183s), [4:01](https://www.youtube.com/watch?v=4CTct1ERUVk&t=241s), [5:59](https://www.youtube.com/watch?v=4CTct1ERUVk&t=359s), [22:36](https://www.youtube.com/watch?v=4CTct1ERUVk&t=1356s), [55:06](https://www.youtube.com/watch?v=4CTct1ERUVk&t=3306s) | The chain is a custom squeeze-direction study, explicitly distinct from ADX. Histogram sign and slope differ; price and histogram can diverge. Check the squeeze state before using its direction. |
| [May 7 MTF Squeeze + Levels Deeper](https://www.youtube.com/watch?v=YJyfuTKUEXQ) | [9:19](https://www.youtube.com/watch?v=YJyfuTKUEXQ&t=559s), [10:15](https://www.youtube.com/watch?v=YJyfuTKUEXQ&t=615s), [42:11](https://www.youtube.com/watch?v=YJyfuTKUEXQ&t=2531s), [50:15](https://www.youtube.com/watch?v=YJyfuTKUEXQ&t=3015s) | EMA bias, discretionary Fibonacci anchors, Ichimoku as an equilibrium/target level, and price crossing a level before a separate local PUT signal. |
| [Jun 5 All Day Squeeze/Contraction](https://www.youtube.com/watch?v=YYCdBt7oJlo) | [21:03](https://www.youtube.com/watch?v=YYCdBt7oJlo&t=1263s), [22:46](https://www.youtube.com/watch?v=YYCdBt7oJlo&t=1366s), [37:54](https://www.youtube.com/watch?v=YYCdBt7oJlo&t=2274s), [43:08](https://www.youtube.com/watch?v=YYCdBt7oJlo&t=2588s) | A level can provide a directional map while contraction persists. Context does not itself establish a fresh trade signal. |
| [Jul 23 Highest OI Levels v2](https://www.youtube.com/watch?v=EPQMGazPja8) | [0:14](https://www.youtube.com/watch?v=EPQMGazPja8&t=14s), [0:37](https://www.youtube.com/watch?v=EPQMGazPja8&t=37s), [1:40](https://www.youtube.com/watch?v=EPQMGazPja8&t=100s), [5:06](https://www.youtube.com/watch?v=EPQMGazPja8&t=306s) | Expiry accompanies each OI level. Same-day expected-move range and levels with expiries within five days have different shading. OI intensity is another dimension. The lesson's performance assertions are unvalidated commentary. |

The older [Jan 13 MTF Squeeze Chain](https://www.youtube.com/watch?v=nGQieVt-w1g),
[Nov 18 special MOMO recap](https://www.youtube.com/watch?v=cvbs_x7yFOg),
[Nov 2 recap](https://www.youtube.com/watch?v=CQow6aR_qXI) and
[Nov 1 recap](https://www.youtube.com/watch?v=Surna2NRleA) now have cached, timestamped transcripts and remain priority sources
for focused indicator review. Their titles and keyword matches are discovery
evidence, not proof of the indicator settings discussed inside them.

## What the Thinkorswim charts reveal

Browser inspection of the Jun 16 and Apr 28 chart examples shows colored price
clouds, per-timeframe CALL/PUT labels, horizontal reference zones, several lower
oscillator panes and a compact squeeze-state strip. At the available resolution,
some custom study names and numeric arguments are too small to read reliably.
The rows below distinguish spoken explanations from visual inference.

| Element | Evidence and confidence | What is safe to implement later |
| --- | --- | --- |
| EMA9/21 trend | High: explicitly stated in Jun 16 and May 7. Cyan denotes bullish ordering in those examples. | An inspectable bias field, separate from signal activity. Current scanner already supplies that distinction. |
| Layered teal/magenta price clouds | Visual shape is clear; exact legacy periods/fill rules are not legible. | Explicitly specified public EMA ribbons after choosing and testing periods; do not identify every colored region as the same study. |
| Squeeze histogram and chain | High: Apr 28 identifies the custom chain as squeeze direction, not ADX. | Separate compression/release state, signed momentum and momentum slope. Do not make ordinary oscillator slope a perpetual CALL/PUT signal. |
| ADX | Apr 28 mentions an additional ADX study and distinguishes it from the chain. Exact legacy settings unresolved. | Optional, nondirectional trend-strength context. It cannot supply CALL versus PUT direction by itself. |
| Fibonacci 50% and golden retracement references | High: Jun 16 and May 7 explain manually selected movement anchors. Exact automatic-anchor rules unresolved. | Store the two causal anchors and level provenance. A 50% retracement label is not proof of an automatic Fibonacci algorithm. |
| Ichimoku reference/cloud | High: May 7 and Jun 5 discuss it as a dynamic equilibrium/price destination. The precise legacy component and periods are not established by those passages. | Identify and label the component explicitly. Existing Kijun26 context must not be represented as a verified clone of the custom study. |
| Highest-OI sheet/levels | High: Jul 23 describes expiry labels and distinct range/date/intensity shading. | Keep OI date, expiry and source; distinguish same-session range from expiry-horizon evidence. OI is not live trade volume or dealer-position proof. |
| Expected-move bands | High for their use as a range reference; the old video's exact calculation/capture convention is not disclosed. | Add a separately labeled session capture only with suitable real option evidence. The new contract comparison's IV-expiry move must never replace an intraday target. |
| Small CALL/PUT bubbles | Clearly visible as independent timeframe annotations. Trigger formulas are unresolved. | The implemented chart uses independent research events with compact labels and closed-bar timestamps, without calling them MomoX fires. |

For the public TTM reference, Schwab documents Bollinger/Keltner compression and
a smoothed momentum histogram, with tunable inputs. That establishes a public
baseline, not the legacy MomoX custom formula.
[Thinkorswim TTM_Squeeze reference](https://toslc.thinkorswim.com/center/reference/Tech-Indicators/studies-library/T-U/TTM-Squeeze.html).

## Newer public guide: useful, but a different version

The [MomoX3 app guide](https://www.momox.io/app-guide) identifies EMA-based
timeframe clouds; EMA9/21 bias; a separate squeeze stack and momentum wave;
Ichimoku projections; stochastic/reversal markers; and dated high-OI walls.
It describes expected-move captures at the open and later session times.
These descriptions help identify families of visuals. They do not establish
every input or the proprietary trigger math used in the older recordings.

The [creator's current overview](https://www.momox.io/) orders its framework as
trend, price action, market structure, targets, then buy signals. That supports
the architectural decision to treat a bubble as the last piece of evidence,
with its prerequisites inspectable. Commercial performance claims are not
validation of this repository's rules.

## Next confirmation-layer plan

1. Specify a public squeeze research model in its own versioned profile. Keep
   compression, release, signed histogram and slope as separate fields; allow
   OFF compression to coexist with a directional EMA bias. Test with deterministic
   OHLC fixtures and published definitions before considering any alert change.
2. Add causal level provenance: previous-session structure, confirmed swings,
   identified Ichimoku components and user-specified Fibonacci anchors. Require
   known obstacle room; do not turn an unreadable cloud into an invented formula.
3. Add a distinct session options-range capture and dated OI-level layer when
   data supports them. Keep the new 2–7 / 8–21 DTE reference comparison separate.
4. Validate each added layer on untouched sessions and report coverage, latency,
   alert frequency, invalidations and forward underlying outcomes. Separately
   test option quotes, spread friction and fills before discussing profitability.
5. Keep the scanner as the discovery/attention board. TradingView can later
   mirror a price-based profile and its timeframe labels; chain evidence, broker
   data and execution policy remain separate services. Do not silently switch
   engines between the scanner and chart.

No additional squeeze, stochastic, Fibonacci or ADX confirmation engine is
enabled by this research document. Existing paper-entry and managed-exit DTE
policy is unchanged.
