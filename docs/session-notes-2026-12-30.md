# Session notes and system audit, 2026-12-30

Times are Pacific. Code audit: `docs/audit-2026-12-30.md`. Paper account only.

## What happened to the system

| When | Event |
|---|---|
| Oct 3 to Dec 2 | About 60 days without repo activity; GitHub shows the workflow as `disabled_inactivity` |
| Dec 2 | Last worker run. MSFT, TSLA and ORCL spreads were rejected every cycle ("Managed exits require verified 1:1 opening ratios"), so no stop, profit or expiry exit ran. It opened the ORCL spread (planned debit 2.56 on a 3 wide spread). Cancelled at the 5h55m timeout |
| Dec 30, early | Commit `95d9a6a` pushed to `main`, containing a ratio fix. Workflow stayed off |
| Dec 30 | Code audit written. Pushed to branch `audit/2026-12-30` (commits `2892e56`, `855f33b`) |
| Dec 30 | App run locally, first on demo data, then on the team paper account |
| Dec 30 | Preview run showed the ratio fix works on the live account: all three spreads read `exit_ready` |

## Root causes

1. **Exits silently failed.** The broker omitted a field the code required. The job did not alert.
2. **Nothing noticed the worker stopping.** GitHub disabled the schedule and there is no health check.
3. **Positions reached the day before expiry unmanaged** as a result of 1 and 2.

## State before the open

| Spread (expires Dec 31) | Entry debit | Unrealized P&L |
|---|---|---|
| MSFT 480/470 put | 5.35 | +$155 |
| ORCL 110/107 put | 2.30 (filled; planned 2.56) | -$215 |
| TSLA 415/425 call | 5.35 | -$534 |

Equity $99,101.86. No open orders.

## Automation set up for today

`~/alpaca-run/trade_day.py` (local, not in this repo), run at 6:35, 6:46, 7:01, 7:16 and 7:31.

- Limit-closes MSFT and ORCL, lowering the price a step each check, never below the current bid-side price.
- Runs the repo's exit rules (TSLA is likely closed at market).
- Opens at most one position, loss capped at $500, debit at most 60% of width.
- Order placing is enabled only inside this script; `.env` still has it off.
- Depends on this Claude Code session staying open and the Mac awake.

## Market session

All five checks ran on time. No script errors. State below is as of 7:32.

| Check | MSFT 480/470 put (credit limit / result) | Other actions | New entry |
|---|---|---|---|
| 6:35 | 9.58, cancelled unfilled | ORCL limit 0.01 filled at 0.03 (6:38). TSLA closed at market by the repo stop rule, paid 0.05 (6:35) | None: no actionable setup |
| 6:46 | 9.60, cancelled unfilled | None | None: every candidate rejected by council, risk or contract gates |
| 7:01 | 8.73, cancelled unfilled | None | Same |
| 7:16 | 8.50, cancelled unfilled | None | Same |
| 7:31 | 7.70, filled at 7.75 at 7:40 | None | Same |

Some candidates (V, AVGO, AMZN) were also blocked because the intraday exploration switch is closed.

### Results

| Spread | Entry debit | Exit credit | Result |
|---|---|---|---|
| ORCL 110/107 put | 2.30 | 0.03 (sold 0.11, bought 0.08) | -$227 |
| TSLA 415/425 call | 5.35 | -0.05 (sold 0.04, bought 0.09) | -$540 |
| MSFT 480/470 put | 5.35 | 7.75 | +$240 |

Total realized: -$527. No open positions. Equity at 8:38 PM: $99,168.71.

### Different from the plan

- TSLA was closed by the stop rule. The first proposal was to let it expire.
- MSFT did not fill until the fifth limit, 65 minutes after the open.
- The repo's exit rules would have market-closed MSFT for expiry. The pending manual limit order made them skip it (`reconciliation_required`), so the script's limit order delayed the MSFT close (audit finding 11).
- No new position was opened.

## Still open

- GitHub workflow is off.
- Alpaca keys not rotated, as far as known.
- Audit findings are reported, not fixed.

## For the reviewer (Codex)

No source code was changed. Please check, and dispute where wrong:

1. Audit findings 2, 3 and 11 (`services/alpaca_cli.py`, around lines 430-480).
2. Audit findings 4 to 7 (spread selection, untested signals, gate default, unfinished daily bar).
3. Whether finding 11 should cancel the conflicting order or only alert, given the risk of a double close.
