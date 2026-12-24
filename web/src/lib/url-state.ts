// Shareable links. Songs, artists and lines are named, not numbered, because numbers change when the data is refreshed.
import type { Explorer } from './filters/explorer.svelte';
import type { MapData } from './data/types';

const songName = (data: MapData, song: number) => `${data.songs.title[song]} | ${data.songs.credit[song]}`;

export function toParams(explorer: Explorer, story: number | null): URLSearchParams {
  const { data } = explorer;
  const params = new URLSearchParams();
  if (story !== null) {
    params.set('story', String(story + 1));
    return params;
  }
  if (explorer.start !== data.meta.minYear) params.set('from', String(Math.round(explorer.start)));
  if (explorer.end !== data.meta.maxYear + 1) params.set('to', String(Math.round(explorer.end) - 1));
  for (const a of explorer.artists) params.append('artist', data.artists[a].id);
  if (explorer.phrase.trim()) params.set('q', explorer.phrase.trim());
  if (explorer.like !== null && explorer.texts) params.set('like', explorer.textOf(explorer.like));
  if (explorer.song !== null) params.set('song', songName(data, explorer.song));
  if (explorer.ranking) params.set('rank', explorer.ranking);
  return params;
}

/** Apply a link. Returns the story step it asks for, if any. The `like` line needs the texts, so it waits for them. */
export function applyParams(params: URLSearchParams, explorer: Explorer, textsReady: Promise<void>): number | null {
  const { data } = explorer;
  const year = (name: string) => {
    const value = Number(params.get(name));
    return value >= data.meta.minYear && value <= data.meta.maxYear ? Math.round(value) : null;
  };
  explorer.start = year('from') ?? explorer.start;
  explorer.end = Math.max(explorer.start + 1, (year('to') ?? data.meta.maxYear) + 1);
  const wanted = params.getAll('artist');
  explorer.artists = data.artists.filter((a) => wanted.includes(a.id)).map((a) => a.index);
  explorer.setPhrase(params.get('q') ?? '');
  const like = params.get('like');
  if (like) {
    textsReady.then(() => {
      const text = explorer.texts!.indexOf(like);
      if (text >= 0) explorer.setLike(data.textStart[text]);
    });
  }
  const song = params.get('song');
  if (song) {
    const found = data.songs.title.findIndex((_, i) => songName(data, i) === song);
    if (found >= 0) explorer.song = found;
  }
  const rank = params.get('rank');
  if (rank === 'phrases' || rank === 'songs') explorer.ranking = rank;
  const story = Number(params.get('story'));
  return story >= 1 ? Math.floor(story) - 1 : null;
}
