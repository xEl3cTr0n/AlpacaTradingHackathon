import type { DecisionSnapshot } from "@/lib/types";

const pct = (value?: number | null) => value == null ? "N/A" : (value * 100).toFixed(1) + "%";
const quad = (value: string) => value.replace("quad_", "Q").replace("unavailable", "N/A").toUpperCase();

export function MarketLayers({ snapshot }: { snapshot: DecisionSnapshot }) {
  const macro = snapshot.market_layers.macro;
  const bottom = snapshot.market_layers.bottom_up;
  const micro = snapshot.options_microstructure;
  const mood = snapshot.market_layers.mood_vibe;

  return (
    <details className="panel layered-market">
      <summary>Review evidence · economy, breadth and positioning</summary>
      <div className="layer-stack">
        <article className="market-layer macro-layer"><div className="layer-index">01</div><div className="layer-copy"><span>Top-down · GDP / CPI</span><h3>Macro {quad(macro.quadrant)}</h3><strong>{macro.label}</strong><p>{macro.rationale}</p></div><dl><div><dt>Real GDP YoY</dt><dd>{pct(macro.real_gdp_yoy)}</dd></div><div><dt>CPI YoY</dt><dd>{pct(macro.cpi_yoy)}</dd></div><div><dt>Cadence</dt><dd>6 hours</dd></div></dl></article>
        <div className="layer-connector" aria-hidden="true"><span /></div>
        <article className="market-layer bottom-layer"><div className="layer-index">02</div><div className="layer-copy"><span>Bottom-up · ETFs / securities</span><h3>Market {quad(bottom.quadrant)}</h3><strong>{bottom.label}</strong><p>{bottom.rationale}</p></div><dl><div><dt>Trend</dt><dd>{bottom.trend_positive ? "Positive" : "Non-positive"}</dd></div><div><dt>Breadth</dt><dd>{pct(snapshot.sector_rotation.breadth)}</dd></div><div><dt>Cadence</dt><dd>Agent run</dd></div></dl></article>
        <div className="layer-connector" aria-hidden="true"><span /></div>
        <article className="market-layer micro-layer"><div className="layer-index">03</div><div className="layer-copy"><span>Microstructure of Options Order Dynamics</span><h3>MOOD {mood.mood.toUpperCase()}</h3><strong>VIBE · {mood.vibe.toUpperCase()}</strong><p>{mood.rationale}</p></div><dl><div><dt>Key gamma</dt><dd>{micro.key_gamma_strike?.toFixed(0) ?? "N/A"}</dd></div><div><dt>Hedge wall</dt><dd>{micro.hedge_wall?.toFixed(0) ?? "N/A"}</dd></div><div><dt>Trapdoor</dt><dd>{micro.put_directional_bias?.toFixed(0) ?? "N/A"}</dd></div></dl></article>
      </div>
    </details>
  );
}
