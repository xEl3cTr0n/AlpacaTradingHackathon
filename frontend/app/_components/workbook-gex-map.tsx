"use client";

import { useState } from "react";
import type { WorkbookGexSnapshot } from "@/lib/types";
import { groupContextLevels } from "@/lib/context-levels-plugin";

/** A dated price map, explicitly separate from the informational cash-index feed. */
export function WorkbookGexMap({ data, zones }: { data: WorkbookGexSnapshot; zones: boolean }) {
  const [all, setAll] = useState(false);
  const pad = Math.max(data.bucket_width * 4, data.average_source_spot * .002);
  const min = all ? Math.min(...data.zones.map(z => z.lower), data.average_source_spot) - data.bucket_width * 4 : data.average_source_spot - pad;
  const max = all ? Math.max(...data.zones.map(z => z.upper), data.average_source_spot) + data.bucket_width * 4 : data.average_source_spot + pad;
  const y = (price: number) => 35 + (max-price)/(max-min)*320;
  const colors: Record<string, string> = { "Put wall": "#ef5350", "Call wall": "#fbbf24", "Key gamma": "#e879f9", "Key delta": "#38bdf8", "Hedge wall": "#a78bfa" };
  const visible = data.zones.filter(z => z.upper >= min && z.lower <= max);
  const labels = groupContextLevels(visible.map(z => ({...z, color: colors[z.title], dashed: false})));
  const spotLabelY = Math.min(365, Math.max(y(data.average_source_spot)+18,
    ...visible.filter(z => z.lower <= data.average_source_spot && z.upper >= data.average_source_spot).map(z => y(z.lower)+18)));
  const dateWindow = data.window_start === data.window_end ? data.window_end : `${data.window_start} → ${data.window_end}`;
  return <section className="workbook-gex-map" aria-label="SPX saved workbook hybrid price map">
    <div className="workbook-map-heading"><div><strong>SPX hybrid level map</strong><p>{dateWindow} · daily research · {data.bucket_width}-point strike buckets</p></div><button type="button" aria-pressed={all} onClick={() => setAll(v => !v)}>{all ? "Near source spot" : "Show all levels"}</button></div>
    <p className="workspace-warning">Saved workbook research. Index candles use a separate informational feed; this map is not a live quote.</p>
    <svg viewBox="0 0 760 390" role="img" aria-label={`Dated SPX price map with ${visible.length} exact levels and their aggregation bounds`}>
      {Array.from({length:5}, (_,i) => min+(max-min)*i/4).map(p => <g key={p}><line x1="20" x2="638" y1={y(p)} y2={y(p)} stroke="#253248" /><text x="650" y={y(p)+4} fill="#94a3b8" fontSize="12">{p.toFixed(2)}</text></g>)}
      {visible.map(z => <g key={z.title}><title>{z.title}: {z.price}; bucket {z.lower}–{z.upper}. {z.construction}</title>{zones && <rect x="24" y={y(z.upper)} width="610" height={y(z.lower)-y(z.upper)} fill={colors[z.title]} fillOpacity=".2" stroke={colors[z.title]} strokeOpacity=".55" />}<line x1="24" x2="634" y1={y(z.price)} y2={y(z.price)} stroke={colors[z.title]} /></g>)}
      {labels.map(g => <text key={g.price} x="32" y={Math.max(18,y(zones ? Math.max(...g.members.map(z => z.upper!)) : g.price)-9)} fill={g.color} fontSize="13">{g.titles.join(" / ")} · {g.price.toFixed(2)}{zones ? ` · ${g.members[0].lower!.toFixed(2)}–${g.members[0].upper!.toFixed(2)}` : ""}</text>)}
      <line x1="24" x2="634" y1={y(data.average_source_spot)} y2={y(data.average_source_spot)} stroke="#e2e8f0" strokeDasharray="3 5" />
      <text x="330" y={spotLabelY} fill="#e2e8f0" fontSize="12">Average source spot · {data.average_source_spot.toFixed(2)}</text>
      <text x="24" y="382" fill="#94a3b8" fontSize="11">PRICE MAP · NO CANDLES · NO OVERNIGHT OHLC</text>
    </svg>
    <p>{data.zones.length-visible.length > 0 ? `${data.zones.length-visible.length} more levels outside this price window. ` : ""}Shaded height follows actual bucket prices. Buckets describe aggregation, not a validated trading range.</p>
    <details><summary>Source, levels &amp; refresh instructions</summary><p>{data.source} · {data.method} · {data.bucket_count} populated buckets. Configured window: {dateWindow}.</p><p>Saved {new Date(data.saved_at).toLocaleString()}. Source timestamp timezone and publication time are unverified. This is dated research, not a current quote.</p><ol><li>Set the data folder and profile dates/strike bounds in the repair workbook.</li><li>Run <b>RunGammaProfile</b> successfully, then <b>Save</b>. GetCharts draws Excel charts only.</li><li>Use Refresh overlays or wait for the next minute refresh. Unsaved edits are not imported.</li></ol><ul>{data.zones.map(z => <li key={z.title}>{z.title}: {z.price.toFixed(2)} · {z.lower.toFixed(2)}–{z.upper.toFixed(2)} · {z.construction}</li>)}</ul><p>Overlays become available from the local save time. Only the latest saved snapshot is retained; historical replay needs archived snapshots. Paper-entry and managed-exit rules are unchanged.</p></details>
  </section>;
}
