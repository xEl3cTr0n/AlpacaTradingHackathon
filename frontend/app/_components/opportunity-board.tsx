"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { FRAMES, currentEvent, coalesceAlerts, liveNotifications, type Opportunity, type OpportunityBoard, type SignalEvent, type SwingHorizon, type SwingReading, swingRows, workbookLong, pulseAgrees } from "@/lib/opportunities";

import styles from "./opportunity-board.module.css";

function easternTime(stamp: string | null | undefined) {
  return stamp ? new Date(stamp).toLocaleString("en-US", {
    timeZone: "America/New_York", month: "short", day: "numeric", hour: "numeric", minute: "2-digit",
  }) + " ET" : "Unknown";
}

function useResearchClock() {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => { const timer = setInterval(() => setNow(Date.now()), 5_000); return () => clearInterval(timer); }, []);
  return now;
}
export function OpportunityTiles({ board, failed, selected, onSelect, onEvent, alerts, onDismiss, expanded, onExpand, horizon = "intraday" }: {
  board?: OpportunityBoard; failed: boolean; selected: string; onSelect: (symbol: string) => void;
  onEvent: (event: SignalEvent) => void; alerts: SignalEvent[]; onDismiss: () => void;
  expanded: boolean; onExpand: () => void; horizon?: SwingHorizon | "intraday";
}) {
  const now = useResearchClock();
  const [mode, setMode] = useState<"setups" | "all" | "pulse">("setups");
  const [swingMode, setSwingMode] = useState<"all" | "setups" | "breakout" | "workbook">("setups");
  const intraday = horizon === "intraday";
  const [sound, setSound] = useState(false);
  const audio = useRef<AudioContext | null>(null), sounded = useRef<string | undefined>(undefined);
  const boardAge = board ? now-Date.parse(board.evaluated_at) : NaN;
  const available = Boolean(board && !failed && board.status !== "unavailable");
  const fresh = available && boardAge >= -5_000 && (!intraday || !board?.session_open || boardAge <= 45_000);
  const notifications = useMemo(() => failed || !intraday ? [] : liveNotifications(board,alerts,now), [failed,intraday,board,alerts,now]);
  const items = !intraday ? [] : board?.opportunities.filter(o => mode === "all" || (fresh &&
    (mode === "pulse" ? board.session_open && pulseAgrees(o, now) :
      o.events.some(e => e.id === o.headline_event_id && currentEvent(e, now))))) ?? [];
  const swing = useMemo(() => intraday ? [] : swingRows(board?.opportunities ?? [], horizon), [board, intraday, horizon]);
  const showing = swing.filter(({ reading, item }) => swingMode === "workbook"
    ? fresh && workbookLong(item, reading)
    : swingMode === "all" ||
    (fresh && reading?.health === "ready" && (reading.state === "breakout" || (swingMode === "setups" && reading.state === "watch"))));
  const completed = intraday ? board?.warmed_count ?? 0 : swing.filter(row => row.reading?.health === "ready").length;
  const total = board?.selected_count ?? 0;
  const stamp = intraday ? board?.evaluated_at : swing.find(row => row.reading?.health === "ready")?.reading?.as_of;
  useEffect(() => {
    const event = notifications[0], context = audio.current;
    if (!sound || !context || !event || event.id === sounded.current || !fresh || !board?.session_open || !currentEvent(event, now)) return;
    sounded.current = event.id;
    const oscillator = context.createOscillator(), gain = context.createGain();
    oscillator.frequency.value = event.side === "call" ? 880 : 660;
    gain.gain.setValueAtTime(.06, context.currentTime);
    gain.gain.exponentialRampToValueAtTime(.001, context.currentTime+.18);
    oscillator.connect(gain); gain.connect(context.destination);
    oscillator.start(); oscillator.stop(context.currentTime+.2);
  }, [notifications, sound, fresh, board?.session_open, now]);
  useEffect(() => () => { void audio.current?.close(); }, []);
  function toggleSound() {
    if (!sound) {
      audio.current ??= new AudioContext(); void audio.current.resume();
      sounded.current = alerts[0]?.id;
    }
    setSound(value => !value);
  }
  return <section className="research-board" aria-label="Automatic research scanner">
    <div className="research-board-heading">
      <div><strong>{intraday ? "Intraday" : {days: "2–5 days", weeks: "1–3 weeks", months: "1–3 months", position: "3–6 months"}[horizon]}</strong>
        <small>{board?.source.startsWith("Synthetic") ? "Demo · synthetic data" : "Research only"}</small>
      </div>
      <div className={styles.actions}>
        {intraday && <button type="button" aria-pressed={sound} onClick={toggleSound}>{sound ? "Sound on" : "Sound off"}</button>}
        <button type="button" onClick={onExpand} aria-expanded={expanded}>{expanded ? "Compact" : "Expand"}</button>
      </div>
    </div>
    <div className={`research-board-controls ${styles.controls}`}>
      {intraday ? <select aria-label="Intraday signals" value={mode} onChange={e => setMode(e.target.value as typeof mode)}>
        <option value="setups">Active setups</option><option value="pulse">Momentum aligned</option><option value="all">All symbols</option>
      </select> : <select aria-label="Swing signals" value={swingMode} onChange={e => setSwingMode(e.target.value as typeof swingMode)}>
        <option value="setups">Breakouts + watch</option><option value="breakout">Breakouts</option><option value="workbook">Breakout + model long</option><option value="all">All symbols</option>
      </select>}
      {total > 0 && <span title={intraday ? "At least one interval ready" : "Latest complete daily history"}>{completed}/{total} covered</span>}
    </div>
    {total > 0 && completed < total && <progress className={styles.progress} aria-label="Symbol coverage" value={completed} max={total} />}
    <p className={failed || (board && !fresh) ? "workspace-warning" : "research-board-status"} role="status">
      {failed || board?.status === "unavailable" ? "Refresh unavailable · signals paused" :
        !board || !total && board.status === "warming" ? "Finding liquid stocks and ETFs…" :
        !fresh ? "Snapshot stale · signals paused" :
        intraday ? `${board.status === "warming" ? "Loading" : board.session_open ? "Scan" : "Closed"} · ${easternTime(stamp)}` :
        stamp ? `Daily close · ${easternTime(stamp)}` : "Daily history unavailable"}
    </p>
    {fresh && !intraday && swingMode === "workbook" && <p className="research-board-status">
      {swing.filter(({item}) => item.tactical && item.tactical.condition !== "unavailable").length}/{total} with a usable regime and vote score
    </p>}
    {notifications.length > 0 && <div className="research-alerts" role="status"><strong>New research setups</strong>{coalesceAlerts(notifications,now).map(group => <button type="button" key={group[0].symbol+group[0].side} onClick={() => onEvent(group[0])}>{group[0].symbol} {group[0].side.toUpperCase()} · {group.map(e => e.timeframe).join(" / ")}</button>)}<button type="button" onClick={onDismiss}>Dismiss</button></div>}
    <div className={`research-tile-list ${styles.list}`} key={horizon}>
      {items.map(item => <ResearchTile key={item.symbol} item={item} expanded={expanded} now={now} selected={selected === item.symbol} fresh={fresh} onSelect={onSelect} onEvent={onEvent} />)}
      {showing.map(({item, reading}) => <SwingTile key={item.symbol} item={item} reading={reading} expanded={expanded} fresh={fresh} selected={selected === item.symbol} onSelect={onSelect} />)}
    </div>
    {!items.length && !showing.length && fresh && (board?.status !== "warming" || (!intraday && completed > 0)) &&
      <p className="workspace-empty">{!total ? "No symbols qualified." : "No matching signals. Choose All symbols for the full scan."}</p>}
    <details className="research-method"><summary>Coverage & signal rules</summary><p>{board?.source ?? "Market data loading"}</p>
      {intraday ? <p>Select a symbol to inspect eight intervals. CALL/PUT shows a local setup on closed regular-session candles. Momentum aligned requires the current setup and fast RSI and moving averages to agree. Filters only change this list.</p> :
      <p>Breakouts close beyond the prior {benchmark[horizon]} sessions. Watch means the trend is near a range edge. The horizon describes a research window. Change measures past performance. Model long requires a bullish breakout plus the daily long condition. Filters only change this list.</p>}
      {board?.notes.map(note => <p key={note}>{note}</p>)}</details>
  </section>;
}

const benchmark = {days: 5, weeks: 15, months: 63, position: 126} as const;
function SwingTile({item, reading, selected, expanded, fresh, onSelect}: {
  item: Opportunity; reading?: SwingReading; selected: boolean; expanded: boolean; fresh: boolean; onSelect: (symbol: string) => void;
}) {
  const ready = fresh && reading?.health === "ready";
  const status = !fresh ? "Stale" : ready ? reading.state : reading?.health ?? "Missing";
  const change = ready ? reading.change_pct : null;
  const caption = ready && reading.direction !== "neutral" ? reading.direction + " · " + status : status;
  return <article className={`research-tile ${styles.swing} ${selected ? "selected" : ""}`}>
    <button type="button" aria-pressed={selected} onClick={() => onSelect(item.symbol)} title={item.name}>
      <span><strong>{item.symbol}</strong><span className={styles.state} data-direction={ready ? reading.direction : ""}>{caption}</span></span>
      <span><b>{ready && reading.close != null ? "$" + reading.close.toFixed(2) : "—"}</b><small>{change != null && `${reading?.lookback}d ${change > 0 ? "+" : ""}${change.toFixed(1)}%`}</small></span>
    </button>
    {ready && item.tactical?.score_5 != null && item.tactical.as_of === reading.as_of &&
      <div className={styles.model}>5-day votes {item.tactical.score_5.toFixed(1)}/5 · {item.tactical.condition === "exit" ? "Exit long" : item.tactical.condition === "long" ? "Long filter met" : item.tactical.condition === "wait" ? "Wait" : "Regime unclear"}</div>}
    {expanded && <p className="research-tile-caption">{fresh ? reading?.reason ?? "Missing daily candles" : "Refresh required"}</p>}
  </article>;
}

function ResearchTile({ item, expanded, selected, fresh, onSelect, onEvent, now }: {item: Opportunity; expanded: boolean; now: number; selected: boolean; fresh: boolean; onSelect: (symbol: string) => void; onEvent: (event: SignalEvent) => void}) {
  const headline = item.events.find(e => e.id === item.headline_event_id && currentEvent(e, now));
  return <article data-symbol={item.symbol} className={`research-tile ${selected ? "selected" : ""}`}>
    <button type="button" className="research-tile-title" aria-pressed={selected} onClick={() => onSelect(item.symbol)}><span><strong>{item.symbol}</strong><small>{item.name}</small></span><span><b>{item.price == null ? "—" : `$${item.price.toFixed(2)}`}</b><small>{fresh && headline ? headline.timeframe + " " + headline.side.toUpperCase() : !fresh ? "STALE" : item.frames.some(f => f.health === "ready") ? "OFF" : "NO DATA"}</small></span></button>
    {(expanded || selected) && <div className="research-frame-grid">{FRAMES.map(frame => {
      const reading = item.frames.find(f => f.timeframe === frame);
      const event = item.events.find(e => e.id === reading?.event_id && currentEvent(e, now));
      const healthy = fresh && reading?.health === "ready";
      const state = !fresh ? "STALE" : !healthy ? reading?.health.toUpperCase() ?? "UNKNOWN" : event ? event.side.toUpperCase() : reading?.state.startsWith("developing") ? "NEAR" : "OFF";
      return <button type="button" key={frame} className={`research-frame ${healthy && event ? event.side : "off"}`} onClick={() => event ? onEvent(event) : onSelect(item.symbol)} title={`${frame}: ${state}; bias ${reading?.bias ?? "unknown"}. ${reading?.reason ?? "No data"}`} aria-label={`${item.symbol} ${frame}: ${state}, ${reading?.bias ?? "unknown"} bias. ${reading?.reason ?? "No data"}`}><strong>{frame}</strong><b>{state}</b><small>{healthy ? reading?.bias === "bullish" ? "↑ bias" : reading?.bias === "bearish" ? "↓ bias" : "· neutral" : "? data"}</small></button>;
    })}</div>}
    {(headline || expanded || selected) && <p className="research-tile-caption">{headline ? headline.alignment.replaceAll("_", " ") : "No active local setup"} · {item.active_aligned} active · {item.supporting} supporting · {item.unknown} unknown</p>}
  </article>;
}

export function ResearchSignalDetail({ event, failed, health }: {event?: SignalEvent; failed: boolean; health?: string}) {
  const now = useResearchClock();
  return <section className="research-signal-detail" aria-label="Selected research signal">
    <strong>{event ? `${event.symbol} ${event.side.toUpperCase()} · ${event.timeframe} ${event.pattern}` : "Select a timeframe tile or chart bubble"}</strong>
    {event && <><p>{failed ? "Data refresh unavailable · research paused" : `${currentEvent(event, now) ? health === "ready" ? "Active research window" : "Source interval unavailable · context only" : event.validity === "active" ? "Research window expired" : event.validity_reason} · ${event.alignment.replaceAll("_", " ")}`}</p><div className="research-map"><span>Underlying trigger <b>${event.trade_map.trigger.toFixed(2)}</b></span><span>Invalidation <b>${event.trade_map.invalidation.toFixed(2)}</b></span><span>1R / 2R <b>${event.trade_map.target_1.toFixed(2)} / ${event.trade_map.target_2.toFixed(2)}</b></span></div><details><summary>Closed-bar evidence & risk</summary><p>Confirmed {new Date(event.confirmed_at).toLocaleString("en-US",{timeZone:"America/New_York",timeZoneName:"short"})} · expires {new Date(event.expires_at).toLocaleTimeString("en-US",{timeZone:"America/New_York",timeZoneName:"short"})}</p><p>Source {new Date(event.source_start).toLocaleTimeString("en-US",{timeZone:"America/New_York",timeZoneName:"short"})} → {new Date(event.source_end).toLocaleTimeString("en-US",{timeZone:"America/New_York",timeZoneName:"short"})} · received {new Date(event.received_at).toLocaleTimeString("en-US",{timeZone:"America/New_York",timeZoneName:"short"})}</p><ul>{[...event.evidence, ...event.trade_map.reasons].map(e => <li key={e}>{e}</li>)}</ul><p>Risk {event.trade_map.risk_atr.toFixed(2)} ATR · obstacle {event.trade_map.obstacle?.toFixed(2) ?? "none known"} · room {event.trade_map.room_r?.toFixed(2) ?? "unknown"}R</p></details></>}
    <small>Price-level research; no premium target, submitted stop, council approval or order authorization.</small>
  </section>;
}
