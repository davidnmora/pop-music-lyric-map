// All drawing sits behind this class, so the library can be swapped without touching the rest of the site.
import { Deck, OrthographicView, type OrthographicViewState, type PickingInfo } from '@deck.gl/core';
import { DataFilterExtension } from '@deck.gl/extensions';
import { ScatterplotLayer } from '@deck.gl/layers';
import { WORLD, type MapData } from '../data/types';
import { countColor } from './colors';
import { Glide } from './glide';

export interface Camera {
  x: number;
  y: number;
  /** Pixels per world unit, as a power of 2. */
  zoom: number;
}

/** What to draw. `lit` null means nothing is singled out. */
export interface Scene {
  years: [number, number];
  lit: Uint32Array | null;
  /** The points of one song, ringed. */
  ringed: Uint32Array | null;
  hovered: number | null;
}

/** Screen space covered by panels, which a camera move keeps clear. */
export interface Insets {
  top: number;
  right: number;
  bottom: number;
  left: number;
}

export interface MapEvents {
  onhover: (point: number | null, x: number, y: number) => void;
  onclick: (point: number | null) => void;
  oncamera: (camera: Camera, moved: boolean) => void;
}

const yearFilter = new DataFilterExtension({ filterSize: 1 });
const MAX_ZOOM = 9;
/** Opacity of the lines that are not lit. Far out they overlap, so each must be fainter. deck.gl raises it to 1/2.2. */
const dimmed = (zoom: number) => 0.003 + 0.015 * Math.max(0, Math.min(1, zoom / 3));
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

export class LyricMap {
  private deck: Deck<OrthographicView>;
  /** Points from least to most shared, so the brightest are drawn last. */
  private order: Uint32Array;
  private base: { length: number; attributes: Record<string, unknown> };
  private lit: { source: Uint32Array | null; layerData: { length: number; attributes: Record<string, unknown> } } = {
    source: null,
    layerData: { length: 0, attributes: {} },
  };
  private view: OrthographicViewState = { target: [WORLD / 2, WORLD / 2, 0], zoom: 0 };
  private scene: Scene = { years: [0, 9999], lit: null, ringed: null, hovered: null };
  private colors: Uint8Array;
  private times: Float32Array;
  /** The map without its outermost few lines. */
  private home: [number, number, number, number];

  constructor(
    private container: HTMLDivElement,
    private data: MapData,
    private events: MapEvents,
  ) {
    const n = data.points;
    this.order = new Uint32Array(n).map((_, i) => i).sort((a, b) => data.count[a] - data.count[b]);
    const palette = new Map<number, [number, number, number]>();
    this.colors = new Uint8Array(4 * n);
    this.times = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const count = data.count[i];
      let color = palette.get(count);
      if (!color) palette.set(count, (color = countColor(count)));
      this.colors.set(color, 4 * i);
      this.colors[4 * i + 3] = 255;
      this.times[i] = data.songs.time[data.song[i]];
    }
    this.home = this.extent(this.order, 0.0005);
    this.base = this.gather(this.order);
    this.view = this.fitted(this.home, { top: 0, right: 0, bottom: 0, left: 0 });
    this.deck = new Deck({
      parent: container,
      views: new OrthographicView({ id: 'map', flipY: false }),
      controller: { inertia: 250, doubleTapZoom: true, scrollZoom: { speed: 0.012, smooth: false } } as never,
      viewState: this.view as never,
      layers: this.layers(),
      pickingRadius: 5,
      getCursor: ({ isDragging, isHovering }) => (isDragging ? 'grabbing' : isHovering ? 'pointer' : 'grab'),
      onViewStateChange: ({ viewState, interactionState }) => {
        const next = viewState as OrthographicViewState;
        this.setView(next, !!(interactionState.isDragging || interactionState.isZooming || interactionState.isPanning));
      },
      onHover: (info) => events.onhover(this.pointAt(info), info.x, info.y),
      onClick: (info) => events.onclick(this.pointAt(info)),
    }) as unknown as Deck<OrthographicView>;
  }

  draw(scene: Scene): void {
    this.scene = scene;
    this.deck.setProps({ layers: this.layers() });
  }

  /** Move so these points fill the free part of the screen; all points when null. `core` goes for where most of them are. */
  fit(points: ArrayLike<number> | null, insets: Insets, { milliseconds, core = false }: { milliseconds?: number; core?: boolean } = {}): void {
    const box = points && points.length ? this.extent(core ? this.core(points) : points) : this.home;
    this.go(this.fitted(box, insets), milliseconds);
  }

  zoomBy(step: number): void {
    this.go({ target: this.view.target, zoom: this.zoom + step }, 250);
  }

  get camera(): Camera {
    const [x, y] = this.view.target as number[];
    return { x, y, zoom: this.zoom };
  }

  destroy(): void {
    this.deck.finalize();
  }

  private get zoom(): number {
    return this.view.zoom as number;
  }

  private clampZoom = (zoom: number) => Math.max(-3, Math.min(MAX_ZOOM, zoom));

  /** Glide there from wherever the camera is now; a drag or the wheel takes over. */
  private go({ target, zoom }: OrthographicViewState, milliseconds?: number): void {
    const to = this.clampZoom(zoom as number);
    const view = { target, zoom: to, zoomX: to, zoomY: to };
    if (milliseconds === 0 || reducedMotion() || !this.deck.isInitialized) return this.setView(view, false);
    const { clientWidth: width, clientHeight: height } = this.container;
    // deck.gl reports each frame of the move to setView, so the camera here is always the one on screen.
    this.deck.setProps({
      viewState: {
        ...view,
        minZoom: -3,
        maxZoom: MAX_ZOOM,
        transitionDuration: milliseconds ?? 'auto',
        transitionInterpolator: new Glide(Math.min(width, height), milliseconds),
        transitionEasing: ease,
      } as never,
    });
  }

  private setView(view: OrthographicViewState, moved: boolean): void {
    this.view = { ...view, zoom: this.clampZoom(view.zoom as number), minZoom: -3, maxZoom: MAX_ZOOM };
    // Point size follows the zoom, so the layers are renewed too; their data is untouched.
    this.deck.setProps({ viewState: this.view as never, layers: this.layers() });
    this.events.oncamera(this.camera, moved);
  }

  /** The middle of the points, `trim` left out on each side, so that stray lines do not push the camera out. */
  private extent(points: ArrayLike<number>, trim = 0.04): [number, number, number, number] {
    const side = (axis: 0 | 1) => {
      const values = Float32Array.from(points, (p: number) => this.data.position[2 * p + axis]).sort();
      const cut = Math.floor(values.length * trim);
      return [values[cut], values[values.length - 1 - cut]];
    };
    const [[x0, x1], [y0, y1]] = [side(0), side(1)];
    return [x0, y0, x1, y1];
  }

  /** The 70% of the points nearest to their middle. */
  private core(points: ArrayLike<number>): number[] {
    const { position } = this.data;
    const middle = [0, 1].map((axis) => Float32Array.from(points, (p: number) => position[2 * p + axis]).sort()[points.length >> 1]);
    const away = (p: number) => Math.hypot(position[2 * p] - middle[0], position[2 * p + 1] - middle[1]);
    return Array.from(points).sort((a, b) => away(a) - away(b)).slice(0, Math.ceil(points.length * 0.7));
  }

  private fitted([x0, y0, x1, y1]: [number, number, number, number], insets: Insets): OrthographicViewState {
    const { clientWidth: width, clientHeight: height } = this.container;
    const free = [Math.max(80, width - insets.left - insets.right - 90), Math.max(80, height - insets.top - insets.bottom - 60)];
    const zoom = Math.min(5, Math.log2(Math.min(free[0] / Math.max(1, x1 - x0), free[1] / Math.max(1, y1 - y0))));
    const scale = 2 ** zoom;
    return {
      target: [(x0 + x1) / 2 + (insets.right - insets.left) / 2 / scale, (y0 + y1) / 2 + (insets.top - insets.bottom) / 2 / scale, 0],
      zoom,
    };
  }

  private gather(points: Uint32Array) {
    const position = new Float32Array(2 * points.length);
    const color = new Uint8Array(4 * points.length);
    const time = new Float32Array(points.length);
    const colors = new Uint32Array(this.colors.buffer);
    const out = new Uint32Array(color.buffer);
    points.forEach((p, i) => {
      position[2 * i] = this.data.position[2 * p];
      position[2 * i + 1] = this.data.position[2 * p + 1];
      out[i] = colors[p];
      time[i] = this.times[p];
    });
    return {
      length: points.length,
      attributes: {
        getPosition: { value: position, size: 2 },
        getFillColor: { value: color, size: 4, normalized: true },
        getFilterValue: { value: time, size: 1 },
      },
    };
  }

  private pointAt(info: PickingInfo): number | null {
    if (info.index < 0) return null;
    if (info.layer?.id === 'all') return this.order[info.index];
    if (info.layer?.id === 'lit') return this.lit.source?.[info.index] ?? null;
    return null;
  }

  private layers() {
    const { years, lit, ringed, hovered } = this.scene;
    if (lit !== this.lit.source) this.lit = { source: lit, layerData: lit ? this.gather(lit) : { length: 0, attributes: {} } };
    // A dot is a fixed size on the map, but never so small that it vanishes nor so large that it covers its neighbours.
    const radius = Math.max(0.75, Math.min(7, 0.42 * 2 ** (this.zoom * 0.62)));
    const filter = {
      extensions: [yearFilter],
      filterRange: [years[0], years[1] - 0.0005] as [number, number],
      radiusUnits: 'pixels' as const,
      getRadius: 1,
      stroked: false,
    };
    const ring = (id: string, points: ArrayLike<number>, extra: number, color: [number, number, number, number], width: number) =>
      new ScatterplotLayer<number>({
        id,
        data: Array.from(points),
        getPosition: (p) => [this.data.position[2 * p], this.data.position[2 * p + 1]],
        filled: false,
        stroked: true,
        radiusUnits: 'pixels',
        lineWidthUnits: 'pixels',
        getRadius: 1,
        radiusScale: radius + extra,
        getLineWidth: width,
        getLineColor: color,
      });
    return [
      new ScatterplotLayer({ id: 'all', data: this.base as never, ...filter, radiusScale: radius, opacity: lit ? dimmed(this.zoom) : 0.8, pickable: !lit }),
      lit && new ScatterplotLayer({ id: 'lit', data: this.lit.layerData as never, ...filter, radiusScale: radius + (lit.length < 400 ? 2.6 : 1.3), opacity: 0.95, pickable: true }),
      ringed && ring('ringed', ringed, 3, [255, 255, 255, 220], 1.5),
      hovered !== null && ring('hovered', [hovered], 5, [255, 255, 255, 255], 2),
    ];
  }
}
