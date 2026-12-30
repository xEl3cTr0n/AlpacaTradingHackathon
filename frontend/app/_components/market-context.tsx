"use client";

import useSWR from "swr";
import type { FuturesPosition, MarketContextSnapshot } from "@/lib/types";
import styles from "./market-context.module.css";

const share = (x: number) => (100 * x).toFixed(1) + "%";
const signed = new Intl.NumberFormat("en-US", { signDisplay: "exceptZero" });

async function loadContext(url: string): Promise<MarketContextSnapshot> {
  const response = await fetch(url, { cache: "no-store", signal: AbortSignal.timeout(50_000) });
  if (!response.ok) throw new Error("Market context unavailable");
  return response.json();
}

function PositionRow({ title, value }: { title: string; value: FuturesPosition }) {
  return <div>
    <strong>{title}</strong>
    <span>{signed.format(value.net)} net · {signed.format(value.change)} change</span>
    <small>{share(value.oi_fraction)} of OI · above {share(value.percentile)} of prior readings</small>
  </div>;
}

export function MarketContext() {
  const { data, error, isValidating, mutate } = useSWR("/api/v1/research/market-context", loadContext, {
    revalidateOnFocus: false, revalidateOnReconnect: false, shouldRetryOnError: false,
    revalidateOnMount: true, dedupingInterval: 2_000,
  });
  const positioning = data?.positioning;
  const strength = data?.relative_strength;
  return <div className={styles.context}>
    <header>
      <span role="status">{isValidating ? "Checking sources…" : error ? "Context unavailable" : "Research only"}</span>
      <button type="button" disabled={isValidating} className="secondary-action" onClick={() => void mutate()}>Refresh</button>
    </header>
    {!error && !isValidating && data && <div className={styles.grid}>
      <section>
        <h3>E-mini S&amp;P 500 · CFTC</h3>
        {positioning ? <>
          <small>{positioning.stale && <b>Stale · over 10 days old · </b>}{positioning.report_date} vs {positioning.previous_report_date}</small>
          <PositionRow title="Leveraged funds" value={positioning.leveraged_funds} />
          <PositionRow title="Asset managers" value={positioning.asset_managers} />
          <small>Net contracts as a share of open interest, ranked against 52 prior futures-only reports. Retrieved {new Date(positioning.observed_at).toLocaleString()}.</small>
        </> : <p>Positioning unavailable</p>}
      </section>
      <section>
        <h3>Equal weight vs cap weight</h3>
        {strength ? <>
          <small>RSP / SPY · {strength.session}</small>
          <div>
            <strong>{strength.ratio.toFixed(5)} ratio</strong>
            <span>{strength.change_5 > 0 ? "+" : ""}{share(strength.change_5)} over 5 sessions</span>
            <span>{strength.range_position_20 == null ? "Flat" : share(strength.range_position_20)} in the 20-session range</span>
          </div>
          <small>A rising ratio means RSP outperformed SPY. Both can fall. Alpaca IEX adjusted daily closes. Retrieved {new Date(strength.observed_at).toLocaleString()}.</small>
        </> : <p>Aligned daily closes unavailable</p>}
      </section>
    </div>}
  </div>;
}
