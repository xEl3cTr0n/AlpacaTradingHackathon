import { Activity, Braces, CalendarClock, CheckCircle2, CircleDashed, Clock3, Command, DatabaseZap, Radar, ShieldCheck, Workflow } from "lucide-react";
import type { PlatformSnapshot } from "@/lib/types";

const integrationIcons = { "trading-api": DatabaseZap, mcp: Braces, cli: Command };

export function AgentOps({ platform }: { platform: PlatformSnapshot }) {
  return (
    <div className="view-stack">
      <header className="view-heading"><h1>Paper account diagnostics</h1></header>
      <section className="automation-strip panel" aria-label="Paper automation status">
        <article><span><Radar size={17} aria-hidden="true" /></span><div><small>Worker</small><strong>Unverified</strong><p>No worker heartbeat available</p></div></article>
        <article><span><Clock3 size={17} aria-hidden="true" /></span><div><small>Paper market</small><strong>{platform.automation.market_open ? "Open" : "Closed"}</strong><p>{platform.automation.market_open ? `Closes ${new Date(platform.automation.next_close).toLocaleString()}` : "No orders submitted while closed"}</p></div></article>
        <article><span><CalendarClock size={17} aria-hidden="true" /></span><div><small>Next open</small><strong>{new Date(platform.automation.next_open).toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" })}</strong><p>{new Date(platform.automation.next_open).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}</p></div></article>
        <article><span><Workflow size={17} aria-hidden="true" /></span><div><small>Scanner cadence</small><strong>Every {platform.automation.scan_interval_minutes} min</strong><p>Completed 15-minute bars</p></div></article>
      </section>
      <section className="integration-grid">
        {platform.integrations.map((integration) => {
          const Icon = integrationIcons[integration.id as keyof typeof integrationIcons] ?? Workflow;
          const connected = integration.status === "connected";
          return <article className="panel integration-card" key={integration.id}><div><span className="integration-icon"><Icon size={20} aria-hidden="true" /></span><span className={`integration-state ${connected ? "connected" : "pending"}`}>{connected ? <CheckCircle2 size={13} aria-hidden="true" /> : <CircleDashed size={13} aria-hidden="true" />}{integration.status.replace("_", " ")}</span></div><h2>{integration.name}</h2><p>{integration.detail}</p><small>{integration.capability}</small></article>;
        })}
      </section>
      <aside className="panel activity-panel"><div className="panel-heading"><div><p className="eyebrow">Decision telemetry</p><h2>Activity stream</h2></div><Activity size={19} aria-hidden="true" /></div><ol>{platform.activity.map((event) => <li key={`${event.timestamp}-${event.title}`}><span className={`event-dot ${event.status}`} /><div><header><strong>{event.source}</strong><time>{new Date(event.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</time></header><h3>{event.title}</h3><p>{event.detail}</p></div></li>)}</ol></aside>
      <section className="panel safety-manifest"><ShieldCheck size={22} aria-hidden="true" /><p>Paper orders require approval from the deterministic risk gate.</p></section>
    </div>
  );
}
