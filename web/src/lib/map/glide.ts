// The camera's path from one place and zoom to another, after van Wijk and Nuij (2003), as in d3.interpolateZoom: a far
// move between two close views pulls back, travels and closes in again. deck.gl draws from zoomX and zoomY, not zoom.
import { TransitionInterpolator } from '@deck.gl/core';

type Props = Record<string, any>;

/** How much the path favours zooming out over panning. */
const RHO = Math.SQRT2;

export class Glide extends TransitionInterpolator {
  /** `size` is the screen's shorter side in pixels. Without `milliseconds`, the longer the path the longer the move. */
  constructor(
    private size: number,
    private milliseconds?: number,
  ) {
    super({ compare: ['target', 'zoomX', 'zoomY'], required: ['target', 'zoomX', 'zoomY'] });
  }

  getDuration(start: Props, end: Props): number {
    return this.milliseconds ?? Math.min(2500, 1000 + 250 * this.path(start, end).length);
  }

  interpolateProps(start: Props, end: Props, t: number): Props {
    if (t >= 1) return { target: end.target, zoom: end.zoomX, zoomX: end.zoomX, zoomY: end.zoomY };
    const { along, width } = this.path(start, end).at(t);
    const zoom = Math.log2(this.size / width);
    const target = [0, 1].map((i) => start.target[i] + along * (end.target[i] - start.target[i]));
    return { target: [...target, 0], zoom, zoomX: zoom, zoomY: zoom };
  }

  /** The path's length, and at each share of it: how far along the straight line, and how wide the view, in world units. */
  private path(start: Props, end: Props) {
    const w0 = this.size / 2 ** start.zoomX;
    const w1 = this.size / 2 ** end.zoomX;
    const d = Math.hypot(end.target[0] - start.target[0], end.target[1] - start.target[1]);
    // In place, it is a plain zoom.
    if (d < 1e-6) {
      return { length: Math.abs(Math.log(w1 / w0)) / RHO, at: (t: number) => ({ along: t, width: w0 * (w1 / w0) ** t }) };
    }
    const bend = (w: number, sign: number) => Math.asinh((w1 * w1 - w0 * w0 + sign * RHO ** 4 * d * d) / (2 * w * RHO ** 2 * d));
    const r0 = -bend(w0, 1);
    const r1 = -bend(w1, -1);
    return {
      length: (r1 - r0) / RHO,
      at: (t: number) => {
        const r = r0 + t * (r1 - r0);
        return {
          along: (w0 / (RHO ** 2 * d)) * (Math.cosh(r0) * Math.tanh(r) - Math.sinh(r0)),
          width: (w0 * Math.cosh(r0)) / Math.cosh(r),
        };
      },
    };
  }
}
