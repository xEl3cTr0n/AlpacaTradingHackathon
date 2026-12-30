# Automatic research board: operation and execution boundary

Open **Trade → Scanner**. The [swing view](swing-replay.md) loads daily history first. Intraday requests all eight intervals. Active setups are the default view; **All
discovered names** includes OFF and unknown readings. The rail starts at 380px,
has a 340–440px width control, and expands to two tile columns on a wide screen.
Selecting a frame opens its evidence. **Enable sound** once in the tab for new,
qualified research setups; first-load/reconnect history is not replayed.

The chart supports 1m/5m/15m/30m/1h/2h/4h/daily regular-session candles. It draws
independent timeframe labels above PUT candles and below CALL candles, stacks
same-candle labels, and offers hover, click and a keyboard-accessible event list.
Confirmation maps to a completed display candle's close, never an earlier open.
Changing display intervals does not combine the originating research events.
Historical events remain labeled; current validity is separate. The research
workspace's EMA display is 9/21; the legacy scanner keeps its existing 18/50 rules.

## Data and coverage

`GET /api/v1/scanner/opportunities` returns `OpportunityBoard` using
`mtf_structure_v1`. Discovery uses active, tradable, optionable-listed US assets,
excluding OTC, a $5 price floor and $100m mean completed 20-session dollar-volume
floor. Qualified major ETFs receive reserved slots; the universe is capped at
100. `has_options` is a hint, not proof of a usable listed contract.

Alpaca's paper calendar supplies holidays, early closes and NY session anchors.
Warm-up fetches completed daily history, 36 calendar days of minute bars and
110 days of 15-minute bars in bounded batches. Each interval needs at least
60 bars plus comparable-time RVOL samples. Invalid/gapped or truncated bars are
context only. A shorter last session segment is not silently treated as a full
1h/2h/4h confirmation; it can show MISSING on that interval. IEX volume is partial
market evidence, so coverage and thresholds require validation before practical
use. Demo mode is explicitly synthetic and uses a weekday-only test calendar.

Snapshot demand is 15s while the page is visible. Upstream warm-up can take
longer; this is not a 15s end-to-end latency guarantee. Updates stop after five
minutes without demand and pause outside regular sessions once history is ready.
Browser visibility/offline transitions rebaseline notifications. Credential-hash
cache keys, at most eight isolated boards, two background jobs, pagination
budgets, retries and original timestamps limit work and expose missing evidence.
No always-on unattended scanner is provided in this release.

## Horizon evidence

`GET /api/v1/scanner/options-horizons?symbol=...` accepts the existing research
list or a currently discovered name. A separate provider method reads inclusive
2–7 and 8–21 DTE buckets. Reference selection is metadata-based: common expiry
nearest 7/14 DTE, earlier tie; shared strike nearest spot, lower tie. Missing
pairs and failed buckets stay unavailable; good quotes cannot move the reference
to a different expiry or strike. The source is explicitly Alpaca **indicative**
options plus dated contract OI, not an executable consolidated quote guarantee.

Expanding the selected ticker’s volatility section requests a comparison. The scanner no longer prefetches option quotes for other tiles. The backend shares concurrent reads by credential and symbol. Cache TTL is 30s and capacity 128 entries. Quote age is
recomputed from original timestamps in the frontend every five seconds.

The card exposes bid/ask, two-sided sizes, midpoint reference, spread, OI/date,
IV/Greeks, unknown volume where not supplied, and IV-scaled expiry magnitude.
Quotes older than 30s are stale research evidence. Missing/future/crossed/zero
quotes and unknown OI/IV remain diagnostics. Neither liquidity diagnostics nor
the word “fresh” means paper-entry approval. Calendar DTE is measured in New
York. Same-session hold intent is independent of option expiration.

## Hard execution boundary

Both new responses serialize `research_only: true` and
`execution_eligible: false`. A `SignalEvent.alert_eligible` value authorizes only
a research attention cue, never a trade. The original `alert_ready_at` timestamp
is retained for audit while current eligibility can turn off.

No new event or horizon pair enters the voting council, Risk Agent, order sizing,
worker candidate selection, ticket-leg selection or broker submission. Existing
manual paper entries remain **7–60 DTE**, index swing/CLI XSP targets remain
**21–45 DTE** where applicable, and existing option-chain selection remains
7–60 DTE. **2–6 DTE evidence cannot become an executable contract.** Managed
exits retain the 1-DTE short-dated/7-DTE swing cutoffs and entry-day guard.
Account/operator checks and explicit paper-order confirmation remain intact.

Trigger, invalidation and 1R/2R maps are underlying-price research references.
Midpoints are not fills; expiry moves are not intraday targets; these hypotheses
do not supply calibrated success probabilities. Additional MomoX-inspired
confirmation layers remain planned, not enabled. Robinhood/Webull and a
TradingView Pine mirror are future adapters; no new broker connection is needed.

## Verification scope

Backend regression tests cover exchange anchoring/DST/early close, gaps/invalid
OHLC, RVOL samples, OFF bias versus active conflicts, unknown anchors, stable
closed-bar events, calendar expiry, discovery ranking, cache isolation,
pagination, horizon selection, partial/quote/IV failures and read-only API
boundaries. Manual paper-entry regression tests include 2/6/7/21/60/61 DTE;
existing managed-exit tests cover the unchanged cutoff and entry-day guard.

Frontend helper tests cover freshness ageing, baseline/deduplicated/coalesced
notifications, eligibility suppression, all-eight independent stacks, mixed
sides, forming/missing/non-backdated mapping, historical labels and interval
preferences. Canvas checks retain all eight labels at the pane edge, expose each
hit target and exclude off-screen events from autoscale. Horizon job tests verify
capacity is released after an HTTP waiter times out, including provider failure.
Browser checks use synthetic data to inspect discovery, width/
expand controls, interval switching, marker/evidence interaction and unavailable
horizons. Synthetic checks do not validate live data entitlements, fill quality,
intraday latency or profitability. Full backend pytest and frontend test/lint/
build are the acceptance checks; screenshots must label demo data accordingly.

October 4 acceptance run: **269 backend tests passed; 40 frontend tests passed;
frontend lint and production build passed; modified backend Ruff checks passed.**
The browser demo discovered and warmed 39 names, opened the correct evidence
from a candle bubble, and showed unavailable options evidence explicitly. No
live-data or broker-connection validation was performed.

## Timing the board with Alpaca

Run `backend/.venv/bin/python scripts/benchmark_alpaca_board.py` from the project root with Alpaca paper credentials configured. This makes actual IEX history requests. Allow several minutes for the initial download and avoid running a second scan on the same account at the same time.

The standalone benchmark prints the normal selection count, then relaxes the dollar-volume floor only for its own process to fill the 100 slots. It retains the price and history requirements and the ETF reserves. The production floor stays at $100 million. A result requires at least one ready timeframe on each name, and the benchmark rejects a partial board. It runs one cold refresh followed by five immediate refreshes. Outside regular hours this forces calls that the dashboard normally skips. It includes discovery, network, bar parsing, scanner calculations and snapshot publication. It excludes browser rendering and the separate on-demand option enrichment.

The board overlaps up to three independent downloads through a shared paced client. On a new session it prioritizes two names, then loads groups of ten. The most recent bars are combined into two interval requests when all symbols have sufficiently aligned histories. Each request can still require multiple pages. The chart and scanner use regular sessions, so the adapter skips out-of-session intraday rows when the exchange calendar is available.
