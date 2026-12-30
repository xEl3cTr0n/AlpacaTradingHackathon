# Terminal trust audit — October 20, 2026

The design questionnaire is complete. The user specifically reports positions
not exiting and prioritizes preventing invented/stale data from appearing live.
This follow-up uses repository inspection, fake-broker tests and read-only paper
broker checks. No order was submitted, canceled or changed. No credentials,
account/order identifiers or raw broker responses are stored here.

## Reproduced exit-verification defect and local repair

The paper exit assessor initially returned three reconciliation-required checks
and zero eligible plans. All three failed the unit opening-ratio verification.
The nested opening-order responses omitted the ratio fields, while both legs
were explicitly filled and each leg's filled quantity matched the verified
integer parent filled quantity. Their opening intents were also present.

`domain/exits.py` previously required `ratio_qty == 1` for each leg. It now accepts
either a verified explicit unit ratio or, when the field is absent/null, an
explicitly filled leg whose finite quantity equals the verified parent fill.
Contradictory ratio/fill/status evidence still fails closed. Plans record the
proof in `opening_ratio_evidence`. No ratio is guessed from absence alone.

The existing signed holdings, available close quantities, entry attribution,
filled debit, pending-order, duplicate-exit, paper-only and final broker recheck
requirements remain. Profit/loss thresholds and managed-exit DTE rules did not
change. Closing orders retain both verified legs and explicit closing intents.

A subsequent read-only assessment returned two holds and one exit-ready plan,
with zero reconciliation failures. This is a point-in-time eligibility check,
not a fill. The local repair has not been committed/deployed by this task and
the running paper worker's uptake has not been verified. Do not describe these
positions as closed or assume the worker uses the changed checkout.

Standalone calls/puts remain outside managed automatic exits: the current
assessor only manages attributable two-leg entries. Unmanaged exposure is
reported for reconciliation rather than closed through guessed ownership or a
spread-specific profit rule. Single-leg management remains implementation work.

## GEX provenance and freshness findings

- The app computes GEX positioning proxies from option Greeks and contract open
  interest using a disclosed sign convention. These are calculated values, not
  observed dealer inventory or guaranteed support/resistance.
- Sparse/missing chain input has an unavailable path rather than invented GEX.
  Synthetic demo market/scanner providers also exist and identify their demo
  source; they are distinct from evidence that current provider inputs are fresh.
- The Alpaca microstructure assessment currently sets `status="live"` and an
  assessment-time `as_of` after calculating a profile, without retaining the
  individual quote timestamps and OI observation dates in that assessment.
  Its label therefore does not prove source freshness. Fixing source metadata,
  classification and research-only alert treatment remains outstanding; no
  freshness repair is claimed in this change. The execution pipeline currently
  consumes that status, so this needs an end-to-end change with policy tests.
- The professor workbook bridge reads saved daily SPX outputs with a dated
  window, content identity and conservative local availability time. It does not
  turn daily files into live quotes. Cash-index chart context explicitly avoids
  substituting an ETF or invented index price/volume.

Question 82 requires unknown-freshness GEX to stay visible as research only while
actionable GEX alerts are suppressed. This is an approved requirement, not a
claim that every existing GEX consumer already implements it.

## Verification

- Full backend suite: **318 passed**, with one existing dependency deprecation
  warning. The exit repair adds 13 regression cases covering absent/null ratios,
  consistent fill proof, invalid quantities/statuses and contradictory evidence.
- Frontend lint and production build passed. No frontend application code was
  changed in this follow-up; questionnaire visuals are illustrative previews.
- Pre/post broker checks were read-only and paper-only. Eligibility results can
  change; broker submission/fill reconciliation and worker deployment were not
  exercised.

Prioritize verified worker uptake and paper exit receipts, honest GEX freshness,
single-leg management scope, and then the scanner/main-chart/companion workspace
and contract inspection flow selected in the questionnaire.
