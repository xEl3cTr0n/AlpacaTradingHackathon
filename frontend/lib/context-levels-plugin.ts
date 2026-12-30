import type { CanvasRenderingTarget2D } from "fancy-canvas";
import type { IPrimitivePaneRenderer, IPrimitivePaneView, ISeriesPrimitive, Logical, SeriesAttachedParameter, Time } from "lightweight-charts";
import type { DisplayPreferences } from "./display-preferences";

export type ContextLevel = {
  title: string; price: number; color: string; dashed: boolean;
  lower?: number; upper?: number; construction?: string;
  availableFrom?: string; availableUntil?: string;
};
export const isGexLevel = (title: string) => ["Call wall", "Put wall", "Key gamma", "Key delta", "Hedge wall"].includes(title);

/** Group only coincident anchors. Keep each member's bounds and time evidence. */
export function groupContextLevels(levels: ContextLevel[]) {
  const groups: { price: number; color: string; titles: string[]; gex: boolean; members: ContextLevel[] }[] = [];
  for (const level of [...levels].filter(l => Number.isFinite(l.price) && l.price > 0).sort((a,b) => a.price-b.price)) {
    const group = groups.find(g => Math.abs(g.price-level.price) < .000001);
    if (group) { group.titles.push(level.title); group.members.push(level); group.gex ||= isGexLevel(level.title); }
    else groups.push({ price: level.price, color: level.color, titles: [level.title], gex: isGexLevel(level.title), members: [level] });
  }
  return groups;
}

export function validPriceZone(level: ContextLevel) {
  return level.lower != null && level.upper != null && [level.lower, level.upper, level.price].every(Number.isFinite)
    && level.lower > 0 && level.lower < level.upper && level.lower <= level.price && level.price <= level.upper && Boolean(level.construction);
}

/** First candle at/after availability. Unknown times get the current-context gutter. */
export function contextStartIndex(time: string | undefined, barTimes: number[]) {
  const epoch = time ? Date.parse(time) / 1000 : NaN;
  if (!Number.isFinite(epoch)) return barTimes.length;
  const index = barTimes.findIndex(t => t >= epoch);
  return index < 0 ? barTimes.length : index;
}

/** Price-derived fills behind candles; exact anchors/compact labels above them. */
export class ContextLevelsPrimitive implements ISeriesPrimitive<Time> {
  private host?: SeriesAttachedParameter<Time>;
  private levels: ContextLevel[] = [];
  private zones = true;
  private labelDensity: DisplayPreferences["labels"] = "compact";
  private barTimes: number[] = [];
  private fillRenderer: IPrimitivePaneRenderer = { draw: target => this.draw(target, true) };
  private labelRenderer: IPrimitivePaneRenderer = { draw: target => this.draw(target, false) };
  private fills: IPrimitivePaneView = { renderer: () => this.fillRenderer, zOrder: () => "bottom" };
  private labels: IPrimitivePaneView = { renderer: () => this.labelRenderer, zOrder: () => "top" };
  attached(host: SeriesAttachedParameter<Time>) { this.host=host; host.requestUpdate(); }
  detached() { this.host=undefined; }
  paneViews() { return [this.fills, this.labels]; }
  setData(levels: ContextLevel[], zones: boolean, barTimes: number[] = [], labelDensity: DisplayPreferences["labels"] = "compact") {
    this.levels=levels; this.zones=zones; this.barTimes=barTimes; this.labelDensity=labelDensity; this.host?.requestUpdate();
  }
  private draw(target: CanvasRenderingTarget2D, fill: boolean) {
    const host = this.host;
    if (!host || !this.barTimes.length) return;
    target.useMediaCoordinateSpace(({context: ctx, mediaSize}) => {
      const span = (level: ContextLevel) => {
        const from = contextStartIndex(level.availableFrom, this.barTimes);
        const until = level.availableUntil ? contextStartIndex(level.availableUntil, this.barTimes) : null;
        const rawX = host.chart.timeScale().logicalToCoordinate(from as Logical);
        const rawEnd = until == null ? mediaSize.width : host.chart.timeScale().logicalToCoordinate(until as Logical);
        if (rawX == null || rawEnd == null) return null;
        const x = Math.max(0, rawX), end = Math.min(mediaSize.width, rawEnd);
        return end > x ? {x, end} : null;
      };
      ctx.save();
      if (fill) {
        for (const level of this.levels) {
          if (!this.zones || !validPriceZone(level)) continue;
          const range = span(level); if (!range) continue;
          const a = host.series.priceToCoordinate(level.upper!);
          const b = host.series.priceToCoordinate(level.lower!);
          if (a == null || b == null) continue;
          const top = Math.max(0, Math.min(a,b)), bottom = Math.min(mediaSize.height, Math.max(a,b));
          if (bottom <= top) continue;
          ctx.fillStyle=level.color+"20"; ctx.fillRect(range.x, top, range.end-range.x, bottom-top);
          ctx.strokeStyle=level.color+"70"; ctx.strokeRect(range.x, top, range.end-range.x, bottom-top);
        }
      } else {
        // Label visibility never hides the underlying exact-price anchors.
        for (const level of this.levels) {
          const range = span(level), y = host.series.priceToCoordinate(level.price);
          if (!range || y == null || y < 0 || y > mediaSize.height) continue;
          ctx.strokeStyle=level.color+"a0"; ctx.lineWidth=1;
          ctx.setLineDash(level.dashed ? [4,4] : []);
          ctx.beginPath(); ctx.moveTo(range.x,y); ctx.lineTo(range.end,y); ctx.stroke();
        }
        ctx.setLineDash([]);
        if (this.labelDensity === "hidden") { ctx.restore(); return; }
        const groups=groupContextLevels(this.levels).map(g => ({...g,y:host.series.priceToCoordinate(g.price)}))
          .filter((g): g is typeof g & {y:number} => g.y!=null && g.y>=48 && g.y<mediaSize.height-18)
          .filter(g => g.members.some(l => span(l))).sort((a,b)=>a.y-b.y);
        // Merge labels that cannot fit at their true price; never ladder labels
        // down the chart into unrelated price territory.
        const clusters: typeof groups[] = [];
        for (const g of groups) {
          const cluster = clusters.at(-1);
          if (cluster && g.y-cluster[0].y < 24) cluster.push(g);
          else clusters.push([g]);
        }
        ctx.font="600 11px system-ui"; ctx.textBaseline="middle";
        for (const cluster of clusters) {
          const g = cluster[0], y = g.y;
          const full = cluster.length === 1 ? g.titles.join(" / ")+" · "+g.price.toFixed(2)
            : `${cluster.reduce((n,g)=>n+g.titles.length,0)} levels · ${Math.min(...cluster.map(g=>g.price)).toFixed(2)}–${Math.max(...cluster.map(g=>g.price)).toFixed(2)}`;
          const maxWidth=Math.min(280,mediaSize.width*.4);
          let text=full;
          while(text.length>2 && ctx.measureText(text).width>maxWidth-16) text=text.slice(0,-2)+"…";
          const w=ctx.measureText(text).width+16, x=Math.max(0,mediaSize.width-w-8);
          for (const member of cluster) {
            ctx.strokeStyle=member.color+"aa";
            ctx.beginPath();ctx.moveTo(x-8,member.y);ctx.lineTo(x,y);ctx.stroke();
          }
          ctx.fillStyle="#0b1222ee";ctx.fillRect(x,y-9,w,18);
          ctx.fillStyle=g.color;ctx.fillRect(x,y-9,3,18);
          ctx.fillStyle="#e2e8f0";ctx.fillText(text,x+8,y);
        }
      }
      ctx.restore();
    });
  }
}
