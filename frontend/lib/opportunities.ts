import type { PricePoint } from "./types";

export const FRAMES = ["1m", "5m", "15m", "30m", "1h", "2h", "4h", "1D"] as const;
export type ResearchFrame = typeof FRAMES[number];
export type ResearchSide = "call" | "put";
export interface ResearchMap {
  trigger: number; invalidation: number; target_1: number; target_2: number;
  risk: number; risk_atr: number; obstacle: number | null; room_r: number | null;
  popup_qualified: boolean; reasons: string[];
}
export interface SignalEvent {
  id: string; symbol: string; timeframe: ResearchFrame; side: ResearchSide;
  pattern: "breakout" | "reclaim"; source_start: string; source_end: string;
  confirmed_at: string; received_at: string; expires_at: string;
  validity: "active" | "expired" | "invalidated" | "target_reached"; validity_reason: string;
  evidence: string[]; trade_map: ResearchMap; alignment: string; alignment_as_of: string | null;
  alert_ready_at: string | null; research_only: true;
  alert_eligible: boolean;
}
export interface MomentumPulse {
  rsi: number; spread: number; bias: "bullish" | "bearish" | "neutral";
}
export interface TacticalReading {
  as_of: string;
  votes: Record<"rsi" | "vcf" | "iv_z" | "vrp" | "dma", boolean | null>;
  rsi_21: number; dma_spread: number; hv_63_minus_21: number;
  vix_z: number | null; vix_gap_5: number | null; rvx_gap_21: number | null; rvx_gap_50: number | null;
  rvx_cross_21: "positive" | "negative" | null; rvx_cross_50: "positive" | "negative" | null; score_5: number | null;
  regime: {leader: string | null; breadth: Record<string, number | null>; missing: string[]};
  condition: "long" | "exit" | "wait" | "unavailable"; new_condition: boolean;
  research_only: true; execution_eligible: false;
}

export interface FrameReading {
  pulse?: MomentumPulse | null;
  timeframe: ResearchFrame; state: "off" | "developing_call" | "developing_put" | "confirmed_call" | "confirmed_put";
  bias: "bullish" | "bearish" | "neutral"; health: "ready" | "warming" | "missing" | "stale";
  as_of: string | null; ema_9: number | null; ema_21: number | null; atr: number | null;
  rsi: number | null; rvol: number | null; reason: string; event_id: string | null;
}
export type SwingHorizon = "days" | "weeks" | "months" | "position";
export interface SwingReading {
  horizon: SwingHorizon; lookback: number; health: "ready" | "missing" | "stale";
  as_of: string | null; direction: "bullish" | "bearish" | "neutral";
  state: "breakout" | "watch" | "wait" | "unavailable";
  close: number | null; change_pct: number | null; trigger: number | null;
  invalidation: number | null; reason: string; research_only: true;
}
export interface SwingSnapshot {
  tactical?: TacticalReading | null;
  symbol: string; source: string; generated_at: string; as_of: string | null;
  swings: SwingReading[]; research_only: true; execution_eligible: false;
}
export interface Opportunity {
  tactical?: TacticalReading | null;
  symbol: string; name: string; price: number | null; average_dollar_volume: number;
  frames: FrameReading[]; swings: SwingReading[]; events: SignalEvent[]; headline: ResearchSide | null;
  headline_event_id: string | null; alignment: string; active_aligned: number; supporting: number;
  off: number; unknown: number; research_only: true;
}
export interface OpportunityBoard {
  generated_at: string; evaluated_at: string; session_open: boolean;
  status: "warming" | "ready" | "partial" | "unavailable"; source: string; profile: string;
  discovered_count: number; selected_count: number; warmed_count: number; unavailable_count: number;
  opportunities: Opportunity[]; notes: string[]; research_only: true; execution_eligible: false;
}
export interface HorizonLeg {
  symbol: string; side: ResearchSide; expiration: string; strike: number;
  bid: number | null; ask: number | null; bid_size: number | null; ask_size: number | null;
  quote_at: string | null; quote_age_seconds: number | null; freshness: "fresh" | "stale" | "unknown" | "invalid";
  midpoint: number | null; spread_fraction: number | null; open_interest: number | null;
  open_interest_date: string | null; volume: number | null; iv: number | null;
  delta: number | null; gamma: number | null; theta: number | null; vega: number | null;
  expiry_move: number | null; diagnostics: string[];
}
export interface HorizonBucket {
  label: string; min_dte: number; max_dte: number; target_dte: number;
  status: "available" | "unavailable"; reason: string; expiration: string | null; dte: number | null;
  strike: number | null; call: HorizonLeg | null; put: HorizonLeg | null; evidence: string[];
}
export interface HorizonComparison {
  volatility?: import("./types").VolatilityLens | null;
  symbol: string; underlying_price: number | null; underlying_at: string | null;
  generated_at: string; source: string; buckets: HorizonBucket[]; research_only: true;
  execution_eligible: false; boundary: string;
}

export function quoteFreshness(leg: HorizonLeg, now: number): HorizonLeg["freshness"] {
  if (leg.bid == null || leg.ask == null) return "unknown";
  if (!Number.isFinite(leg.bid) || !Number.isFinite(leg.ask) || leg.bid <= 0 || leg.bid > leg.ask) return "invalid";
  if (leg.freshness === "invalid") return "invalid";
  const age = leg.quote_at ? (now - Date.parse(leg.quote_at)) / 1000 : NaN;
  if (!Number.isFinite(age)) return "unknown";
  return age < -5 ? "invalid" : age > 30 ? "stale" : "fresh";
}
export function currentEvent(event: SignalEvent, now: number) {
  return event.validity === "active" && Date.parse(event.confirmed_at) <= now && Date.parse(event.expires_at) > now;
}
export function alertEligible(item: Opportunity, event: SignalEvent, board: OpportunityBoard, now: number) {
  const frame = item.frames.find(f => f.timeframe === event.timeframe);
  const age = now - Date.parse(board.evaluated_at);
  const eventAge = now - Date.parse(event.confirmed_at);
  const windowMinutes = {"1m":1,"5m":5,"15m":15,"30m":30,"1h":60,"2h":120,"4h":240,"1D":390}[event.timeframe];
  return board.session_open && board.status !== "unavailable" && age >= -5_000 && age <= 45_000 &&
    frame?.health === "ready" && currentEvent(event, now) && event.alert_eligible && Boolean(event.alert_ready_at) && eventAge <= windowMinutes*60_000 &&
    ["aligned", "retracement_context"].includes(event.alignment) && event.trade_map.popup_qualified;
}
/** Baseline first/reconnected snapshots; alert once per event, never once per refresh. */
export function newAlerts(board: OpportunityBoard, seen: Set<string>, baseline: boolean, now: number) {
  const alerts: SignalEvent[] = [];
  for (const item of board.opportunities) for (const event of item.events) {
    if (!alertEligible(item, event, board, now)) continue;
    if (!baseline && !seen.has(event.id)) alerts.push(event);
    seen.add(event.id);
  }
  while (seen.size > 10_000) seen.delete(seen.values().next().value!);
  return alerts;
}
export function liveNotifications(board: OpportunityBoard | undefined, alerts: SignalEvent[], now: number) {
  if (!board) return [];
  return alerts.flatMap(alert => {
    const item=board.opportunities.find(o => o.symbol === alert.symbol);
    const current=item?.events.find(e => e.id === alert.id);
    return item && current && alertEligible(item,current,board,now) ? [current] : [];
  });
}
export function coalesceAlerts(events: SignalEvent[], now: number) {
  const groups = new Map<string,SignalEvent[]>();
  for (const event of events.filter(e => currentEvent(e,now))) {
    const key = `${event.symbol}:${event.side}`;
    const group = groups.get(key) ?? [];
    if (!group.some(e => e.id === event.id)) group.push(event);
    groups.set(key,group);
  }
  return [...groups.values()];
}
export interface BubblePoint { event: SignalEvent; timestamp: string; high: number; low: number; stack: number; events?: SignalEvent[] }
/** Anchor at the candle whose CLOSE made confirmation knowable, never its earlier open. */
export function chartBubbles(events: SignalEvent[], bars: PricePoint[], ends: string[], now: number): BubblePoint[] {
  const result: BubblePoint[] = [];
  const groups = new Map<string, BubblePoint>();
  const ordered = [...events].sort((a,b) => FRAMES.indexOf(a.timeframe)-FRAMES.indexOf(b.timeframe) || a.confirmed_at.localeCompare(b.confirmed_at));
  for (const event of ordered) {
    const confirmed = Date.parse(event.confirmed_at);
    if (!Number.isFinite(confirmed) || confirmed > now) continue;
    const index = bars.findIndex((b,i) => Date.parse(b.timestamp) < confirmed && Date.parse(ends[i]) >= confirmed && Date.parse(ends[i]) <= now);
    if (index < 0 || bars[index].high == null || bars[index].low == null) continue;
    const bar = bars[index], key = `${bar.timestamp}:${event.side}`;
    const group = groups.get(key);
    if (group) {
      if (!group.events!.some(e => e.id === event.id)) group.events!.push(event);
      // Keep the latest confirmation as the click-through representative.
      if (event.confirmed_at > group.event.confirmed_at) group.event = event;
    } else {
      const point = {event, events: [event], timestamp: bar.timestamp, high: bar.high!, low: bar.low!, stack: 0};
      groups.set(key, point);
      result.push(point);
    }
  }
  return result;
}

export function pairSummary(bucket: HorizonBucket, now: number) {
  const { call, put } = bucket;
  if (!call || !put || bucket.status !== "available" || call.strike !== put.strike
    || call.expiration !== put.expiration || [call, put].some(leg => quoteFreshness(leg, now) !== "fresh")) return null;
  const sum = (key: "gamma" | "theta" | "vega" | "midpoint") =>
    call[key] != null && put[key] != null ? call[key] + put[key] : null;
  return {
    gamma: sum("gamma"), theta: sum("theta"), vega: sum("vega"), mid: sum("midpoint"),
    crossing: (call.ask! - call.bid! + put.ask! - put.bid!),
  };
}

/** Keep swing order stable across intraday signals, including while new bars warm. */
export function swingRows(items: Opportunity[], horizon: SwingHorizon) {
  const rank = {breakout: 0, watch: 1, wait: 2, unavailable: 3};
  return items.map(item => {
    const reading = item.swings?.find(r => r.horizon === horizon);
    return { item, reading, order: reading?.health === "ready" ? rank[reading.state] : 3 };
  }).sort((a,b) => a.order - b.order ||
      b.item.average_dollar_volume - a.item.average_dollar_volume || a.item.symbol.localeCompare(b.item.symbol));
}

/** Keep a daily confirmation on the same close as its price setup. */
export function workbookLong(item: Opportunity, reading?: SwingReading) {
  const t = item.tactical;
  return reading?.health === "ready" && reading.state === "breakout" &&
    reading.direction === "bullish" && t?.condition === "long" &&
    t.as_of === reading.as_of && t.score_5 != null;
}

export function pulseAgrees(item: Opportunity, now: number) {
  const event = item.events.find(e => e.id === item.headline_event_id && currentEvent(e, now));
  const frame = item.frames.find(f => f.timeframe === event?.timeframe);
  return !!event && frame?.health === "ready" && frame.event_id === event.id &&
    frame.pulse?.bias === (event.side === "call" ? "bullish" : "bearish");
}
