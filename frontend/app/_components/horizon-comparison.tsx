"use client";
import { useEffect, useState } from "react";
import { VolatilityPanel } from "./volatility-lens";
import useSWR from "swr";
import { quoteFreshness, type HorizonComparison, type HorizonLeg } from "@/lib/opportunities";
import { researchFetcher } from "@/lib/use-opportunity-board";
const number = (value: number | null | undefined, digits = 2) => value == null ? "—" : value.toFixed(digits);
export function HorizonComparisonCard({ symbol }: {symbol: string}) {
  const { data, error, isLoading, mutate } = useSWR<HorizonComparison>(`/api/v1/scanner/options-horizons?symbol=${encodeURIComponent(symbol)}`, researchFetcher, { refreshInterval: 30_000, dedupingInterval: 25_000, refreshWhenHidden: false, refreshWhenOffline: false, errorRetryCount: 1 });
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => { const timer = setInterval(() => setNow(Date.now()), 5_000); return () => clearInterval(timer); }, []);
  return <section className="horizon-comparison" aria-label={symbol+" research contract horizons"}>
    <div className="research-board-heading"><div><strong>Contract horizons · {symbol}</strong><small>Option expiries · independent of holding period</small></div><span className="research-only-tag">Research only</span></div>
    {error ? <p className="workspace-warning" role="status">Comparison unavailable; no eligibility inferred. <button type="button" onClick={() => void mutate()}>Retry</button></p> : isLoading && !data ? <p>Checking paired expiries, liquidity and quote times…</p> : null}
    {data && <><p className="horizon-source">{data.source} · underlying ${number(data.underlying_price)} as of {data.underlying_at ? new Date(data.underlying_at).toLocaleTimeString() : "unknown"}</p>{!error && data.symbol === symbol && <VolatilityPanel data={data} now={now} />}<div className="horizon-buckets">{data.buckets.map(bucket => <article key={bucket.label}><strong>{bucket.label}</strong><p>{bucket.expiration ? `${bucket.expiration} · ${bucket.dte} DTE · $${number(bucket.strike)} strike` : bucket.reason}</p>{bucket.status === "available" ? <><div className="table-scroll"><table><thead><tr><th>Evidence</th><th>CALL</th><th>PUT</th></tr></thead><tbody>
      <tr><th>Quote health</th>{[bucket.call, bucket.put].map((leg,i) => <td key={i}>{error ? "unavailable" : leg ? quoteFreshness(leg, now) : "unknown"}{leg?.quote_at && <small>{Math.max(0,Math.floor((now-Date.parse(leg.quote_at))/1000))}s old</small>}</td>)}</tr>
      {([ ["Bid / ask", (l: HorizonLeg) => `${number(l.bid)} / ${number(l.ask)}`], ["Midpoint reference", (l: HorizonLeg) => number(l.midpoint)], ["Spread / sizes", (l: HorizonLeg) => `${l.spread_fraction == null ? "—" : (l.spread_fraction*100).toFixed(1)+"%"} · ${number(l.bid_size,0)}/${number(l.ask_size,0)}`], ["OI / date", (l: HorizonLeg) => `${l.open_interest ?? "—"} · ${l.open_interest_date ?? "unknown"}`], ["Volume / IV", (l: HorizonLeg) => `${l.volume ?? "—"} / ${l.iv == null ? "—" : (l.iv*100).toFixed(1)+"%"}`], ["Δ / Γ", (l: HorizonLeg) => `${number(l.delta,3)} / ${number(l.gamma,4)}`], ["Θ / Vega", (l: HorizonLeg) => `${number(l.theta,3)} / ${number(l.vega,3)}`], ["Expiry move ±$", (l: HorizonLeg) => number(l.expiry_move)] ] as [string,(l:HorizonLeg)=>string][]).map(([label, render]) => <tr key={label}><th>{label}</th><td>{bucket.call ? render(bucket.call) : "—"}</td><td>{bucket.put ? render(bucket.put) : "—"}</td></tr>)}
    </tbody></table></div><details><summary>Horizon evidence & caveats</summary><ul>{bucket.evidence.map(e => <li key={e}>{e}</li>)}</ul>{[bucket.call,bucket.put].map(leg => leg && <div key={leg.symbol}><strong>{leg.side.toUpperCase()} · {leg.symbol}</strong><ul>{leg.diagnostics.map(e => <li key={e}>{e}</li>)}</ul></div>)}</details></> : null}</article>)}</div></>}
    <p className="horizon-boundary">{data?.boundary ?? "Research comparison only. Paper-entry DTE rules and managed exits remain unchanged. Midpoints are not fills; expiry moves are not intraday targets."}</p>
  </section>;
}
