import type { IPrimitivePaneView, ISeriesPrimitive, SeriesAttachedParameter, Time, UTCTimestamp } from "lightweight-charts";

/** Chart timestamps encode exchange-local wall clock as UTC. */
export class SessionBoundariesPrimitive implements ISeriesPrimitive<Time> {
  private attachedTo?: SeriesAttachedParameter<Time>;
  private boundaries: UTCTimestamp[] = [];
  private view: IPrimitivePaneView = {
    zOrder: () => "bottom",
    renderer: () => ({ draw: target => {
      target.useMediaCoordinateSpace(({context: ctx, mediaSize}) => {
        ctx.save(); ctx.strokeStyle = "#334155"; ctx.lineWidth = 1.5;
        let lastLabel = -100;
        for (const time of this.boundaries) {
          const x = this.attachedTo?.chart.timeScale().timeToCoordinate(time);
          if (x == null || x < 0 || x > mediaSize.width) continue;
          ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, mediaSize.height); ctx.stroke();
          if (x-lastLabel > 90) {
            ctx.font = "10px system-ui"; ctx.fillStyle = "#94a3b8";
            ctx.fillText(new Date(time*1000).toLocaleDateString("en-US", {timeZone:"UTC", month:"short", day:"numeric"}), x+5, mediaSize.height-8);
            lastLabel = x;
          }
        }
        ctx.restore();
      });
    }}),
  };
  attached(param: SeriesAttachedParameter<Time>) { this.attachedTo = param; }
  detached() { this.attachedTo = undefined; }
  paneViews() { return [this.view]; }
  setData(times: UTCTimestamp[]) {
    this.boundaries = times.filter((time, i) => i > 0 && Math.floor(time / 86400) !== Math.floor(times[i - 1] / 86400));
    this.attachedTo?.requestUpdate();
  }
}
