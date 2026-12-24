<script lang="ts">
  import { WORLD, type MapData } from '../data/types';
  import type { Camera } from './lyric-map';

  interface Props {
    data: MapData;
    camera: Camera;
    width: number;
    height: number;
    years: [number, number];
    lit: Uint32Array | null;
    textOf: ((point: number) => string) | null;
    /** Screen boxes covered by panels, as left, top, right, bottom. */
    covered: [number, number, number, number][];
  }

  let { data, camera, width, height, years, lit, textOf, covered }: Props = $props();

  interface Label {
    key: string;
    text: string;
    x: number;
    y: number;
    kind: 'large' | 'small' | 'line';
  }

  const SIZE = { large: 17, small: 13, line: 12 };
  /** From this many pixels per world unit, single lines are written out. */
  const LINES_FROM = 26;
  const MAX_LINES = 34;

  const scale = $derived(2 ** camera.zoom);
  const px = (x: number) => (x - camera.x) * scale + width / 2;
  const py = (y: number) => height / 2 - (y - camera.y) * scale;

  // Points by map cell, so that only those on screen are looked at.
  const CELLS = 125;
  const grid = $derived.by(() => {
    const cells: number[][] = Array.from({ length: CELLS * CELLS }, () => []);
    const at = (v: number) => Math.min(CELLS - 1, Math.floor((v / WORLD) * CELLS));
    for (let p = 0; p < data.points; p++) cells[at(data.position[2 * p + 1]) * CELLS + at(data.position[2 * p])].push(p);
    return cells;
  });

  /** The most shared lines on screen, each wording once. */
  function linesInView(): number[] {
    const [halfW, halfH] = [width / 2 / scale, height / 2 / scale];
    const cell = (v: number) => Math.max(0, Math.min(CELLS - 1, Math.floor((v / WORLD) * CELLS)));
    const only = lit && new Set(lit);
    const best = new Map<number, number>();
    for (let cy = cell(camera.y - halfH); cy <= cell(camera.y + halfH); cy++) {
      for (let cx = cell(camera.x - halfW); cx <= cell(camera.x + halfW); cx++) {
        for (const p of grid[cy * CELLS + cx]) {
          const time = data.songs.time[data.song[p]];
          if (time < years[0] || time >= years[1] || (only && !only.has(p))) continue;
          if (Math.abs(data.position[2 * p] - camera.x) > halfW || Math.abs(data.position[2 * p + 1] - camera.y) > halfH) continue;
          const seen = best.get(data.text[p]);
          if (seen === undefined || data.count[p] > data.count[seen]) best.set(data.text[p], p);
        }
      }
    }
    return [...best.values()].sort((a, b) => data.count[b] - data.count[a]).slice(0, 220);
  }

  const labels = $derived.by<Label[]>(() => {
    if (!width) return [];
    const taken = [...covered];
    const placed: Label[] = [];
    const place = (label: Label): boolean => {
      const w = Math.min(label.kind === 'line' ? 240 : 170, label.text.length * SIZE[label.kind] * 0.56) + 8;
      const h = SIZE[label.kind] * 1.3 * (label.kind !== 'line' && label.text.length * SIZE[label.kind] * 0.56 > 170 ? 2 : 1) + 4;
      const box: [number, number, number, number] = [label.x - w / 2, label.y - h / 2, label.x + w / 2, label.y + h / 2];
      if (box[2] < 0 || box[0] > width || box[3] < 0 || box[1] > height) return false;
      if (taken.some((t) => box[0] < t[2] && box[2] > t[0] && box[1] < t[3] && box[3] > t[1])) return false;
      taken.push(box);
      placed.push(label);
      return true;
    };
    if (scale > LINES_FROM && textOf) {
      let count = 0;
      for (const p of linesInView()) {
        if (count >= MAX_LINES) break;
        if (place({ key: `l${p}`, text: textOf(p), x: px(data.position[2 * p]), y: py(data.position[2 * p + 1]) - 14, kind: 'line' })) count++;
      }
      return placed;
    }
    const regions = (kind: 'large' | 'small') =>
      data.regions[kind].map((r, i) => ({ key: `${kind}${i}`, text: r.name, x: px(r.x), y: py(r.y), kind, lines: r.lines })).sort((a, b) => b.lines - a.lines);
    // Far out only the large regions; closer in, small regions take over.
    const close = scale > 2.1;
    if (!close) regions('large').forEach(place);
    if (scale > 1.15) regions('small').forEach(place);
    return placed;
  });
</script>

<div class="labels" aria-hidden="true">
  {#each labels as label (label.key)}
    <span class={label.kind} style:transform="translate({label.x}px, {label.y}px) translate(-50%, -50%)">{label.text}</span>
  {/each}
</div>

<style>
  .labels {
    position: absolute;
    inset: 0;
    overflow: hidden;
    pointer-events: none;
  }
  span {
    position: absolute;
    left: 0;
    top: 0;
    max-width: 170px;
    text-align: center;
    line-height: 1.2;
    text-shadow:
      0 0 3px var(--bg),
      0 0 6px var(--bg),
      0 0 10px var(--bg);
    animation: appear 0.25s;
  }
  @keyframes appear {
    from {
      opacity: 0;
    }
  }
  .large {
    font: 400 17px/1.2 var(--serif);
    color: #fff;
    width: max-content;
  }
  .small {
    font-size: 13px;
    color: #dfe2f3;
    width: max-content;
  }
  .line {
    font-size: 12px;
    color: #f4f2fa;
    max-width: 240px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
</style>
