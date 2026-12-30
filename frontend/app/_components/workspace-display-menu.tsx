"use client";

import { useState } from "react";
import { LayoutDashboard, RotateCcw } from "lucide-react";
import { DEFAULT_DISPLAY, displayForSymbol, type DisplayPreferences } from "@/lib/display-preferences";
import type { WorkspacePreferences } from "@/lib/workspace-preferences";

const DENSITY_PRESETS = {
  compact: { levels: "nearest", bubbles: "compact", labels: "compact", indicators: "summary" },
  detailed: { levels: "all", bubbles: "comfortable", labels: "full", indicators: "full" },
} as const;

export function WorkspaceDisplayMenu({ symbol, preferences, update }: {
  symbol: string; preferences: WorkspacePreferences; update: (patch: Partial<WorkspacePreferences>) => void;
}) {
  const [scope, setScope] = useState<"shared" | "symbol">("shared");
  const values = scope === "shared" ? preferences.display : displayForSymbol(preferences, symbol);
  const currentDisplay = displayForSymbol(preferences, symbol);
  const hasOverride = Boolean(preferences.displayOverrides[symbol]);
  function applyQuickPreset(preset: keyof typeof DENSITY_PRESETS) {
    const patch = DENSITY_PRESETS[preset];
    update(hasOverride ? {
      displayOverrides: { ...preferences.displayOverrides, [symbol]: { ...preferences.displayOverrides[symbol], ...patch } },
    } : { display: { ...preferences.display, ...patch } });
  }
  function matchesPreset(preset: keyof typeof DENSITY_PRESETS) {
    return Object.entries(DENSITY_PRESETS[preset]).every(([key, value]) => currentDisplay[key as keyof DisplayPreferences] === value);
  }
  function edit(patch: Partial<DisplayPreferences>) {
    update(scope === "shared" ? { display: { ...preferences.display, ...patch } } : {
      displayOverrides: { ...preferences.displayOverrides, [symbol]: { ...preferences.displayOverrides[symbol], ...patch } },
    });
  }
  function clearOverride() {
    const overrides = { ...preferences.displayOverrides };
    delete overrides[symbol];
    update({ displayOverrides: overrides });
  }
  return <>
    <div className="chart-density-shortcuts" role="group" aria-label="Chart density">
      <span>Chart density</span>
      <button type="button" aria-pressed={matchesPreset("compact")} onClick={() => applyQuickPreset("compact")} title="Nearest levels, small bubbles and labels, collapsed study readouts">Compact chart</button>
      <button type="button" aria-pressed={matchesPreset("detailed")} onClick={() => applyQuickPreset("detailed")} title="All supplied levels, larger bubbles, full labels and study readouts">Detailed chart</button>
    </div>
    <details className="workspace-display-menu" onKeyDown={event => { if (event.key === "Escape") { event.currentTarget.open = false; event.currentTarget.querySelector("summary")?.focus(); } }}>
    <summary><LayoutDashboard size={15} aria-hidden="true" />Display settings</summary>
    <div className="workspace-display-panel" aria-label="Workspace display settings">
      <label>Apply changes to<select value={scope} onChange={event => setScope(event.target.value as typeof scope)}><option value="shared">Shared defaults</option><option value="symbol">{symbol} only</option></select></label>
      {hasOverride && <p>{symbol} has display overrides. <button type="button" onClick={clearOverride}>Use shared defaults for {symbol}</button></p>}
      <fieldset><legend>Layout</legend>
        <label>Workspace<select value={values.layout} onChange={event => edit({ layout: event.target.value as DisplayPreferences["layout"] })}><option value="scanner_chart">Scanner + chart</option><option value="chart_focus">Chart focus</option></select></label>
        <label className="display-check"><input type="checkbox" checked={values.showCompanion} onChange={event => edit({ showCompanion: event.target.checked })} />Companion chart</label>
        <form key={`${scope}:${values.companionSymbol}`} onSubmit={event => { event.preventDefault(); edit({ companionSymbol: String(new FormData(event.currentTarget).get("companion") ?? "").trim().toUpperCase() }); }}><label>Companion ticker<input name="companion" defaultValue={values.companionSymbol} pattern="[A-Za-z][A-Za-z.]{0,9}" maxLength={10} required autoComplete="off" spellCheck={false} /></label><button type="submit">Set ticker</button></form>
        <label className="display-check"><input type="checkbox" checked={values.showSidePanel} onChange={event => edit({ showSidePanel: event.target.checked })} />Levels and news side panel</label>
        <label>Scanner width · {values.scannerWidth}px<input type="range" min={340} max={440} step={10} value={values.scannerWidth} onChange={event => edit({ scannerWidth: Number(event.target.value) })} /></label>
      </fieldset>
      <fieldset><legend>Density</legend>
        <label>Context levels<select value={values.levels} onChange={event => edit({ levels: event.target.value as DisplayPreferences["levels"] })}><option value="all">All supplied levels</option><option value="nearest">Nearest above / below</option><option value="hidden">Hidden</option></select></label>
        <label>Signal bubbles<select value={values.bubbles} onChange={event => edit({ bubbles: event.target.value as DisplayPreferences["bubbles"] })}><option value="compact">Compact</option><option value="comfortable">Larger</option><option value="hidden">Hidden</option></select></label>
        <label>Level labels<select value={values.labels} onChange={event => edit({ labels: event.target.value as DisplayPreferences["labels"] })}><option value="compact">Compact names</option><option value="full">Full names</option><option value="hidden">Hidden; keep lines</option></select></label>
        <label>Indicator readouts<select value={values.indicators} onChange={event => edit({ indicators: event.target.value as DisplayPreferences["indicators"] })}><option value="summary">Expandable summary</option><option value="full">Individual badges</option><option value="hidden">Hidden; keep plots</option></select></label>
      </fieldset>
      <fieldset><legend>Colors</legend><label>Directional palette<select value={values.palette} onChange={event => edit({ palette: event.target.value as DisplayPreferences["palette"] })}><option value="standard">Standard green / red</option><option value="blue_orange">Blue / orange</option></select></label><p>CALL/PUT text and marker shapes remain visible in both palettes.</p></fieldset>
      <div className="display-preset-actions"><button type="button" onClick={() => scope === "symbol" ? clearOverride() : update({ display: { ...DEFAULT_DISPLAY } })}><RotateCcw size={13} aria-hidden="true" />Reset {scope === "symbol" ? symbol : "shared display"}</button></div>
    </div>
  </details></>;
}
