# SSRN research review — October 22, 2026

## Scope and recommendation

Reviewed the three photographed papers and seven related papers against the
current RegimeShift architecture and selected implementation files. This extends
[the September shortlist](ssrn-strategy-shortlist.md).

Evidence level: the photographed titles match SSRN records. Findings below come
from indexed primary-source SSRN abstracts; direct SSRN page requests returned
403 errors. The Deflated Sharpe Ratio author's PDF was also accessible. This is
an initial research assessment, not a full-text methodological review or an
independent replication. SSRN listing alone does not establish peer review.

Recommendation: use the photographed papers to improve path-dependent risk
research. Prioritize realistic portfolio validation, then opening-range breakout
and SPY intraday momentum experiments for signal research. Contract payout
economics must not be presented as market alpha. No execution policy or code is
changed by this review.

## The photographed papers

### 1. Valuing Proprietary Trading Firm Evaluation Contracts: Closed Form, Cross-Firm Dispersion and the Source of the Margin

Martí Tomàs Fernández; written August 8, 2026.
[SSRN 7260819](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7260819).

The author models evaluation success as first passage through contractual
barriers. Trailing rules, update/check frequency, and daily limits matter beyond
the headline target and drawdown. The abstract reports substantial modeled
success-probability differences across otherwise similarly advertised products.

Use here: test risk limits against the complete portfolio equity path and actual
observation cadence. An intraday threshold, end-of-day threshold, and scheduled
exit trigger are different mechanisms. This paper supplies no equity/options
entry signal; its contract model needs full-text review before reuse.

### 2. The Price of a Funded Account: An Actuarial Analysis of Proprietary Trading Firm Challenges

Boon Chuan Lim; written July 25, 2026.
[SSRN 7178078](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7178078).

An arithmetic-Brownian-motion/Monte Carlo model values two-stage challenges with
funded-stage withdrawals and fee refunds. The abstract finds strong sensitivity
to deadlines, cost drag, and risk sizing; its illustrative $500 challenge has a
modeled average buyer value of $221. These are model outputs, not observed buyer
results.

Use here: compare fixed-dollar sizing with volatility-aware sizing over a
predeclared grid. Measure net outcomes and breach probability. The reported
roughly 2% daily-volatility sizing region is specific to the modeled contract;
it is not a risk target for our system. Brownian assumptions need separate
jump, clustering, and spread-execution stress tests.

### 3. The Inherent Value of Retail Prop Firms for Fixed-Size Trading Strategies

Zach Youngblood; written August 21, posted September 23, 2026.
[SSRN 7514219](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7514219).

Random long/short Nasdaq futures paths are nearly break-even before trading
costs, while a modeled Topstep account framework produces positive mean net
economic P&L. About 39.7% of full-sample simulations still lose money, and
subperiod results differ materially.

Interpretation: the claimed benefit comes from contractual payoff asymmetry,
not demonstrated directional forecasting skill. Our Alpaca paper account has no
equivalent third-party payout subsidy. Do not port the random-entry strategy or
eight-contract size. Its useful research control is a matched random-direction
baseline under the same sizing, execution costs, and exit rules as our strategy.

## More directly relevant research

| Paper | Finding in the source | Proposed use and limitation |
| --- | --- | --- |
| Zarattini, Barbon & Aziz, [A Profitable Day Trading Strategy for the U.S. Equity Market](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284) | Studies opening-range breakouts over 7,000+ stocks in 2016–2023; unusually active stocks improve results. | First new signal experiment: completed opening range plus relative volume measured at the decision time. Our fixed large-cap universe differs; stock returns do not validate debit-spread returns. |
| Zarattini, Aziz & Barbon, [Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4824172) | Studies intraday trend following, dynamic trailing stops, costs, and volatility/gamma conditioning. | Separate SPY strategy candidate. Obtain exact rules from the full text before implementing; compare with our EMA baseline and late-session strategy. Trailing-stop stock results do not transfer automatically to options. |
| Gao, Han, Li & Zhou, [Market Intraday Momentum](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2440866) | Prior-close-to-first-half-hour return predicts final-half-hour return in the historical ETF sample; effects vary with volume, volatility, and news. | Independent late-session experiment. Include the overnight return and shortened sessions; do not reinterpret this as a fast-refresh signal. |
| Barbon & Buraschi, [Gamma Fragility](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3725454) | Gamma imbalance interacts with underlying illiquidity in explaining intraday momentum/reversal. | Compare the same strategy across gamma and liquidity cohorts. Our +call/−put OI convention is not observed dealer inventory and is not verified equivalent to their proxy. Historical point-in-time chains are necessary. |
| Maurer, [Dealer Gamma Exposure and Overnight Gap Risk: Incremental Information in Low-Volatility Regimes](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6650858) | Reports incremental out-of-sample gap-magnitude forecasting value from gamma in low-VIX regimes against a HAR volatility baseline with a credit control. | Promising risk-only experiment for overnight holdings. Forecast magnitude rather than direction. Reproduce the baseline and regime split before attributing incremental value to gamma; our observed extended-hours range is a different quantity. |
| Bailey, Borwein, López de Prado & Zhu, [The Probability of Backtest Overfitting](https://papers.ssrn.com/sol3/Papers.cfm?abstract_id=2326253) | Introduces PBO and combinatorially symmetric cross-validation to assess strategy-selection overfitting. | Preserve aligned return series for every tested variant, including failures. Add PBO as a selection diagnostic alongside chronological validation; it does not repair leakage or replace forward testing. |
| Bailey & López de Prado, [The Deflated Sharpe Ratio](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551), [author PDF](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf) | Corrects performance assessment for multiple testing/selection and non-normal returns. | Record trial history and return moments, then report DSR with assumptions. Do not compute it from only the winning strategy or treat it as a probability of future profit. |

## Mapping to the current implementation

These are implementation observations and proposed experiments, not findings
established by the papers:

- `domain/scanner_backtest.py::_metrics` compounds individual trade returns and
  annualizes a trade-return Sharpe. Before using these quantities for portfolio
  claims or DSR, build a timestamped account equity series with simultaneous
  exposures, cash, and a shared capital constraint. The trade ledger already
  labels returns as an underlying proxy; preserve that distinction.
- `domain/backtest_evidence.py` validates frozen report parameters and tier
  booleans. It also has an explicit paper-experiment authorization branch. A
  research registry should distinguish experimental permission from validated
  performance and retain every attempted variant. This review changes neither
  authorization path.
- `domain/exits.py` reserves full spread debit and evaluates managed exits.
  Research should reproduce its observation schedule, delayed/failed fills,
  gaps, and spread quotes. A stop trigger must not be simulated as a guaranteed
  fill or a guaranteed loss ceiling below the reserved debit.
- `domain/overnight.py` measures received extended-hours stock bars with partial
  coverage disclosures. It is not a next-session gap forecast or historical
  dealer-gamma dataset. Keep those concepts separate in any new experiment.

## Proposed experiment order

1. **Establish common measurement.** Freeze chronological development,
   validation, and untouched test periods; version rules and datasets. Store
   decision-time features, experiment IDs, parameter sets, rejected variants,
   and aligned portfolio returns. If a test period has already guided changes,
   it is no longer untouched.
2. **Validate risk paths.** Compare fixed-dollar and volatility-aware sizing,
   retaining hard dollar caps. Replay actual chronology and use block-resampled
   sessions for uncertainty, preserving simultaneous cross-symbol exposures.
   Stress fills and gaps separately. Report drawdown and loss-limit breach rates
   with Monte Carlo uncertainty; do not label resampling as a new holdout.
3. **Test one opening-range hypothesis.** Compare our EMA baseline, ORB,
   ORB plus decision-time relative volume, and a matched random-direction
   control. Predeclare variants. Keep all other entry/exit assumptions matched.
4. **Test SPY momentum separately.** Full-text specification review first; then
   compare the intraday strategy and Gao's late-session hypothesis as separate
   experiments, with realistic calendars and costs.
5. **Add gamma only after the data exists.** Capture timestamped chains, OI/Greek
   provenance, underlying liquidity, and regime inputs. Evaluate incremental
   benefit over the same baseline. The overnight hypothesis needs historical
   data for the HAR and credit controls as well.

For every experiment, report net expectancy, trade count, turnover, exposure,
portfolio drawdown, regime/subperiod results, cost sensitivity, and uncertainty.
Add PBO/DSR only when the required trial/return data exists. Validate option
selection and bid/ask-aware multi-leg P&L separately from underlying direction.
Promotion requires separate review of the results; paper-only execution,
structured decision records, deterministic Risk authorization, and `NO_TRADE`
remain product invariants.
