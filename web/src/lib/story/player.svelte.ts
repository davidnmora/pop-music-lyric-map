import { similarTo } from '../data/load';
import type { MapData } from '../data/types';
import type { EraPlayer, Explorer } from '../filters/explorer.svelte';
import type { StoryStep } from './steps';

/** Runs the story: which step is showing, and what it lights. The map and the era belong to the app. */
export class StoryPlayer {
  /** Null when the story is closed. */
  index = $state<number | null>(null);
  lit = $state.raw<Uint32Array | null>(null);

  constructor(
    readonly steps: StoryStep[],
    private explorer: Explorer,
    private era: EraPlayer,
    /** Move the camera to these points, or to the whole map. */
    private look: (points: Uint32Array | null) => void,
  ) {}

  readonly step = $derived.by(() => (this.index === null ? null : this.steps[this.index]));

  async go(index: number): Promise<void> {
    const { explorer } = this;
    if (index < 0 || index >= this.steps.length) return this.close();
    this.index = index;
    const step = this.steps[index];
    explorer.clear();
    explorer.song = null;
    explorer.ranking = null;
    this.era.stop();
    const { minYear, maxYear } = explorer.data.meta;
    explorer.start = minYear;
    explorer.end = step.playFrom ? step.playFrom + 1 : maxYear + 1;
    const lit = await pointsOf(explorer.data, step);
    if (this.index !== index) return;
    this.lit = lit;
    this.look(step.focus === 'lit' ? lit : null);
    if (step.playFrom) this.era.play(step.playFrom + 1, maxYear + 1, 7);
  }

  close(): void {
    this.index = null;
    this.lit = null;
    this.era.stop();
    this.explorer.end = this.explorer.data.meta.maxYear + 1;
  }
}

async function pointsOf(data: MapData, step: StoryStep): Promise<Uint32Array | null> {
  if (!step.like && !step.points) return null;
  const similar = await Promise.all((step.like ?? []).map((point) => similarTo(data, point)));
  return Uint32Array.from(new Set([...(step.like ?? []), ...similar.flatMap((s) => Array.from(s)), ...(step.points ?? [])]));
}
