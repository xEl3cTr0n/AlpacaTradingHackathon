import type { CanvasRenderingTarget2D } from "fancy-canvas";
import type { IPrimitivePaneRenderer, IPrimitivePaneView, ISeriesPrimitive, SeriesAttachedParameter, Time, UTCTimestamp, PrimitiveHoveredItem, AutoscaleInfo, Logical } from "lightweight-charts";
import { currentEvent, type BubblePoint } from "./opportunities";
import { chartColors, type DisplayPreferences } from "./display-preferences";

type Point = BubblePoint & { time: UTCTimestamp };
type Box = {x: number; y: number; w: number; h: number; id: string};
/** Independent price-anchored labels; ordinary indicator markers remain intact. */
export class ResearchBubblesPrimitive implements ISeriesPrimitive<Time> {
  private attachedTo?: SeriesAttachedParameter<Time>;
  private data: Point[] = [];
  private boxes: Box[] = [];
  private density: DisplayPreferences["bubbles"] = "compact";
  private palette: DisplayPreferences["palette"] = "standard";
  private renderer: IPrimitivePaneRenderer = { draw: target => this.draw(target) };
  private view: IPrimitivePaneView = { renderer: () => this.renderer, zOrder: () => "top" };
  attached(param: SeriesAttachedParameter<Time>) { this.attachedTo = param; param.requestUpdate(); }
  detached() { this.attachedTo = undefined; this.boxes = []; }
  paneViews() { return [this.view]; }
  setData(data: Point[]) { this.data = [...data].sort((a,b)=>a.time-b.time); this.attachedTo?.requestUpdate(); }
  setPresentation(density: DisplayPreferences["bubbles"], palette: DisplayPreferences["palette"]) {
    this.density = density; this.palette = palette;
    if (density === "hidden") this.boxes = [];
    this.attachedTo?.requestUpdate();
  }
  // An annotation must never change the candle scale.
  autoscaleInfo(start: Logical, end: Logical): AutoscaleInfo | null { void start; void end; return null; }
  hitTest(x: number, y: number): PrimitiveHoveredItem | null {
    const box = this.boxes.find(b => x>=b.x && x<=b.x+b.w && y>=b.y && y<=b.y+b.h);
    return box ? { externalId: box.id, zOrder: "top", cursorStyle: "pointer" } : null;
  }
  private draw(target: CanvasRenderingTarget2D) {
    const attached = this.attachedTo; this.boxes = [];
    if (!attached || this.density === "hidden") return;
    target.useMediaCoordinateSpace(({context: ctx, mediaSize}) => {
      const large = this.density === "comfortable", step = large ? 30 : 22;
      const colors = chartColors(this.palette);
      ctx.font = `600 ${large ? 13 : 11}px system-ui`;
      const clusters: {point: Point; x: number; events: NonNullable<Point["events"]>}[] = [];
      for (const point of this.data) {
        const x = attached.chart.timeScale().timeToCoordinate(point.time);
        if (x == null || x < 0 || x > mediaSize.width) continue;
        const previous = clusters.slice().reverse().find(c => c.point.event.side === point.event.side);
        const events = point.events ?? [point.event];
        if (previous && Math.abs(x-previous.x) < 120) {
          previous.events.push(...events);
          previous.point = point; previous.x = x;
        } else clusters.push({point, x, events: [...events]});
      }
      for (const cluster of clusters) {
        const point = cluster.point;
        const x = attached.chart.timeScale().timeToCoordinate(point.time);
        const anchor = attached.series.priceToCoordinate(point.event.side === "put" ? point.high : point.low);
        if (x == null || anchor == null || x < 0 || x > mediaSize.width) continue;
        const above = point.event.side === "put";
        const events = cluster.events;
        const frames = [...new Set(events.map(e => e.timeframe))];
        const text = `${point.event.side.toUpperCase()} ${frames.length > 2 ? `${frames.length} TF` : frames.join("/")}${events.length > 1 ? ` ×${events.length}` : ""}`;
        const w = Math.max(28, ctx.measureText(text).width+12), h = large ? 24 : 18;
        const y = above ? anchor-12-(point.stack+1)*step : anchor+12+point.stack*step;
        const bx = Math.max(0, Math.min(mediaSize.width-w, x-w/2));
        if (y<0 || y+h>mediaSize.height) continue;
        const active = events.some(event => currentEvent(event, Date.now()));
        ctx.globalAlpha = active ? 1 : .5;
        ctx.strokeStyle = above ? colors.down : colors.up;
        ctx.beginPath(); ctx.moveTo(x, anchor+(above ? -2 : 2)); ctx.lineTo(bx+w/2, above ? y+h : y); ctx.stroke();
        ctx.fillStyle = (above ? colors.down : colors.up) + "33";
        ctx.beginPath(); ctx.roundRect(bx,y,w,h,5); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#f1f5f9"; ctx.textAlign="center"; ctx.textBaseline="middle"; ctx.fillText(text,bx+w/2,y+h/2);
        this.boxes.push({x:bx,y,w,h,id:point.event.id});
      }
      ctx.globalAlpha=1;
    });
  }
}
