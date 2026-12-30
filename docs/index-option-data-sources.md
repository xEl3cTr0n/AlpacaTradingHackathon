# Index option-chain source audit

Checked October 9, 2026; broker connection options reviewed October 10. This is a source investigation and integration proposal; no new subscription or live adapter was activated.

## Professor's materials

The school email titled **Excel sheet and Ninh Greeks Doc** (February 24, 2026) provides the workbook archive, an instructional video, three research papers, a GEX.csv attachment, and a shared historical SPX options folder described as Level 3 data with Greeks. The email and papers inspected do not provide live-feed credentials or an intraday API connection. The GEX.csv attachment was not inspected; do not assume it is a contract-level chain.

The shared 2026 folder's first 100 listed files contain daily SPX/SPXW snapshots. This is a bounded inspection, not an exhaustive audit of the archive. The newest files inspected were `L3_SPX_20261009` and `L3_SPXW_20261009`. Native sheet metadata and the header plus two data rows were read for each. Verified columns include symbol, underlying price, expiry, data date, strike, last, bid, ask, volume, open interest, T1 open interest, three IV fields, delta, gamma, theta and vega. No individual quote timestamp is present in that header.

The papers describe end-of-day SPX chains and name historical-options-data.com as the data source. That older domain did not open in this audit. The current [Historical Option Data Level 3 specification](https://historicaloptiondata.com/data-structure-level3/) matches the inspected header and describes end-of-day data. The matching schema supports compatibility, but does not independently establish account access or a live subscription. The vendor describes Greeks as calculated model outputs. Quotes and positioning inputs are source data; GEX walls/zones remain calculated outputs, not directly observed dealer inventories.

The inspected October 9 files are available for the next daily import. The site's existing saved workbook profile remains based on October 8; discovering newer files does not update the workbook or site automatically. No workbook was changed during this audit. These files establish SPX/SPXW coverage only; they do not establish other index or individual-stock coverage in the shared archive.

Use the shared files for a dated daily baseline and historical research. Reading them directly would eventually avoid requiring Excel for every refresh. A recently downloaded daily file must never be relabeled as a fresh intraday option quote. Vendor T1 open-interest fields may be revised later, so historical replay must preserve what was actually available at the time rather than using later revisions.

## Online solution for the intraday gap

[Massive's index-options documentation](https://massive.com/knowledge-base/article/does-massive-support-greeks-for-index-option-contracts) explicitly covers SPX, NDX, VIX and RUT chains with calculated Greeks, IV and open interest. Snapshot endpoints accept `SPX` or `I:SPX`; reference-contract lookup requires bare `SPX`.

The [option-chain snapshot endpoint](https://massive.com/docs/rest/options/snapshots/option-chain-snapshot) currently lists these individual-plan tiers:

| Plan | Listed monthly price | Snapshot timing |
| --- | --- | --- |
| Basic | Free | Endpoint unavailable |
| Starter | $29 | 15-minute delayed |
| Developer | $79 | 15-minute delayed |
| Advanced | $199 | Real-time |

Prices and access were checked at the audit date, not guaranteed for a future purchase. Individual-plan eligibility and required quote/index-price entitlements need verification with the chosen account. Options access does not by itself prove a correctly licensed, fresh cash-index price feed. No authenticated API request was tested.

Massive is a technically suitable candidate for a direct backend adapter because its documented chain snapshot provides the needed fields over HTTP, but its paid access is outside the user's current scope (question 20). Retain this audit as a reference, not an approved subscription plan. The delayed tiers can support demonstrations and research, but should not be presented as timely confirmations for a fast intraday scanner. Even the real-time tier's open interest is from the last trading day's end; it is not real-time dealer positioning. Missing Greeks must stay missing rather than be replaced with invented values.

## Broker connection review: October 10

[Robinhood's current agent-tool documentation](https://robinhood.com/us/en/support/articles/trading-with-your-agent/) lists an official external MCP with option-chain/contract lookup, real-time option quotes, index quotes/history and scanner queries. Its [onboarding page](https://robinhood.com/us/en/support/articles/onboarding-an-external-agent/) provides the official `https://agent.robinhood.com/mcp/trading` connection. This expands the candidate set beyond the crypto REST API. The tools also include real-order actions; our intended use is market-data inspection only, with paper execution unchanged.

Test this connection first if available to the user. Question 20 sets the source budget: existing connections first, then free or already included sources only; do not select a paid replacement. Documentation alone does not establish usable quote timestamps, Greeks/OI fields, SPX/SPXW chain completeness, rate limits or permissions for a continuously running dashboard. Inspect actual read responses and permitted usage before selecting it as the app's feed. An authenticated chat MCP is not automatically a backend market-data adapter.

[Webull OpenAPI](https://developer.webull.com/apis/docs/market-data-api/overview/) documents US options data and requires a separate OpenAPI OPRA subscription; subscriptions in its ordinary app are independent. Its [option snapshot](https://developer.webull.com/apis/docs/reference/option-snapshot/) describes price, volume and best bid/ask, but the inspected US page does not establish Greeks/OI or SPX coverage. These remain validation requirements. Webull is a candidate for a persistent backend integration if those requirements are met.

Neither provider returned a plugin-directory match in this session, and no broker tool is connected. This does not rule out Robinhood's documented custom MCP or Webull's developer API. Do not request pasted passwords, credentials or private account responses. No account was opened, connected or funded during the investigation.

## Proposed integration boundary

Keep three sources distinguishable: the professor's dated daily baseline, a provider's intraday option-chain snapshot, and the cash-index candle/price feed. For the approved hybrid display, retain strike anchors and price-zone boundaries, while time-bounded segments show when each version became available. Do not project later snapshots backward across earlier candles. A separate current-context area can show levels without implying historical availability.

A future adapter should sit behind the existing option-data interface and preserve source identity, quote timestamps, fetch time, OI date/unknown freshness, underlying-price source, method/version and expiry coverage. Follow every pagination link in the selected chain scope (maximum 250 contracts per page), disclose deliberate expiry/strike filters, and reject interrupted page collections as incomplete. Validate liquidity, spreads, contract settlement/expiry, missing Greeks and stale quotes before permitting GEX-dependent alerts. Missing access or missing coverage should produce an inspectable unavailable state, not a substitute SPY-derived SPX profile.

This source work is research/chart context only. It does not make cash indices tradable, enable live orders, alter the deterministic Risk Agent, or relax paper-entry or managed-exit DTE rules. The 2–7 and 8–21 DTE comparisons remain research-only. A live-data subscription does not authorize live execution.
