# RegimeShift AI

An explainable, regime-adaptive options trading agent built for the Alpaca AI
Trading Agents Hackathon. It combines deterministic market-regime detection,
specialized evidence agents, a hard risk gate, and an operator dashboard.

> This software is an educational paper-trading prototype, not investment
> advice. Paper execution is locked by default.

## What works now

- Two-axis market regime classification: direction × volatility.
- Macro, Technical, Options Microstructure, Swing, Research, Rotation, Bull,
  Bear, and Risk outputs.
- Explicit multi-agent proposal voting followed by a separate deterministic Risk gate.
- Live Alpaca option-chain GEX, gamma concentration, and professor-supplied
  call/put wall, trapdoor, directional-bias, key-gamma, key-delta, and hedge-wall levels.
- Three-layer state engine: FRED GDP/CPI macro QUAD, ETF/security bottom-up
  quadrant, and options MOOD/VIBE research proxy.
- Selectable 1/5/10-second Alpaca IEX tape refresh with pause and manual refresh.
- Defined-risk strategy selection with a first-class `NO_TRADE` decision.
- XSP index-option debit spreads driven by SPY swing breakouts; DJX is excluded by validation.
- A 24-name, 15-minute large-cap scanner for liquid equity-option candidates,
  ranked by 18 EMA crosses, prior-session daily trend, SPY alignment, relative
  strength, and volume.
- An inspectable five-session potential-move thesis for every scanner row with
  separate range and direction scores, trigger, target, invalidation, support,
  conflict, and source methodology. Research-only trend-efficiency,
  volatility-expansion, and overnight-gap gauges add context without changing
  a vote, risk decision, or execution eligibility.
- On-demand Alpaca options confirmation for the lead setup: near-ATM IV expiry
  move, call-plus-put midpoint, quote width, open interest, GEX regime, and walls.
- Live Alpaca-only dashboard data with an explicit unavailable state; synthetic
  fallback values are never shown to production users.
- Alpaca stock-bar and news adapters for paper-account credentials.
- Responsive chart terminal using TradingView Lightweight Charts over Alpaca
  OHLCV bars, with 1m/5m/15m/1D candles, volume, EMA 18/50, and strategy levels.
- Portfolio command center with Alpaca paper P&L, positions, and recent orders.
- Interactive Strategy Lab for mode, risk budget, confidence, and expiration controls.
- Operator-token-protected manual paper ticket with a live 10-contract Alpaca
  call/put chain, ITM/OTM and expiry controls, and one-lot debit-spread execution.
- Agent Ops view showing the decision pipeline and API/MCP/CLI connection state.
- Backtesting workspace with dated train/holdout results from Alpaca historical bars.
- Portable JSON decision receipts containing the full council vote, deterministic
  risk-gate result, policy inputs, market provenance, and Alpaca tool evidence.

## Quick start

Requirements: Python 3.11+ and Node.js 20+.

```bash
cp .env.example .env

cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
uvicorn regimeshift.main:app --reload
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). API documentation is at
[http://localhost:8000/docs](http://localhost:8000/docs).

On Windows, install Python and Node once with
`winget install -e --id Python.Python.3.12` and
`winget install -e --id OpenJS.NodeJS.LTS`, then open a new PowerShell window.
In `backend`, create the virtualenv with `py -3.12 -m venv .venv` and
`.\.venv\Scripts\python -m pip install -e ".[dev]"`. Run `npm.cmd install`
in `frontend`, then start both servers from the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1         # Alpaca keys from .env
powershell -ExecutionPolicy Bypass -File .\run.ps1 -Demo   # no keys: labelled demo data
```

Without Alpaca keys, `./run.sh --demo` (or `.\run.ps1 -Demo`) serves
deterministic demo data that the UI labels as such. Production builds refuse it.

If a dev server was running while `npm run build` rewrote `.next`, stop it with
`Ctrl+C` and restart `npm run dev`; a stale Next process may otherwise hang.

## Connect Alpaca

Put your paper credentials in the root `.env`, then set:

```dotenv
MARKET_DATA_MODE=alpaca
ALPACA_API_KEY=your_paper_key
ALPACA_SECRET_KEY=your_paper_secret
```

The backend reads historical bars and recent news. Order execution is available
through the paper-only CLI runner and the separately locked manual MLeg endpoint.

### Trade criteria

A directional autonomous trade needs a completed 18 EMA crossover or validated
swing breakout, daily 18/50 symbol-trend alignment, at least $100M of average
daily dollar volume, relative-strength/volume conviction, council quorum and
weighted approval, live quote/liquidity checks, and deterministic Risk approval.
SPY and sector direction are advisory council evidence for the intraday scanner,
not duplicate hard vetoes. Production needs three supporting votes; the
backtested half-size exploration tier needs two, no more than one opponent, and
the same quorum and weighted threshold. The GEX lane adds three structure rules:
missing or low-quality chain data fails production closed and holds exploration
to $500; negative gamma reduces maximum position loss to $500; and gamma concentration at or above
60% requires a confirmed breakout before chasing direction. `NO_TRADE` remains
a normal result. The normal paper budget is the lower of 1% of modeled equity
or $1,000. A managed exit triggers near a 50% loss, but the Risk Agent reserves
the full debit because option stops can slip or gap.

The microstructure calculation follows the formulas explicitly published in
Professor Ninh D. Nguyen's supplied materials: signed GEX is
`± gamma × open interest × 100 × spot`, and Gamma Concentration is the share of
`gamma × open interest` within ±2% of spot. Alpaca supplies chain Greeks and
contract open interest for this lane. GEX+, GIV, CR(x), GRIP, and REPH are not
fabricated: GEX+ requires vanna, while GRIP/REPH need the missing formula or
graphic. Professor sources remain external research inputs; the large historical
files are not committed.

The Python gamma-profile module also ports the scoring rules supplied in the
professor's `modGammaProfile` VBA: call/put walls, directional bias, put
trapdoor, key gamma, key delta, and hedge wall. These values are chart overlays
and inspectable research evidence only. They do not bypass council voting or
the deterministic Risk gate.

### Chart terminal and manual option chain

`GET /api/v1/chart` returns Alpaca stock bars for `1Min`, `5Min`, `15Min`, or
`1Day`. The client renders at most 300 visible candles with the open-source
TradingView Lightweight Charts package and keeps a recent-OHLC table available
for keyboard and assistive-technology users. TradingView supplies rendering;
all price data still comes from Alpaca.

`GET /api/v1/options/chain` returns up to ten nearest-strike Alpaca option
contracts for the chosen call/put, ITM/OTM, and expiry filters. Selecting two
rows builds one valid vertical spread; it does not submit ten contracts. A
preview must pass structure, quote, liquidity, and maximum-loss checks before
the existing token plus `PAPER` confirmation can submit an Alpaca paper order.

The supplied workbook's cached 2005–2026 series was checked independently with
`scripts/backtest_professor_gex.py`. On its chronological 30% holdout, GEX had a
−0.481 correlation with 5-session forward realized volatility, and negative-GEX
days had 1.934× the average realized volatility of positive-GEX days. See
`docs/professor-gex-validation.json`. This validates a volatility-risk overlay,
not a directional entry signal or option P&L strategy.

### Three-layer regime hierarchy

1. **Top-down Macro QUAD I–IV:** real GDP YoY acceleration versus the prior
   quarter and CPI YoY acceleration versus three months earlier, sourced from
   FRED `GDPC1` and `CPIAUCSL`. It is cached for six hours because macro data is
   monthly/quarterly, not tick data.
2. **Bottom-up Quad 1–4:** security trend plus weighted 1M/3M sector-ETF breadth.
   Quad 1 is broad risk-on, Quad 2 a narrow advance, Quad 3 broad risk-off, and
   Quad 4 rotation/repair. It updates on a full agent run.
3. **Options MOOD/VIBE:** an explicitly labeled research proxy that maps GEX,
   GMC, bottom-up state, and RSI into Volatility, Indifference, BTFD, or
   Euphoria. Its confidence is capped while contract volume/NOPE, vanna/GEX+,
   charm/CHR, and REPH are unavailable.

The dashboard refresh selector changes only the lightweight Alpaca price/quote
tape. Recomputing FRED history, sector history, news, and thousands of option
contracts every second would create noise and exhaust shared API limits.

```bash
python3 scripts/backtest_professor_gex.py /path/to/GEX_NN_Copy.xlsm
```

### Alpaca MCP server

The repository includes project-scoped MCP configuration for Claude Code in
`.mcp.json` and Gemini CLI in `.gemini/settings.json`. Both configurations run
the official `alpaca-mcp-server` through `scripts/run-alpaca-mcp.sh`. The
launcher reads only the required credentials from the ignored root `.env` and
forces paper trading. The committed configuration intentionally excludes
Alpaca's `account`, `trading`, `watchlists`, and `locates` toolsets so an MCP
client cannot mutate account configuration or bypass the deterministic Risk
Agent. Account telemetry is read separately through the constrained CLI/API.

Install `uv` if neither `uvx --version` nor `backend/.venv/bin/uvx --version`
works. Restart either client after changing MCP configuration, then verify that
the `alpaca` server is connected. Keep `ALPACA_MCP_ENABLED=true` in the root
`.env` so the dashboard reports the configured integration.

GPT can use the same local stdio MCP server through the OpenAI Agents SDK. Its
tool surface remains read-only, its result is schema-validated, and it receives
only one advisory council vote; order authorization stays with deterministic
policy and Risk. Add `OPENAI_API_KEY` to the ignored `.env`, then run:

```bash
backend/.venv/bin/pip install -e 'backend[agents]'
backend/.venv/bin/python scripts/gpt_mcp_research.py SPY
```

Set `ENABLE_GPT_MCP_RESEARCH=true` to attach that advisory to qualified scanner
reviews. For GitHub Actions, add `OPENAI_API_KEY` as a repository secret and the
same enable flag as a repository variable. If GPT or MCP fails, the receipt
records the error and the deterministic pipeline continues without that vote.

### Alpaca CLI autonomy runner

Install the pinned official Alpaca CLI binary into the ignored project-local
tool directory, then verify the paper account:

```bash
scripts/install-alpaca-cli.sh
scripts/run-alpaca-cli.sh account get --quiet
```

Run the full agent, council vote, Risk gate, XSP contract discovery, quote
liquidity check, and CLI order dry-run:

```bash
backend/.venv/bin/python scripts/autonomy_runner.py --symbol SPY
```

Actual submission requires both `ENABLE_PAPER_ORDERS=true` in the ignored local
`.env` and the explicit `--execute` flag. The adapter always exports
`ALPACA_LIVE_TRADE=false`; it supports only one-lot, defined-risk XSP or
scanner-universe debit spreads and cannot route to a live account.

### Large-cap options scanner

The dashboard Scanner workspace performs a read-only pass over 24 large-cap
stocks using completed 15-minute bars. A candidate is actionable only when
price crosses the intraday 18 EMA, its prior-session daily 18/50 trend agrees,
20-session dollar volume exceeds $100M, and composite
conviction is at least 55%. Signals at 60%+ are production candidates; the
55–60% exploration tier has a deterministic $500 half-size maximum-loss cap and a
separate execution lock. Live runs compare every cross with the current UTC
evaluation time; crosses older than 90 minutes become watch-only even when
Alpaca has not published a new session bar yet. SPY
and sector context remain council votes. The CLI then checks bid/ask width and at least 50 open
contracts on both equity-option legs.

Each ranked row also carries a five-session potential-move thesis. Range size is
the larger of ATR(14) and realized-volatility estimates from completed Alpaca
daily bars. Direction remains a separate signed score so bullish conviction
cannot inflate the magnitude forecast. The result is explicitly labeled as a
historical statistical range, not an options-implied move. Alpaca option IV,
GEX, liquidity, and news join only during the deeper council review.

The Scanner's **Load options context** control performs a read-only Alpaca
request for the selected setup. It compares near-ATM IV and call-plus-put
midpoints, then shows quote quality and the GEX map. This context is structured
evidence only: it cannot vote, size, or authorize a paper order. Quote provenance
is labeled conservatively because accounts without OPRA may receive indicative
Alpaca options snapshots.

Every ranked row has a keyboard-accessible **Inspect** action, including
watch-only rows. Selecting a row updates its statistical thesis and allows an
on-demand options read. The separate council action remains disabled unless the
scanner's deterministic entry gates pass. **Run council** calls the dedicated
`/api/v1/scanner/evaluate` endpoint, which recomputes the signal from current
Alpaca bars server-side before attaching it to the voting pipeline. Client data
cannot forge scanner authorization. The response also applies the frozen
timeframe/tier backtest gate and exposes its reason as structured tool evidence.

Run one scan and optional CLI dry-run:

```bash
backend/.venv/bin/python scripts/scanner_runner.py
```

Run continuously every 5 minutes (signals still use completed 15-minute bars):

```bash
backend/.venv/bin/python scripts/scanner_runner.py --loop --market-session --max-cycles 68 --interval-minutes 5
```

Use `--timeframe daily` to run the production policy backed by the five-year
daily holdout. Intraday 55–60% exploration signals may execute at a $500 cap;
the 60%+ intraday production tier stays locked because its holdout failed.

### Scheduled paper execution

Vercel serves the dashboard and reads Alpaca telemetry, but it does not keep the
CLI runner alive. The included `RegimeShift paper trading` GitHub Actions workflow
starts two bounded workers each weekday. Each worker reads Alpaca's paper clock,
loops every five minutes while the session is open, and stops after the close or
its cycle cap. Signals still use completed 15-minute bars. This avoids depending
on GitHub's best-effort scheduler for every individual five-minute cycle.

Add `ALPACA_API_KEY` and `ALPACA_SECRET_KEY` as GitHub Actions repository secrets.
This hackathon branch explicitly enables paper and $500 exploration execution in
the workflow. The committed evidence gate still locks failed tiers. Orders still
require an actionable crossover, council approval, the deterministic Risk gate,
live option liquidity, an open market, portfolio circuit breakers, and
duplicate-signal protection. All orders are forced to the Alpaca paper
environment.

Each cycle evaluates all qualified scanner candidates through the voting
council instead of stopping after the first rejection. It also inspects spreads
opened by RegimeShift and prepares an atomic two-leg exit at 50% of maximum
reward, 50% of maximum loss, seven DTE, or an opposing detected trend. Because
the worker checks every 5 minutes, the loss exit is a trigger rather than a
guaranteed fill price.

The Agent Ops screen reads Alpaca's paper market clock and shows whether the
worker is monitoring or armed for the next session, the next open/close, and the
five-minute scan cadence. This status is separate from the live order tape so a
closed market is never presented as an active trading session.

Add `--execute` only when you intentionally want eligible signals submitted to
Alpaca paper trading. The runner skips closed markets and persists a local,
ignored signal key so the same daily crossover cannot be submitted twice.

Reproduce its fixed five-year validation with:

```bash
backend/.venv/bin/python scripts/backtest_scanner.py --days 1825
```

The 30% chronological holdout produced 33 non-overlapping directional signals,
a 66.7% win rate, +11.7% compounded underlying proxy return, and -27.0% maximum
drawdown after 20 bps friction. See `docs/scanner-backtest-results.json`. This
does not model historical option fills and is not predictive.

Reproduce the potential-move range calibration with:

```bash
backend/.venv/bin/python scripts/backtest_potential_move.py --days 1825 --output docs/potential-move-backtest-results.json
```

The latest 30% chronological holdout contains 1,861 non-overlapping windows.
The displayed range contained the five-session closing price 84.42% of the time
and the entire five-session high/low path 68.83% of the time. The calibration
gate passed, but the result remains display-only and cannot authorize execution.
The same walk-forward run tested the three research gauges before promotion.
Directional efficiency failed holdout (48.14% continuation hit rate and -0.37%
mean signed return), while volatility expansion was mixed across train and
holdout. Average overnight-gap risk held up: the elevated cohort's next
five-session maximum gap averaged 3.81% versus 1.67% for the ordinary cohort.
Accordingly, efficiency and expansion remain neutral diagnostics; only gap risk
is labeled as a validated warning, and none can vote or authorize an order.

Reproduce the intraday validation with:

```bash
backend/.venv/bin/python scripts/backtest_intraday_scanner.py --days 120
```

The current 120-day holdout rejected the 60%+ production tier after modeled
friction. The 55–60% exploration tier passed its separate holdout and is
eligible only for the $500 risk cap when its explicit environment flag and all
live gates pass. See `docs/intraday-scanner-backtest-results.json`. This
split fail-closed result is intentional; changing thresholds requires a new
chronological test. The previously validated daily production policy can still
submit paper trades when `ENABLE_PAPER_ORDERS=true`.

The Scanner API and `verify_backtest_gate.py` share one typed evidence validator.
The dashboard therefore shows the same production/exploration holdout state used
by the GitHub paper worker. A changed scanner parameter, universe, malformed
report, or missing report marks the evidence invalid and locks every tier.
`scanner_runner.py` also enforces that validator internally, so a local
`--execute` invocation cannot bypass it even when launched outside GitHub Actions.

### Backtest gate

Reproduce the five-year walk-forward directional proxy test with:

```bash
backend/.venv/bin/python scripts/backtest_strategy.py --days 1825
```

The selected SPY swing-breakout policy uses a 10-session breakout, a 10-session
holding proxy, a 52% weighted council threshold, and excludes the top 30% of
historical volatility regimes. On the chronological 30% holdout it produced 15
non-overlapping signals, a 66.7% directional win rate, +5.3% compounded proxy
return, and -3.08% maximum drawdown after 15 bps modeled friction. A fixed
DIA→DJX cross-asset confirmation failed, so DJX is deliberately excluded. See
`docs/backtest-results.json` for the complete result and limitations. This is a
signal-direction test—not historical option-fill P&L—and is not predictive.

### Manual paper ticket

The dashboard Manual Trade workspace accepts exact OCC symbols for the long and
short legs. Preview validates same underlying/expiry/type, 7–60 DTE, correct
debit-spread strike order, live two-sided quotes, at most 20% bid/ask width,
limit-price sanity, and a hard $1,000 maximum loss. The scheduled worker also
manages RegimeShift manual spreads at a 50% debit-loss trigger. Submission uses
one atomic Alpaca `mleg` limit order and always constructs
`TradingClient(..., paper=True)`.

To unlock it locally or on Vercel, create a long random operator token and set:

```dotenv
ENABLE_MANUAL_PAPER_ORDERS=true
MANUAL_TRADE_TOKEN=replace_with_a_long_private_token
```

Keep that token private. A user must enter it in the ticket and type `PAPER` for
each submission. Manual execution cannot override structural, quote, or risk
gates.

### Vercel credentials

Do not upload or commit `.env`. After claiming/linking the Vercel project, add
`ALPACA_API_KEY` and `ALPACA_SECRET_KEY` in **Project Settings → Environment
Variables**. Also set these non-secret production values:

```dotenv
ALPACA_PAPER=true
MARKET_DATA_MODE=alpaca
ENABLE_PAPER_ORDERS=false
ALPACA_MCP_ENABLED=false
ALPACA_CLI_ENABLED=false
ENABLE_MANUAL_PAPER_ORDERS=false
MANUAL_TRADE_TOKEN=use_a_long_random_secret
```

Apply them to Production and Preview, then redeploy. The MCP process runs on
developer machines, not inside the Vercel web deployment, so the hosted app
should leave `ALPACA_MCP_ENABLED=false` unless a remote MCP service is added.

## Automatic research scanner

Open **Trade → Scanner** and select a holding period. The [swing guide and replay](docs/swing-replay.md) explain the day, week and month views. Choose Intraday for eight intervals and optional sound. Expand the selected symbol’s volatility section to request contract comparisons.

See [operation and execution boundaries](docs/opportunity-board-implementation.md),
[timeframe criteria](docs/scanner-timeframe-criteria.md), and
[MomoX source research and coverage limits](docs/momox-research-notes.md).
The scanner is demand-driven research; it does not authorize or submit orders.

## Project layout

```text
backend/   FastAPI, regime engine, agents, risk policy, Alpaca adapters
frontend/  Next.js decision cockpit
docs/      architecture and teammate handoffs
```
