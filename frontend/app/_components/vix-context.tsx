"use client";

import useSWR from "swr";
import type { VixOpenInterest } from "@/lib/types";
import styles from "./spx-entry.module.css";

function peak(value: { strike: number; contracts: number } | null) {
  return value ? `${value.strike} · ${value.contracts.toLocaleString()}` : "—";
}

async function readOptions(path: string): Promise<VixOpenInterest> {
  const response = await fetch(path, { cache: "no-store", signal: AbortSignal.timeout(15000) });
  if (!response.ok) throw new Error();
  const result: VixOpenInterest = await response.json();
  if (!result.research_only || !result.oi_date) throw new Error();
  return result;
}

export function VixContext() {
  const { data, error, isValidating, mutate } = useSWR("/api/v1/research/vix-options", readOptions, {
    revalidateOnFocus: false, shouldRetryOnError: false, dedupingInterval: 60000,
  });
  return <section className={styles.desk} aria-label="VIX option interest">
    <header>
      <strong>VIX open interest</strong>
      <small>0–45 days · Gamma unavailable</small>
      <button type="button" className="secondary-action" onClick={() => void mutate()} disabled={isValidating}>
        {isValidating ? "Loading…" : "Refresh VIX"}
      </button>
    </header>
    {error && <p role="status">Dated VIX positions unavailable. Retry later.</p>}
    {!error && data && <>
      <p>Alpaca · {data.oi_date} · Highest reported OI per side, shown as strike · contracts</p>
      <div className={styles.scroll}><table>
        <thead><tr><th>Expiry</th><th>Calls</th><th>Puts</th><th>Dated / listed</th></tr></thead>
        <tbody>{data.expirations.map(row => <tr key={row.expiration}>
          <td>{row.expiration}</td><td>{peak(row.call)}</td><td>{peak(row.put)}</td>
          <td>{row.dated} / {row.listed}</td>
        </tr>)}</tbody>
      </table></div>
      <p>{data.reason} Coverage can be partial. Research only.</p>
    </>}
  </section>;
}
