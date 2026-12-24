import { WORLD, type Artist, type Family, type LargeRegion, type MapData, type Meta, type SmallRegion, type Songs } from './types';

const url = (name: string) => `${import.meta.env.BASE_URL}data/${name}`;

async function get(name: string): Promise<Response> {
  const response = await fetch(url(name));
  if (!response.ok) throw new Error(`${name}: ${response.status}`);
  return response;
}

const json = async <T>(name: string): Promise<T> => (await get(name)).json();

/** The .bin files are gzipped by the pipeline, because the host does not compress them. */
async function unzipped(name: string): Promise<Response> {
  const response = await get(name);
  return new Response(response.body!.pipeThrough(new DecompressionStream('gzip')));
}

/** Starts of runs, given their lengths, with one extra entry at the end. */
function starts(lengths: ArrayLike<number>): Uint32Array {
  const out = new Uint32Array(lengths.length + 1);
  for (let i = 0; i < lengths.length; i++) out[i + 1] = out[i] + lengths[i];
  return out;
}

export async function loadMapData(): Promise<MapData> {
  type Row = [string, number, number, number];
  const [buffer, meta, songs, artistRows, regionRows, familyRows] = await Promise.all([
    unzipped('points.bin').then((r) => r.arrayBuffer()),
    json<Meta>('meta.json'),
    json<Songs>('songs.json'),
    json<[string, string, number[]][]>('artists.json'),
    json<{ large: Row[]; small: [...Row, number][] }>('regions.json'),
    json<[number, number, number][]>('families.json'),
  ]);

  const [version, texts, points] = new Uint32Array(buffer, 0, 3);
  if (version !== 1) throw new Error(`points.bin has version ${version}`);
  const u16 = (n: number, length = points) => new Uint16Array(buffer, 12 + 2 * points * n, length);
  const [x, y, song, count] = [u16(0), u16(1), u16(2), u16(3)];
  const textStart = starts(u16(4, texts));
  const region = new Uint8Array(buffer, 12 + 8 * points + 2 * texts, points);

  const position = new Float32Array(2 * points);
  for (let i = 0; i < points; i++) {
    position[2 * i] = (x[i] / 65535) * WORLD;
    position[2 * i + 1] = (y[i] / 65535) * WORLD;
  }
  const text = new Uint32Array(points);
  for (let t = 0; t < texts; t++) text.fill(t, textStart[t], textStart[t + 1]);

  const perSong = new Uint32Array(songs.title.length);
  for (const s of song) perSong[s]++;
  const songStart = starts(perSong);
  const next = songStart.slice();
  const songPoints = new Uint32Array(points);
  for (let i = 0; i < points; i++) songPoints[next[song[i]]++] = i;

  const artists: Artist[] = artistRows.map(([id, name, members], index) => ({ index, id, name, songs: members }));
  const artistsOfSong: number[][] = songs.title.map(() => []);
  for (const a of artists) for (const s of a.songs) artistsOfSong[s].push(a.index);

  const place = ([name, rx, ry, lines]: Row): LargeRegion => ({ name, x: rx * WORLD, y: ry * WORLD, lines });
  const small: SmallRegion[] = regionRows.small.map(([name, rx, ry, lines, parent]) => ({ ...place([name, rx, ry, lines]), parent }));
  const families: Family[] = familyRows.map(([point, familySongs, lines]) => ({ point, songs: familySongs, lines }));

  return {
    meta, points, position, song, count, region, text, textStart, songs, songPoints, songStart, artists, artistsOfSong,
    regions: { large: regionRows.large.map(place), small }, families,
  };
}

export const loadTexts = async (): Promise<string[]> => (await (await unzipped('lines.bin')).text()).split('\n');

export const pointsOfSong = (data: MapData, song: number) => data.songPoints.subarray(data.songStart[song], data.songStart[song + 1]);

type SimilarFile = { ids: Uint32Array; offsets: Uint32Array; others: Uint32Array };
const similarFiles = new Map<number, Promise<SimilarFile>>();

/** The points with a line similar to this one, in other songs, most similar first. */
export async function similarTo(data: MapData, point: number): Promise<Uint32Array> {
  const file = Math.floor(data.song[point] / data.meta.similarSongsPerFile);
  let loading = similarFiles.get(file);
  if (!loading) {
    loading = unzipped(`similar/${file}.bin`)
      .then((r) => r.arrayBuffer())
      .then((buffer) => {
        const all = new Uint32Array(buffer);
        const n = all[0];
        return { ids: all.subarray(1, 1 + n), offsets: all.subarray(1 + n, 2 + 2 * n), others: all.subarray(2 + 2 * n) };
      });
    similarFiles.set(file, loading);
    loading.catch(() => similarFiles.delete(file)); // a failed download may be tried again
  }
  const { ids, offsets, others } = await loading;
  const i = ids.indexOf(point);
  return i < 0 ? new Uint32Array() : others.subarray(offsets[i], offsets[i + 1]);
}
