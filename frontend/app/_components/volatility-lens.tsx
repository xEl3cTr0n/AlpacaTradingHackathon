import { pairSummary, type HorizonComparison } from "@/lib/opportunities";

const fmt = (n: number | null | undefined, d = 2) => n == null ? "—" : n.toFixed(d);
const pct = (n: number | null | undefined) => n == null ? "—" : fmt(100 * n, 1) + "%";

export function VolatilityPanel({ data, now }: { data: HorizonComparison; now: number }) {
  const v = data.volatility;
  if (!v) return null;
  const pairs = data.buckets.map(b => pairSummary(b, now));
  const spotAge = data.underlying_at ? now - Date.parse(data.underlying_at) : NaN;
  const spotOK = spotAge >= -5000 && spotAge <= 60000;
  const front = spotOK && pairs[0] ? v.front_iv : null;
  const back = spotOK && pairs[1] ? v.back_iv : null;
  const iv = front && back ? v.iv_8d : null;
  const move = iv && data.underlying_price ? data.underlying_price * iv * Math.sqrt(8 / 365) : null;
  const ref = v.prior_close;
  const daily = ref && iv ? ref * iv / Math.sqrt(252) : null;
  const distance = daily && ref && data.underlying_price ? (data.underlying_price - ref) / daily : null;
  const ratio = iv && v.realized_20d != null ? v.realized_20d / iv : null;
  const metrics = [
    ["Prior close", ref ? "$"+fmt(ref) : "—"],
    ["1 session · ±1σ", daily && ref ? "$"+fmt(ref-daily)+" – "+fmt(ref+daily) : "—"],
    ["Move from close", distance != null ? (distance > 0 ? "+" : "")+pct(distance)+" of 1σ" : "—"],
    ["RV / IV", ratio != null ? fmt(ratio)+"×" : "—"],
    ["8D ATM IV", pct(iv)],
    ["20D realized", pct(v.realized_20d)],
    ["IV − realized", iv && v.realized_20d != null ? fmt(100 * (iv - v.realized_20d), 1) + " pts" : "—"],
    ["8D move", move ? "±$" + fmt(move) : "—"],
    ["Front / back IV", pct(front) + " / " + pct(back)],
    ["Rank / percentile", iv ? pct(v.rank) + " / " + pct(v.percentile) : "—"],
  ];
  return <section className="iv-lens" aria-label="Volatility and execution costs">
    <div className="research-board-heading"><strong>Volatility · {data.symbol}</strong>
      <small>{v.history_days}/252 daily IV observations{v.history_start && " · " + v.history_start + " to " + v.history_end}</small></div>
    <dl>{metrics.map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}</dl>
    <small>{!spotOK ? "Underlying stale or unavailable" : v.iv_8d && !iv ? "Quotes aged out" : v.note}
      {" · "}Realized through {v.realized_through ?? "—"} · Signed flow unavailable</small>
    <p>Daily band uses the prior close × current 8-day IV ÷ √252. Signed distance can exceed 100%. RV uses 20 past returns. {v.history_days < 252 && "Rank needs 252 observations."}</p>
    <details><summary>Long straddle · Greeks and spread cost</summary>
      <div className="table-scroll"><table>
        <thead><tr><th>Expiry</th><th>Mid</th><th>Round trip</th><th>Γ</th><th>Θ</th><th>Vega</th></tr></thead>
        <tbody>{pairs.map((pair,i) => <tr key={data.buckets[i].label}>
          <th>{data.buckets[i].expiration ?? data.buckets[i].label}</th>
          <td>{fmt(pair?.mid)}</td><td>{fmt(pair?.crossing)}</td><td>{fmt(pair?.gamma,4)}</td>
          <td>{fmt(pair?.theta,3)}</td><td>{fmt(pair?.vega,3)}</td>
        </tr>)}</tbody>
      </table></div>
      <small>One call + one put per expiry. Per-share premium and cost assume unchanged quotes and crossing both spreads twice at half-spread per fill. Fees excluded. IV uses interpolated total variance. The move is an eight-day estimate. History keeps the latest qualifying sample per observed day. Gaps are possible.</small>
    </details>
  </section>;
}
