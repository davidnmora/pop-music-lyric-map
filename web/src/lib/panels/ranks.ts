import type { Songs } from '../data/types';

export interface Placing {
  rank: number;
  low: number;
  high: number;
}

export function placing(songs: Songs, song: number): Placing | null {
  const rank = songs.rank[song];
  return rank === null ? null : { rank, low: songs.low[song]!, high: songs.high[song]! };
}

/** Song indexes from most to least cliche; songs without a rank are left out. */
export function ranked(songs: Songs): number[] {
  return songs.rank.flatMap((r, i) => (r === null ? [] : [i])).sort((a, b) => songs.rank[a]! - songs.rank[b]!);
}

export const number = (n: number) => n.toLocaleString('en');
