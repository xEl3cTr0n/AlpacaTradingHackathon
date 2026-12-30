"use client";

import { useEffect, useState } from "react";
import { alertEligible, currentEvent, type Opportunity, type OpportunityBoard, type SignalEvent, type SwingReading, type TacticalReading } from "@/lib/opportunities";
import { WorkbookEvidence } from "./workbook-evidence";
import styles from "./signal-summary.module.css";

export const horizons = {
  intraday: "Intraday", days: "2–5 days", weeks: "1–3 weeks", months: "1–3 months", position: "3–6 months",
} as const;
export type Horizon = keyof typeof horizons;

const price = (n?: number | null) => n == null ? "—" : "$" + n.toFixed(2);
const date = (d: string) => new Date(d).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "America/New_York" });
const plain = (text: string) => text.replaceAll("_"," ");

export function HorizonPicker({value, change}: {value: Horizon; change: (v: Horizon) => void}) {
  return <div className={styles.picker} role="group" aria-label="Holding period">
    {(Object.keys(horizons) as Horizon[]).map(id => <button key={id} type="button"
      aria-pressed={value === id} onClick={() => change(id)}>{horizons[id]}</button>)}
  </div>;
}

export function SignalSummary({ symbol, horizon, rows, source, unavailable, board, opportunity, event, indexOnly, tactical }: {
  symbol: string; horizon: Horizon; rows?: SwingReading[]; source?: string;
  unavailable: boolean; board?: OpportunityBoard; opportunity?: Opportunity; event?: SignalEvent; indexOnly: boolean; tactical?: TacticalReading | null;
}) {
  const [now, setNow] = useState<number | null>(null);
  useEffect(() => {
    const id = setTimeout(() => setNow(Date.now()), 0);
    const timer = setInterval(() => setNow(Date.now()), 5000);
    return () => { clearTimeout(id); clearInterval(timer); };
  }, []);
  const swing = rows?.find(r => r.horizon === horizon);
  const intraday = horizon === "intraday";
  const stamp = swing?.as_of;
  const side = intraday ? event?.side === "call" ? "bullish" : event ? "bearish" : null : swing?.direction;
  let state = "Checking", reason = "Loading completed sessions…";
  let levels = false;
  if (indexOnly) {
    state = "Index"; reason = symbol === "SPX" ? "SPX uses its own entry rules below the chart." : "Price context only. Swing scans cover stocks and ETFs.";
  } else if (unavailable) {
    state = "Unavailable"; reason = "Refresh failed. Signals paused.";
  } else if (intraday && board && now) {
    const age = now - Date.parse(board.evaluated_at);
    if (!board.session_open) { state = "Closed"; reason = "Intraday signals resume during regular hours."; }
    else if (!(age >= -5000 && age <= 45000)) { state = "Stale"; reason = "Awaiting an updated scan."; }
    else if (!opportunity || !opportunity.frames.some(f => f.health === "ready")) {
      state = board.status === "warming" ? "Checking" : "Unavailable";
      reason = opportunity ? "No complete intervals available." : "Waiting for scanner coverage.";
    } else if (!event || !currentEvent(event, now)) { state = "Wait"; reason = event ? "Selected setup is historical." : "No active closed-bar setup."; }
    else if (opportunity.frames.find(f => f.timeframe === event.timeframe)?.health !== "ready") {
      state = "Unavailable"; reason = "Source bars are incomplete or stale.";
    } else {
      const ok = alertEligible(opportunity,event,board,now);
      state = ok ? plain(side ?? "") + " setup" : "No trade";
      reason = [event.timeframe, event.pattern, plain(event.alignment), ...event.trade_map.reasons.map(plain),
        ...(!ok && event.trade_map.popup_qualified && ["aligned","retracement_context"].includes(event.alignment) ? ["alert window or data checks failed"] : [])].join(" · ");
      levels = ok;
    }
  } else if (!intraday && swing) {
    if (swing.health !== "ready" || !stamp || swing.state === "unavailable") state = "Unavailable";
    else if (swing.state === "wait" || side === "neutral") state = "Wait";
    else {
      levels = true;
      state = (swing.state === "breakout" ? "Breakout" : "Watch") + " · " + side;
    }
    reason = swing.reason;
  } else if (!intraday && rows) { state = "Unavailable"; reason = "No completed swing history."; }
  const map = intraday ? event?.trade_map : swing;
  const demo = /demo|synthetic/i.test(source ?? "");
  return <section className={styles.summary} aria-label="Signal summary">
    <div className={styles.heading}>
      <strong>{symbol}</strong><span>{horizons[horizon]}</span>
      <b data-side={levels ? side : undefined}>{state}</b>
      <small>{demo ? "Synthetic demo" : "Research"}{stamp && " · " + date(stamp) + " close"}</small>
    </div>
    <div className={styles.body}>
      <p>{reason}</p>
      {levels && <div className={styles.metrics}>
        {swing && <span>Close <b>{price(swing.close)}</b></span>}
        <span>{intraday ? "Trigger" : "Break level"} <b>{price(map?.trigger)}</b></span>
        <span>Invalidation <b>{price(map?.invalidation)}</b></span>
        {swing?.change_pct != null && <span>{swing.lookback} sessions <b>{swing.change_pct > 0 ? "+" : ""}{swing.change_pct.toFixed(1)}%</b></span>}
      </div>}
    </div>
    {!indexOnly && !unavailable && rows && <WorkbookEvidence
      key={symbol} reading={tactical?.as_of === rows[0]?.as_of ? tactical : null}
      horizon={horizon} setup={levels ? side : null}
      timing={intraday && board?.session_open && now && now - Date.parse(board.evaluated_at) <= 45000
        ? opportunity?.frames.find(f => f.timeframe === (event && currentEvent(event, now) ? event.timeframe : "15m") && f.health === "ready")
        : undefined} />}
    {!intraday && rows && !unavailable && <details>
      <summary>Compare periods</summary>
      {rows.map(r => <div key={r.horizon} className={styles.row}><span>{horizons[r.horizon]}</span>
        <b>{r.health === "ready" ? r.direction + " · " + r.state : r.health}</b>
        <span>{r.health === "ready" && r.change_pct != null ? r.change_pct.toFixed(2)+"%" : "—"}</span></div>)}
      <p>{source} · Periods indicate intended holding time. Breakouts use completed daily closes. Percentages show past changes over 5, 15, 63 and 126 sessions.</p>
    </details>}
  </section>;
}
