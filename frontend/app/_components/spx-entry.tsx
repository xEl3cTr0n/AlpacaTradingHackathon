"use client";

import { useEffect, useState } from "react";
import useSWR from "swr";
import type { SpxDesk } from "@/lib/types";
import styles from "./spx-entry.module.css";

const clock = (stamp: string | null) => stamp
  ? new Date(stamp).toLocaleTimeString("en-US", { timeZone: "America/New_York", hourCycle: "h23", hour: "2-digit", minute: "2-digit" }) + " ET"
  : "—";
const num = (x?: number | null) => x == null ? "—" : x.toLocaleString("en-US", { maximumFractionDigits: 2 });
async function readDesk(path: string): Promise<SpxDesk | null> {
  // A failed refresh must clear the old setup and keep the next scheduled poll alive.
  try {
    const res = await fetch(path, { cache: "no-store", signal: AbortSignal.timeout(22000) });
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}

export function SpxEntry() {
  const { data, error, mutate, isValidating } = useSWR("/api/v1/research/spx-entry", readDesk, {
    refreshInterval: 60000, shouldRetryOnError: false, refreshWhenHidden: false,
  });
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const tick = () => setNow(Date.now());
    const timer = setInterval(tick, 10000);
    document.addEventListener("visibilitychange", tick);
    return () => { clearInterval(timer); document.removeEventListener("visibilitychange", tick); };
  }, []);
  if (error || !data || now - Date.parse(data.as_of) > 100000 || (data.bar_end && now - Date.parse(data.bar_end) >= 240000))
    return <div className={styles.desk}>SPX · NO TRADE · {data === undefined && !error ? "Checking dated chain…" : "Fresh data unavailable"}{" "}
      <button type="button" className="secondary-action" disabled={isValidating} onClick={() => void mutate()}>{isValidating ? "Checking…" : "Refresh SPX"}</button>
    </div>;

  const { profile, premium: tape, range_failure: event } = data;
  const showEvent = event && now - Date.parse(event.at) < 300000
    && now - Date.parse(event.checked_through) < 120000;
  const focus = profile?.nodes.find(n => n.strike === data.nearest);
  return <section className={styles.desk} aria-label="SPX options research">
    <header>
      <strong>SPX <span>/</span> Entry research</strong>
      <b data-state={data.state}>{data.state} {data.side && data.state !== "NO TRADE" ? data.side.toUpperCase() : ""}</b>
      <span>{data.reason}</span>
      <small>{data.bar_end ? "3m close " + clock(data.bar_end) : "Checked " + clock(data.as_of)}</small>
    </header>
    {showEvent && <aside className={styles.observation} aria-label="Opening range observation">
      <strong>1m · Failed {event.boundary === "high" ? "breakout" : "breakdown"} · {clock(event.at)}</strong>
      <span>Context only · 3m {data.risk} · Cash data may lag</span>
      <p>Both closed back inside the first 30 minutes’ range. SPX {num(event.spx_close)}
        {" "}vs {num(event.spx_level)} {event.boundary} · NDX {num(event.ndx_close)}
        {" "}vs {num(event.ndx_level)} {event.boundary} · SPX two-bar {event.boundary} {num(event.spx_extreme)}</p>
    </aside>}
    {profile && <>
      <dl>
        <div><dt>{data.spot == null ? "Prior close" : "Cash · 15m"}</dt><dd>{num(data.spot ?? profile.reference)} {data.spot != null && data.bias}</dd></div>
        <div><dt>{data.setup_at ? "Sweep strike" : "Nearest strike"}</dt><dd>{num(data.nearest)} {focus?.high_oi && "· High OI"}</dd></div>
        <div><dt>SPXW OI · C / P</dt><dd>{num(focus?.call_oi)} / {num(focus?.put_oi)}</dd></div>
        <div><dt>Prior GEX · $M</dt><dd>{num(focus?.gex_m)}</dd></div>
        <div><dt>0D model · $M</dt><dd>{num(focus?.estimate_m)}</dd></div>
        <div><dt>3m conditions</dt><dd>{data.risk}</dd></div>
      </dl>
      {data.bar_end && <p>Range study · {data.regime} &nbsp; / &nbsp; NDX divergence · {data.peer == null ? "—" : data.peer ? "Yes" : "No"}</p>}
      {data.setup_at && <p>Sweep {clock(data.setup_at)} · 5m trigger {num(data.trigger)} · Invalid beyond {num(data.invalidation)} · Next strike {num(data.target)}</p>}
      <p>{data.tape_status}{tape && <> · {clock(tape.end)} at {tape.strike} · Call {num(tape.call)} × {num(tape.call_volume)} · Put {num(tape.put)} × {num(tape.put_volume)} · 2m Δ(C−P) {num(tape.spread_change)} · Acceleration {num(tape.acceleration)} · Basis {num(tape.basis)} · {tape.evidence}</>}</p>
      <details>
        <summary>10 strikes · {profile.source} close → {profile.session} expiry · 0–7d net {num(profile.net_m)}M</summary>
        <div className={styles.scroll}><table>
          <thead><tr>{["Strike","Call OI","Put OI","Call IV","Put IV","Prior $M","0D model $M"].map(h => <th key={h}>{h}</th>)}</tr></thead>
          <tbody>{profile.nodes.map(n => <tr key={n.strike} data-focus={n === focus}>
            <td>{n.strike}{n.high_oi && " •"}</td><td>{num(n.call_oi)}</td><td>{num(n.put_oi)}</td>
            <td>{n.call_iv ? num(n.call_iv * 100) + "%" : "—"}</td><td>{n.put_iv ? num(n.put_iv * 100) + "%" : "—"}</td>
            <td>{num(n.gex_m)}</td><td>{num(n.estimate_m)}</td>
          </tr>)}</tbody>
        </table></div>
        <p>• Top decile of combined expiry OI within 3% of the prior close. GEX uses calls minus puts per 1% move. The 0D model holds prior IV and OI fixed to a 4 pm ET expiry. Neither reveals dealer inventory.</p>
        <p>Paper research only. Yahoo cash bars may lag. Alpaca option trades are delayed at least 16 minutes. Volume is unsigned and cannot confirm buying, selling or routing. The range study never triggers a signal.</p>
      </details>
    </>}
  </section>;
}
