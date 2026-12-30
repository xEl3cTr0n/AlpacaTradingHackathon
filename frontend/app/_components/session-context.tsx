"use client";
import useSWR from "swr";
import type { SessionContext } from "@/lib/types";
import { researchFetcher } from "@/lib/use-opportunity-board";

export function SessionEvidence({symbol}: {symbol: string}) {
  const {data, error} = useSWR<SessionContext>("/api/v1/research/session-context?symbol="+encodeURIComponent(symbol),researchFetcher,
    { refreshInterval: 60000, dedupingInterval: 25000, errorRetryCount: 1 });
  if (error || !data || data.symbol !== symbol) return <p>{error ? "Session data unavailable" : "Checking scanner coverage…"}</p>;
  const area = data.prior_area;
  return <section className="iv-lens" aria-label="Session context">
    <strong>{data.session} · {data.source}</strong>
    <dl>
      <div><dt>Prior value low</dt><dd>{area?.val?.toFixed(2) ?? "—"}</dd></div>
      <div><dt>Prior volume peak</dt><dd>{area?.poc?.toFixed(2) ?? "—"}</dd></div>
      <div><dt>Prior value high</dt><dd>{area?.vah?.toFixed(2) ?? "—"}</dd></div>
      <div><dt>Estimated CVD</dt><dd>{data.estimated_delta?.toLocaleString() ?? "—"}</dd></div>
      <div><dt>5m comparison</dt><dd>{data.divergence ?? "—"}</dd></div>
    </dl>
    <small>{data.reason}{data.as_of && " · Through " + new Date(data.as_of).toLocaleString("en-US", {timeZone:"America/New_York"}) + " ET"}</small>
    <p>{area ? "Estimated 70% value area for " + data.prior + " from five-minute bars." : "Prior session coverage incomplete."} Cumulative volume delta uses one-minute candle direction. Trade aggressors and absorption are unknown.</p>
  </section>;
}
