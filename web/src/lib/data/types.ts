/** Everything the site knows, as columns: a point is one line of one song. */
export interface MapData {
  meta: Meta;
  points: number;
  /** World positions, x then y, 0 to WORLD. */
  position: Float32Array;
  song: Uint16Array;
  /** Other songs with a similar line. */
  count: Uint16Array;
  region: Uint8Array;
  /** The text number of each point. Points are sorted by it. */
  text: Uint32Array;
  /** The first point of each text; one extra entry closes the last. */
  textStart: Uint32Array;
  songs: Songs;
  /** The points of song s are songPoints[songStart[s] .. songStart[s + 1]]. */
  songPoints: Uint32Array;
  songStart: Uint32Array;
  artists: Artist[];
  artistsOfSong: number[][];
  regions: { large: LargeRegion[]; small: SmallRegion[] };
  /** Most shared idea first. */
  families: Family[];
}

export interface Meta {
  songs: number;
  ranked: number;
  lines: number;
  texts: number;
  minYear: number;
  maxYear: number;
  lastDebut: string;
  similarSongsPerFile: number;
  threshold: number;
  judged: Judged;
}

/** How the scores did against pairs judged blind. */
export interface Judged {
  /** Pairs of songs, and how many each score agreed on. */
  pairs: number;
  common: number;
  stock: number;
  linePairs: number;
  /** Percent of the judged line pairs above the threshold that were judged similar. */
  precision: number;
}

/** Columns, one entry per song. Ranks are null for songs that are not ranked. */
export interface Songs {
  title: string[];
  credit: string[];
  debut: string[];
  /** Debut in years, 1984.5 for mid 1984. */
  time: number[];
  peak: number[];
  /** Empty for English. */
  language: string[];
  score: (number | null)[];
  rank: (number | null)[];
  /** The places the song takes in nine of ten resamples. */
  low: (number | null)[];
  high: (number | null)[];
  /** How many of its lines an earlier hit already had; null before 1970, when there is too little history. */
  earlier: (number | null)[];
}

export interface Artist {
  index: number;
  id: string;
  name: string;
  songs: number[];
}

export interface LargeRegion {
  name: string;
  x: number;
  y: number;
  lines: number;
}

export interface SmallRegion extends LargeRegion {
  parent: number;
}

export interface Family {
  /** The point whose line stands for the family. */
  point: number;
  songs: number;
  lines: number;
}

export type Ranking = 'phrases' | 'songs';

export const WORLD = 1000;
