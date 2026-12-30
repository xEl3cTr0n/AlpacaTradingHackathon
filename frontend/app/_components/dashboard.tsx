"use client";

import { Activity, RefreshCw, Search } from "lucide-react";
import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";
import useSWR from "swr";
import { refreshScanner } from "@/app/actions";
import { TradingWorkspace } from "./trading-workspace";
import { normalizeTicker } from "@/lib/workspace-preferences";
import { normalizeChartSymbol } from "@/lib/chart-context";
import { useWorkspacePreferences } from "@/lib/use-workspace-preferences";
import type { DecisionSnapshot, PlatformSnapshot } from "@/lib/types";

const PortfolioView = dynamic(() => import("./portfolio-view").then((m) => m.PortfolioView));
const StrategyLab = dynamic(() => import("./strategy-lab").then((m) => m.StrategyLab));
const BacktestView = dynamic(() => import("./backtest-view").then((m) => m.BacktestView));
const AgentOps = dynamic(() => import("./agent-ops").then((m) => m.AgentOps));
const OpportunityScanner = dynamic(() => import("./opportunity-scanner").then((m) => m.OpportunityScanner));

type View = "workspace" | "portfolio" | "research";
type ResearchView = "strategy" | "backtests" | "ops";
const navItems: { id: View; label: string }[] = [
  { id: "workspace", label: "Trade" }, { id: "portfolio", label: "Portfolio" }, { id: "research", label: "Review" },
];
const researchItems: { id: ResearchView; label: string }[] = [
  { id: "strategy", label: "Council & risk" },
  { id: "backtests", label: "Backtests" },
  { id: "ops", label: "Diagnostics" },
];
async function platformFetcher(url: string, allowDemo: boolean): Promise<PlatformSnapshot> {
  const response = await fetch(url, { cache: "no-store", signal: AbortSignal.timeout(15_000) });
  if (!response.ok) throw new Error("Account refresh failed");
  const result = await response.json() as PlatformSnapshot;
  if (result.mode !== "alpaca" && !(allowDemo && result.mode === "demo")) {
    throw new Error("Unverified account source");
  }
  return result;
}
const dollars = (value: number) => value.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });

export function Dashboard({ allowDemo }: { allowDemo: boolean }) {
  const [view, setView] = useState<View>("workspace");
  const [research, setResearch] = useState<ResearchView>("strategy");
  const [snapshot, setSnapshot] = useState<DecisionSnapshot | null>(null);
  const [showScanner, setShowScanner] = useState(false);
  const diagnosticScan = useSWR(
    view === "research" && research === "ops" && showScanner ? "scanner-diagnostics" : null,
    () => refreshScanner(), { revalidateOnFocus: false, revalidateOnReconnect: false, shouldRetryOnError: false, dedupingInterval: 0 },
  );
  const [preferences, updatePreferences] = useWorkspacePreferences();
  const searchRef = useRef<HTMLInputElement>(null);
  const symbol = normalizeChartSymbol(preferences.symbol);
  const { data: platform, error, mutate: refreshAccount, isValidating: refreshingAccount } = useSWR("/api/v1/platform", url => platformFetcher(url, allowDemo), {
    refreshInterval: 30_000, dedupingInterval: 20_000,
    refreshWhenHidden: false, refreshWhenOffline: false, errorRetryCount: 1,
  });

  const accountStatus = error ? (platform ? "Account stale" : "Account unavailable")
    : !platform ? "Loading account…" : platform.automation.market_open ? "Market open" : "Market closed";

  useEffect(() => {
    const shortcut = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault(); searchRef.current?.focus(); searchRef.current?.select();
      }
    };
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, []);

  function openResearch(section: ResearchView = "strategy") { setShowScanner(false); setResearch(section); setView("research"); }
  function openSymbol(next: string) {
    const value = normalizeTicker(normalizeChartSymbol(next));
    if (value) { updatePreferences({ symbol: value }); setView("workspace"); }
  }

  return <main className="platform-shell terminal-shell focused-shell">
    <a className="workspace-skip" href="#platform-content">Skip to workspace</a>
    <header className="terminal-header">
      <button type="button" className="terminal-brand" onClick={() => setView("workspace")} aria-label="RegimeShift Trade"><Activity size={20} aria-hidden="true" /><span>REGIME<span className="positive">SHIFT</span></span></button>
      <nav className="terminal-nav" aria-label="Primary navigation">{navItems.map(({ id, label }) => <button key={id} type="button" className={view === id ? "active" : ""} aria-pressed={view === id} onClick={() => id === "research" ? openResearch() : setView(id)}>{label}</button>)}</nav>
      <form className="terminal-search" key={symbol} onSubmit={(event) => { event.preventDefault(); openSymbol(String(new FormData(event.currentTarget).get("symbol") ?? "")); }}>
        <label htmlFor="workspace-symbol" className="sr-only">Search ticker</label>
        <Search size={15} aria-hidden="true" /><input ref={searchRef} id="workspace-symbol" name="symbol" defaultValue={symbol} list="workspace-symbols" pattern="[A-Za-z$^][A-Za-z.:]{0,9}" maxLength={10} required autoComplete="off" spellCheck={false} aria-keyshortcuts="Meta+K Control+K" />
        <button type="submit">Go <kbd>⌘K</kbd></button>
        <datalist id="workspace-symbols">{[...new Set(["SPX", "NDX", "DJI", "RUT", "VIX", ...preferences.watchlist, ...(platform?.positions.map(p => p.symbol).filter(normalizeTicker) ?? [])])].map((ticker) => <option key={ticker} value={ticker} label={["SPX", "NDX", "DJI", "RUT", "VIX"].includes(ticker) ? `${ticker} · informational cash index` : ticker} />)}</datalist>
      </form>
      <span className="paper-badge">{platform?.mode === "demo" ? "DEMO" : "PAPER ONLY"}</span>
    </header>
    <div className="terminal-status" aria-label="Account and automation status">
      <span className={error ? "negative" : ""}>{accountStatus}</span>
      <span>Equity <b>{platform ? dollars(platform.account.equity) : "—"}</b></span>
      <span>Today <b className={(platform?.account.day_pnl ?? 0) >= 0 ? "positive" : "negative"}>{platform ? dollars(platform.account.day_pnl) : "—"}</b></span>
      <span>Account {platform ? new Date(platform.generated_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "—"}</span>
      <button type="button" title="Open worker diagnostics" onClick={() => openResearch("ops")}>Worker unverified</button>
      {platform?.account.trading_blocked && <strong className="negative">Broker trading blocked</strong>}
      <button type="button" className="status-refresh" onClick={() => void refreshAccount()} disabled={refreshingAccount} aria-label="Refresh paper account"><RefreshCw size={14} aria-hidden="true" /></button>
    </div>
    <section className="platform-main">
      <div className="platform-content" id="platform-content" tabIndex={-1}>
        {view === "workspace" && <TradingWorkspace snapshot={snapshot} symbol={symbol} onSymbolChange={openSymbol} platform={platform ?? null} accountError={Boolean(error)} onRefreshAccount={() => void refreshAccount()} />}
        {view === "portfolio" && (platform ? <PortfolioView platform={platform} onOpenStrategy={() => openResearch()} /> : <section className="panel workspace-thesis"><h1 role="status">{accountStatus}</h1>{error && <p>Use the refresh button above to reconnect.</p>}</section>)}
        {view === "research" && <div className="view-stack"><nav className="research-tabs" aria-label="Review sections">{researchItems.map((item) => <button key={item.id} type="button" aria-pressed={research === item.id} className={research === item.id ? "active" : ""} onClick={() => openResearch(item.id)}>{item.label}</button>)}</nav>
          {research === "strategy" && <StrategyLab
            symbol={symbol}
            snapshot={snapshot?.market.symbol === symbol ? snapshot : null}
            onSnapshot={(next) => { setSnapshot(next); updatePreferences({ symbol: next.market.symbol }); }}
          />}
          {research === "backtests" && <BacktestView />}
          {research === "ops" && <>
            {platform ? <AgentOps platform={platform} /> : <p role="status">{accountStatus}</p>}
            <details className="panel workspace-thesis" open={showScanner} onToggle={(event) => setShowScanner(event.currentTarget.open)}>
              <summary>Legacy scanner diagnostics · 15-minute rules</summary>
              {showScanner && (
                diagnosticScan.error && !diagnosticScan.isValidating
                  ? <button type="button" className="secondary-action" onClick={() => void diagnosticScan.mutate()}>Retry scanner</button>
                  : diagnosticScan.isValidating || !diagnosticScan.data
                    ? <p role="status">Loading scanner diagnostics…</p>
                    : <OpportunityScanner
                      initialScanner={diagnosticScan.data}
                      onSnapshot={(next) => { setSnapshot(next); openSymbol(next.market.symbol); }}
                      onOpenManual={(next) => { openSymbol(next); updatePreferences({ dock: "options" }); }}
                    />
              )}
            </details>
          </>}
        </div>}
      </div>
    </section>
  </main>;
}
