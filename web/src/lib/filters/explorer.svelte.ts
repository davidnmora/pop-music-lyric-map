import { loadTexts, pointsOfSong, similarTo } from '../data/load';
import type { MapData, Ranking } from '../data/types';

/** What the visitor (or a story step) has asked to see. Filters combine: a line is lit when it passes all of them. */
export class Explorer {
  /** The era, [start, end) in years. */
  start = $state(0);
  end = $state(0);
  artists = $state<number[]>([]);
  phrase = $state('');
  /** The line whose similar lines are lit. */
  like = $state<number | null>(null);
  /** The song whose details are open. */
  song = $state<number | null>(null);
  /** The open ranking. */
  ranking = $state<Ranking | null>(null);

  texts = $state.raw<string[] | null>(null);
  private phrasePoints = $state.raw<Uint32Array | null>(null);
  private likePoints = $state.raw<Uint32Array | null>(null);
  private worker = new Worker(new URL('./search.worker.ts', import.meta.url), { type: 'module' });
  private asked = 0;

  constructor(readonly data: MapData) {
    this.start = data.meta.minYear;
    this.end = data.meta.maxYear + 1;
    this.worker.onmessage = ({ data: { id, found } }: MessageEvent<{ id: number; found: Uint32Array }>) => {
      if (id === this.asked) this.phrasePoints = this.pointsOfTexts(found);
    };
  }

  async loadTexts(): Promise<void> {
    const texts = await loadTexts();
    this.worker.postMessage({ texts });
    this.texts = texts;
    if (this.phrase) this.setPhrase(this.phrase);
  }

  textOf = (point: number): string => this.texts?.[this.data.text[point]] ?? '…';

  setPhrase(phrase: string): void {
    this.phrase = phrase;
    this.asked++;
    if (phrase.trim().length < 2) this.phrasePoints = null;
    else if (this.texts) this.worker.postMessage({ id: this.asked, query: phrase });
  }

  async setLike(point: number | null): Promise<void> {
    this.like = point;
    if (point === null) {
      this.likePoints = null;
      return;
    }
    const others = await similarTo(this.data, point);
    if (this.like !== point) return;
    this.likePoints = Uint32Array.from([point, ...others]);
  }

  toggleArtist(artist: number): void {
    this.artists = this.artists.includes(artist) ? this.artists.filter((a) => a !== artist) : [...this.artists, artist];
  }

  clear(): void {
    this.artists = [];
    this.setPhrase('');
    this.setLike(null);
  }

  private pointsOfTexts(texts: Uint32Array): Uint32Array {
    const { textStart } = this.data;
    const out: number[] = [];
    for (const t of texts) for (let p = textStart[t]; p < textStart[t + 1]; p++) out.push(p);
    return Uint32Array.from(out);
  }

  /** Points passing the artist, phrase and similar-line filters; null when none is set. The era is applied when drawing. */
  readonly lit = $derived.by<Uint32Array | null>(() => {
    const sets: Uint32Array[] = [];
    if (this.artists.length) {
      const songs = new Set(this.artists.flatMap((a) => this.data.artists[a].songs));
      sets.push(Uint32Array.from([...songs].flatMap((s) => Array.from(pointsOfSong(this.data, s)))));
    }
    if (this.phrasePoints) sets.push(this.phrasePoints);
    if (this.likePoints) sets.push(this.likePoints);
    if (!sets.length) return null;
    return sets.reduce((a, b) => {
      const other = new Set(b);
      return a.filter((p) => other.has(p));
    });
  });

  inEra = (point: number): boolean => {
    const time = this.data.songs.time[this.data.song[point]];
    return time >= this.start && time < this.end;
  };

  /** Lines and songs lit within the era. */
  readonly matches = $derived.by<{ lines: number; songs: number } | null>(() => {
    if (!this.lit) return null;
    const here = this.lit.filter(this.inEra);
    return { lines: here.length, songs: new Set(Array.from(here, (p) => this.data.song[p])).size };
  });
}

/** Plays the era forward from the start handle, or from the first year when the whole range is shown. */
export class EraPlayer {
  running = $state(false);
  private frame = 0;

  constructor(private explorer: Explorer) {}

  toggle(): void {
    if (this.running) this.stop();
    else this.play();
  }

  play(from?: number, to?: number, seconds?: number): void {
    this.stop();
    const { explorer } = this;
    const last = to ?? explorer.data.meta.maxYear + 1;
    const first = from ?? (explorer.end >= last ? explorer.start + 1 : explorer.end);
    const milliseconds = (seconds ?? Math.max(1.5, (last - first) * 0.22)) * 1000;
    const begun = performance.now();
    this.running = true;
    const step = (now: number) => {
      const t = Math.min(1, Math.max(0, now - begun) / milliseconds);
      explorer.end = first + (last - first) * t;
      if (t < 1) this.frame = requestAnimationFrame(step);
      else this.running = false;
    };
    this.frame = requestAnimationFrame(step);
  }

  stop(): void {
    cancelAnimationFrame(this.frame);
    if (this.running) this.explorer.end = Math.round(this.explorer.end);
    this.running = false;
  }
}
