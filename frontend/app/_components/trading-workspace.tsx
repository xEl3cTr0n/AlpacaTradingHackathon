"use client";

import useSWR from "swr";
import { cashIndexSymbol } from "@/lib/chart-context";
import { SignalSummary, HorizonPicker } from "./signal-summary";
import { Star } from "lucide-react";
import dynamic from "next/dynamic";
import { useState, type ReactNode } from "react";
import { useWorkspacePreferences } from "@/lib/use-workspace-preferences";
import type { DecisionSnapshot, PlatformSnapshot } from "@/lib/types";
import { TradingDock } from "./trading-dock";
import { SectorDetail, SectorRail } from "./sector-scanner";
import { KeyLevelsCard } from "./key-levels-card";
import { useChartContext } from "@/lib/use-chart-context";
import { useOpportunityBoard, researchFetcher } from "@/lib/use-opportunity-board";
import type { SignalEvent, SwingSnapshot } from "@/lib/opportunities";
import { OpportunityTiles, ResearchSignalDetail } from "./opportunity-board";
import { displayForSymbol } from "@/lib/display-preferences";
import { WorkspaceDisplayMenu } from "./workspace-display-menu";

const MarketChartTerminal = dynamic(() => import("./market-chart-terminal").then((m) => m.MarketChartTerminal), {
  ssr: false, loading: () => <div className="chart-placeholder">Loading chart workspace…</div>,
});
const ChartContextPanel = dynamic(() => import("./chart-context-panel").then(m => m.ChartContextPanel));
const HorizonComparisonCard = dynamic(() => import("./horizon-comparison").then(m => m.HorizonComparisonCard));
const SessionEvidence = dynamic(() => import("./session-context").then(m => m.SessionEvidence));
const VixContext = dynamic(() => import("./vix-context").then(m => m.VixContext));
const MarketContext = dynamic(() => import("./market-context").then(m => m.MarketContext));
const NewsFeed = dynamic(() => import("./news-feed").then(m => m.NewsFeed));

function Inspect({ label, children }: { label: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  return <details className="workspace-evidence" onToggle={e => setOpen(e.currentTarget.open)}>
    <summary>{label}</summary>{open && children}
  </details>;
}

const money = (value?: number | null) => value == null ? "—" : "$" + value.toFixed(2);

export function TradingWorkspace({ snapshot, symbol, onSymbolChange, platform, accountError, onRefreshAccount }: {
  snapshot: DecisionSnapshot | null; symbol: string;
  onSymbolChange: (value: string) => void;
  platform: PlatformSnapshot | null; accountError: boolean; onRefreshAccount: () => void;
}) {
  const [preferences, updatePreferences] = useWorkspacePreferences();
  const display = displayForSymbol(preferences, symbol);
  const board = useOpportunityBoard(preferences.horizon !== "intraday");
  const [expanded, setExpanded] = useState(false);
  const [eventId, setEventId] = useState<string | null>(null);
  const opportunity = board.data?.opportunities.find(item => item.symbol === symbol);
  const {horizon} = preferences;
  const intraday = horizon === "intraday";
  const indexOnly = !!cashIndexSymbol(symbol);
  const extra = useSWR<SwingSnapshot>(!indexOnly && !opportunity
    ? "/api/v1/scanner/swings?symbol=" + encodeURIComponent(symbol) : null, researchFetcher,
    {refreshInterval: 60_000, dedupingInterval: 30_000, errorRetryCount: 1});
  const fallback = !opportunity && extra.data?.symbol === symbol ? extra.data : undefined;
  const rows = opportunity?.swings ?? fallback?.swings;
  const failed = opportunity || intraday ? Boolean(board.error || board.data?.status === "unavailable") : Boolean(extra.error);
  const swing = !failed && !indexOnly ? rows?.find(r => r.horizon === horizon && r.health === "ready") : undefined;
  const selectedEvent = opportunity?.events.find(event => event.id === eventId) ?? opportunity?.events.find(event => event.id === opportunity.headline_event_id);
  const { context, failed: contextFailed, loading: contextLoading, refresh: refreshContext } = useChartContext(symbol);
  const [sector, setSector] = useState("XLK");
  const [message, setMessage] = useState("");
  const watched = preferences.watchlist.includes(symbol);
  function selectSymbol(next: string) {
    setMessage(""); setEventId(null); onSymbolChange(next);
  }
  function selectEvent(event: SignalEvent) { selectSymbol(event.symbol); setEventId(event.id); }
  function setCompanionTimeframe(companionTimeframe: typeof display.companionTimeframe) {
    updatePreferences(preferences.displayOverrides[symbol]
      ? { displayOverrides: { ...preferences.displayOverrides, [symbol]: { ...preferences.displayOverrides[symbol], companionTimeframe } } }
      : { display: { ...preferences.display, companionTimeframe } });
  }
  function toggleWatch() {
    if (!watched && preferences.watchlist.length >= 40) { setMessage("Watchlist holds 40 tickers. Remove one first."); return; }
    updatePreferences({ watchlist: watched ? preferences.watchlist.filter((item) => item !== symbol) : [...preferences.watchlist, symbol] });
  }
  return <div className={`terminal-workspace focused-workspace research-workspace ${expanded ? "scanner-expanded" : ""}`} data-layout={display.layout} data-side-panel={display.showSidePanel} data-palette={display.palette} style={{ "--scanner-width": `${display.scannerWidth}px` } as React.CSSProperties}>
    <h1 className="sr-only">Trade workspace</h1>
    <div className="workspace-display-toolbar">
      <HorizonPicker value={horizon} change={next => { setEventId(null); updatePreferences({ horizon: next }); }} />
      <button type="button" className="secondary-action" onClick={toggleWatch} aria-pressed={watched}><Star size={14} fill={watched ? "currentColor" : "none"} /> {watched ? "Watching" : "Watch"} {symbol}</button><WorkspaceDisplayMenu symbol={symbol} preferences={preferences} update={updatePreferences} /></div>
    {message && <p role="status">{message}</p>}
    <div className="terminal-grid with-side">
      <aside className="opportunity-rail" aria-label="Ticker watchlist and scanner">
        <nav className="rail-tabs" aria-label="Ticker list">{(["scanner", "watchlist", "sectors"] as const).map((tab) => <button key={tab} type="button" aria-pressed={preferences.rail === tab} className={preferences.rail === tab ? "active" : ""} onClick={() => updatePreferences({ rail: tab })}>{tab === "scanner" ? "Scanner" : tab === "sectors" ? "Sectors" : "Watchlist"}</button>)}</nav>
        {preferences.rail === "scanner" ? <><OpportunityTiles horizon={horizon} board={board.data} failed={Boolean(board.error)} selected={symbol} onSelect={selectSymbol} onEvent={selectEvent} alerts={board.alerts} onDismiss={board.dismissAlerts} expanded={expanded} onExpand={() => setExpanded(value => !value)} /></> : preferences.rail === "sectors" ? <SectorRail selected={sector} onSelect={(next) => { setSector(next); selectSymbol(next); }} /> : <>
        <div className="rail-controls">
          <span>{preferences.watchlist.length} saved · scanner coverage only</span>
        </div>
        <div className="opportunity-list">
          {preferences.watchlist.map(ticker => {
            const item = board.data?.opportunities.find(entry => entry.symbol === ticker);
            const reading = item?.swings?.find(r => r.horizon === horizon);
            const status = board.error || board.data?.status === "unavailable" ? "Refresh failed" : !item ? "Chart only" : !intraday ?
              reading?.health === "ready" ? reading.direction + " · " + reading.state : "Unavailable" : item.headline ? item.headline.toUpperCase() + " · " + item.alignment.replaceAll("_"," ") : "Waiting";
            return <button type="button" key={ticker} aria-pressed={symbol === ticker} className={symbol === ticker ? "selected" : ""} onClick={() => selectSymbol(ticker)}>
              <span><strong>{ticker}</strong><b>{money(intraday ? item?.price : reading?.close)}</b></span>
              <span><small>{status}</small></span>
            </button>;
          })}
          {!preferences.watchlist.length && <p className="workspace-empty">Search for a ticker and select Watch.</p>}
        </div>
        </>}
      </aside>
      <div className="workspace-chart-column">
        <SignalSummary symbol={symbol} horizon={horizon} rows={rows} unavailable={failed}
          source={fallback?.source ?? board.data?.source} board={board.data} opportunity={opportunity}
          event={selectedEvent} indexOnly={indexOnly} tactical={opportunity?.tactical ?? fallback?.tactical} />
        <MarketChartTerminal snapshot={snapshot} symbol={symbol}
          swing={swing} swingMode={!intraday}
          timeframeOverride={intraday ? undefined : preferences.swingTimeframe}
          onTimeframeChange={intraday ? undefined : swingTimeframe => updatePreferences({swingTimeframe})} onSymbolChange={selectSymbol} quoteRefreshMs={preferences.quoteSeconds * 1000} researchEvents={intraday ? opportunity?.events ?? [] : []} onResearchEvent={selectEvent} compact />
        {display.showCompanion && <section className="companion-chart" aria-label="Companion comparison chart"><div className="companion-chart-heading"><strong>Companion · {display.companionSymbol}</strong><span>Independent symbol and interval</span></div><MarketChartTerminal snapshot={snapshot} symbol={display.companionSymbol} quoteRefreshMs={preferences.quoteSeconds * 1000} timeframeOverride={display.companionTimeframe} onTimeframeChange={setCompanionTimeframe} displaySymbol={symbol} compact /></section>}
        {intraday && selectedEvent && <ResearchSignalDetail event={selectedEvent} failed={Boolean(board.error)} health={opportunity?.frames.find(frame => frame.timeframe === selectedEvent?.timeframe)?.health} />}
        {preferences.rail === "sectors" && <SectorDetail selected={sector} onSymbolChange={selectSymbol} />}
        <TradingDock symbol={symbol} onSymbolChange={selectSymbol} platform={platform} accountError={accountError} onRefreshAccount={onRefreshAccount} />
        {!indexOnly && <Inspect label={symbol + " · Expected move, volatility and expiries"}><HorizonComparisonCard symbol={symbol} /></Inspect>}
        {intraday && !indexOnly && <Inspect label="Prior value area and estimated volume delta"><SessionEvidence symbol={symbol} /></Inspect>}
        {["VIX","SPX"].includes(symbol) && <Inspect label="VIX options positioning"><VixContext /></Inspect>}
        <Inspect label="Market context · Breadth and futures positioning"><MarketContext /></Inspect>
        <Inspect label={symbol + " · Levels, open interest and gamma"}><div className="market-terminal compact-chart"><ChartContextPanel symbol={symbol} context={context} loading={contextLoading} failed={contextFailed} onRetry={refreshContext} /></div></Inspect>
      </div>
      {display.showSidePanel && <aside className="workspace-side" aria-label={symbol + " levels and news"}>
        <KeyLevelsCard symbol={symbol} context={context} loading={contextLoading} failed={contextFailed} />
        <Inspect label="News"><NewsFeed symbol={symbol} onSymbolChange={selectSymbol} /></Inspect>
      </aside>}
    </div>
  </div>;
}
