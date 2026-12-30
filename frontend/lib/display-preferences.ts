export interface DisplayPreferences {
  layout: "scanner_chart" | "chart_focus";
  showCompanion: boolean;
  companionSymbol: string;
  companionTimeframe: "1Min" | "5Min" | "15Min" | "30Min" | "60Min" | "120Min" | "240Min" | "1Day";
  showSidePanel: boolean;
  scannerWidth: number;
  levels: "all" | "nearest" | "hidden";
  bubbles: "compact" | "comfortable" | "hidden";
  labels: "compact" | "full" | "hidden";
  indicators: "summary" | "full" | "hidden";
  palette: "standard" | "blue_orange";
}
export const DEFAULT_DISPLAY: DisplayPreferences = {
  layout: "scanner_chart", showCompanion: false, companionSymbol: "SPY", companionTimeframe: "5Min",
  showSidePanel: false, scannerWidth: 380, levels: "nearest", bubbles: "compact",
  labels: "compact", indicators: "summary", palette: "standard",
};
const record = (value: unknown): Record<string, unknown> =>
  value && typeof value === "object" && !Array.isArray(value) ? value as Record<string, unknown> : {};
const ticker = (value: unknown) => typeof value === "string" && /^[A-Z][A-Z.]{0,9}$/.test(value.trim().toUpperCase()) ? value.trim().toUpperCase() : null;
/** Only presentation state is accepted; no execution or freshness state survives. */
export function parseDisplay(value: unknown): DisplayPreferences {
  const input = record(value);
  const pick = <T extends string>(key: keyof DisplayPreferences, values: readonly T[], fallback: T): T => values.includes(input[key] as T) ? input[key] as T : fallback;
  const flag = (key: "showCompanion" | "showSidePanel") => typeof input[key] === "boolean" ? input[key] as boolean : DEFAULT_DISPLAY[key];
  return {
    layout: pick("layout", ["scanner_chart", "chart_focus"], DEFAULT_DISPLAY.layout),
    showCompanion: flag("showCompanion"), companionSymbol: ticker(input.companionSymbol) ?? DEFAULT_DISPLAY.companionSymbol,
    companionTimeframe: pick("companionTimeframe", ["1Min", "5Min", "15Min", "30Min", "60Min", "120Min", "240Min", "1Day"], DEFAULT_DISPLAY.companionTimeframe),
    showSidePanel: flag("showSidePanel"),
    scannerWidth: typeof input.scannerWidth === "number" && Number.isInteger(input.scannerWidth) && input.scannerWidth >= 340 && input.scannerWidth <= 440 ? input.scannerWidth : DEFAULT_DISPLAY.scannerWidth,
    levels: pick("levels", ["all", "nearest", "hidden"], DEFAULT_DISPLAY.levels),
    bubbles: pick("bubbles", ["compact", "comfortable", "hidden"], DEFAULT_DISPLAY.bubbles),
    labels: pick("labels", ["compact", "full", "hidden"], DEFAULT_DISPLAY.labels),
    indicators: pick("indicators", ["summary", "full", "hidden"], DEFAULT_DISPLAY.indicators),
    palette: pick("palette", ["standard", "blue_orange"], DEFAULT_DISPLAY.palette),
  };
}
export function parseDisplayOverrides(value: unknown): Record<string, Partial<DisplayPreferences>> {
  return Object.fromEntries(Object.entries(record(value)).filter(([symbol, settings]) => ticker(symbol) === symbol && settings && typeof settings === "object" && !Array.isArray(settings)).slice(0, 40).map(([symbol, settings]) => {
    const input = record(settings), parsed = parseDisplay(input);
    return [symbol, Object.fromEntries(Object.entries(parsed).filter(([key]) => Object.hasOwn(input, key)))];
  }));
}
export function displayForSymbol(preferences: { display: DisplayPreferences; displayOverrides: Record<string, Partial<DisplayPreferences>> }, symbol: string): DisplayPreferences {
  return { ...preferences.display, ...preferences.displayOverrides[symbol] };
}
/** Filtering affects only rendering; source prices and evidence remain untouched. */
export function levelsForDensity<T extends { price: number }>(levels: T[], density: DisplayPreferences["levels"], spot?: number | null): T[] {
  if (density === "hidden") return [];
  if (density === "all" || spot == null || !Number.isFinite(spot) || spot <= 0) return levels;
  const prices = [...new Set(levels.map(level => level.price))];
  const selected = new Set([
    ...prices.filter(price => price >= spot).sort((a,b) => a-b).slice(0,2),
    ...prices.filter(price => price < spot).sort((a,b) => b-a).slice(0,2),
  ]);
  return levels.filter(level => selected.has(level.price));
}
export function chartColors(palette: DisplayPreferences["palette"]) {
  return {
    up: palette === "blue_orange" ? "#56b4e9" : "#26a69a",
    down: palette === "blue_orange" ? "#e69f00" : "#ef5350",
    vwap: "#e879f9", vwapBand: "rgba(232, 121, 249, .55)",
    smaFast: "#facc15", smaSlow: "#f97316", ema18: "#38bdf8", ema50: "#a78bfa",
    rsi: "#c084fc", last: "#e2e8f0",
  };
}
