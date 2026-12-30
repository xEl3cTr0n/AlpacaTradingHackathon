import type { FrameReading, TacticalReading, SwingHorizon } from "@/lib/opportunities";
import styles from "./signal-summary.module.css";

const rule = {long: "Long filter met", exit: "Exit long", wait: "Wait", unavailable: "Unavailable"};
const number = (n: number | null) => n == null ? "—" : n.toFixed(2);
const stamp = (time: string) => new Date(time).toLocaleDateString("en-US", {
  timeZone: "America/New_York", month: "short", day: "numeric"
});

export function WorkbookEvidence({ reading: t, horizon, setup, timing }: {
  reading?: TacticalReading | null; horizon: SwingHorizon | "intraday";
  setup?: string | null; timing?: FrameReading;
}) {
  const pulse = timing?.pulse;
  const timingText = pulse && timing ? timing.timeframe + " momentum · " + pulse.bias : null;
  if (!t) return <div className={styles.note}>{timingText && timingText + " · "}Daily model unavailable · needs 64 consecutive valid sessions</div>;
  const factors = [
    ["RSI 21 ≥ 50", t.rsi_21, t.votes.rsi],
    ["HV 63 − HV 21 > 0", t.hv_63_minus_21, t.votes.vcf],
    ["VIX z-score 21 < 0", t.vix_z, t.votes.iv_z],
    ["VIX − HV 5 · 5-day mean > 0", t.vix_gap_5, t.votes.vrp],
    ["SMA 5 − 21 · 5-day mean > 0", t.dma_spread, t.votes.dma],
  ] as const;
  const leader = t.regime.leader;
  const breadth = Object.entries(t.regime.breadth);
  const complete = breadth.length === 4 && breadth.every(([,v]) => v != null);
  const score = t.score_5 == null ? "Partial votes" : t.score_5.toFixed(1) + "/5";
  const slowView = horizon === "months" || horizon === "position";
  const gap = slowView ? t.rvx_gap_50 : t.rvx_gap_21;
  const cross = slowView ? t.rvx_cross_50 : t.rvx_cross_21;
  const clash = setup === "bearish" && t.condition === "long" || setup === "bullish" && t.condition === "exit";
  return <details className={styles.model}>
    <summary>
      {timingText && <span>{timingText} · </span>}
      <strong>Daily model · {score}</strong> · {t.new_condition ? "New · " : ""}{rule[t.condition]}
      {clash && <b> · Conflicts with setup</b>}
      {leader && <span> · {leader}</span>}
      {horizon !== "intraday" && <span> · {slowView ? "50" : "21"}d gap {number(gap)}{cross && " · Turned " + cross}</span>}
    </summary>
    {timing && pulse && <p>{timing.timeframe} closed bars · RSI 14 {number(pulse.rsi)} · SMA 6 − 13 smoothed over 4 bars {number(pulse.spread)}. Both must agree for directional momentum.</p>}
    <p>{stamp(t.as_of)} close · Each yes adds one point. The headline averages five complete daily scores. Missing inputs stay blank.</p>
    <div className={styles.factors}>
      {factors.map(([label,value,yes]) => <div key={label}><span>{label}</span><b>{number(value)}</b>
        <strong data-yes={yes}>{yes == null ? "—" : yes ? "Yes" : "No"}</strong></div>)}
    </div>
    <p><strong>Market regime · {leader ?? (complete ? "Tied" : "Insufficient data")}</strong> · 19-session average across the four baskets
      {t.regime.missing.length > 0 && " · Missing " + t.regime.missing.join(", ")}</p>
    <div className={styles.breadth}>{breadth.map(([name,v]) => <span key={name} data-leading={leader === name}>{name} {v == null ? "—" : Math.round(100*v)+"%"}</span>)}</div>
    <p>Disinflation or reflation requires ≥1.5 for a long. Stagflation or deflation requires ≥3.5 to exit a long. An exit alone never confirms a short.</p>
    <p><strong>RVX − HV 21</strong> · 21-day mean {number(t.rvx_gap_21)} · 50-day mean {number(t.rvx_gap_50)} volatility points. A positive gap means the index volatility estimate exceeded realized stock volatility on average. These are index proxies, separate from the ticker’s option IV.</p>
  </details>;
}
