// The story's words. Every number comes from story.json, which pipeline/story.py works out from the scores.
import { pointsOfSong } from '../data/load';
import type { MapData } from '../data/types';
import { number } from '../panels/ranks';

export interface StoryStep {
  title: string;
  text: string[];
  /** Light these lines and every line similar to them. */
  like?: number[];
  /** Light exactly these lines. */
  points?: number[];
  /** Move to what is lit; the whole map otherwise. */
  focus?: 'lit';
  /** Play the years forward from this one. */
  playFrom?: number;
  /** Lines to list with their counts. */
  lines?: number[];
  ranking?: { song: number; note: string }[];
  /** Bars: [decade, percent]. */
  decades?: [number, number][];
  caption?: string;
}

/** Written by pipeline/story.py. */
interface Figures {
  phrases: Record<'love' | 'eyes' | 'letgo' | 'night', Phrase>;
  example: { song: number; top: number[]; low: number[] };
  leaders: { song: number; low: number; high: number }[];
  /** Mean words per line. */
  words: { leaders: number; all: number };
  /** Different songs that come first in at least one of `resamples`. */
  winners: number;
  resamples: number;
  /** Mean score per decade: [decade, score]. */
  decades: [number, number][];
  /** Mean words per line: [decade, words]. */
  wordsByDecade: [number, number][];
  /** Percent of lines that no other song shares. */
  unshared: number;
}

interface Phrase {
  /** The line that stands for the phrase. */
  point: number;
  /** Songs with exactly these words, and songs with these or similar ones. */
  exact: number;
  songs: number;
  /** Differently worded lines counted as similar. */
  variants: number[];
  first: { point: number; song: number; year: number };
  /** Percent of each decade's hits that have it. */
  decades: [number, number][];
}

export async function loadSteps(data: MapData, texts: Promise<(point: number) => string>): Promise<StoryStep[]> {
  const [figures, textOf] = await Promise.all([fetch(`${import.meta.env.BASE_URL}data/story.json`).then((r) => r.json() as Promise<Figures>), texts]);
  const { phrases, example, leaders, words, winners, resamples, decades, wordsByDecade, unshared } = figures;
  const { songs, meta } = data;
  const said = (point: number) => `“${textOf(point)}”`;
  const by = (song: number) => `${songs.title[song]} (${songs.credit[song]}, ${songs.debut[song].slice(0, 4)})`;
  const peak = phrases.letgo.decades.reduce((a, b) => (b[1] > a[1] ? b : a));
  const top = decades.reduce((a, b) => (b[1] > a[1] ? b : a));
  const latest = decades[decades.length - 1];
  const names = leaders.slice(0, 3).map((l) => songs.title[l.song]);
  const candidates = `${names[0]}, ${names[1]} and ${names[2]}`;
  const wordsIn = (decade: number) => wordsByDecade.find(([d]) => d === decade)![1];
  const love = phrases.love.decades;

  return [
    {
      title: 'Three words',
      text: [
        `“I love you” is a line, word for word, in ${phrases.love.exact} Top 20 hits. Add its near twins, such as ${phrases.love.variants.slice(0, 2).map(said).join(' and ')}, and it is in ${phrases.love.songs}.`,
        'If a cliche is something said so often that it stops being noticed, this is a good place to start.',
      ],
      like: [phrases.love.point],
      focus: 'lit',
    },
    {
      title: 'Every line of every hit',
      text: [
        `This is the whole map: ${number(meta.lines)} lines from ${number(meta.songs)} songs that reached the Top 20 since ${meta.minYear}.`,
        'A language model has read them all. Lines that mean similar things sit close together, and the more songs share a line, the brighter its dot.',
      ],
    },
    {
      title: 'It’s in your eyes',
      text: [
        `Some places are crowded. Here ${phrases.eyes.songs} different songs look into someone’s eyes and see the truth there.`,
        'Few people talk like this at home. It is a line we learned from songs.',
      ],
      like: [phrases.eyes.point],
      focus: 'lit',
      lines: [phrases.eyes.point, ...phrases.eyes.variants.slice(0, 3)],
    },
    {
      title: 'Never letting go',
      text: [`${phrases.letgo.songs} songs make some version of this promise. It was most popular in the ${peak[0]}s, when ${peak[1]}% of hits made it.`],
      like: [phrases.letgo.point],
      focus: 'lit',
      decades: phrases.letgo.decades,
      caption: `Share of each decade’s hits with a line like ${said(phrases.letgo.point)}`,
    },
    {
      title: 'How to score a line',
      text: [
        'Take one line and light up every other song that says the same thing. The number of songs is the line’s score.',
        `Most lines score nothing: ${unshared}% have no twin in any other hit. Pop is more original, line by line, than its reputation.`,
      ],
      like: [phrases.night.point],
      lines: [phrases.night.point],
    },
    {
      title: 'How to score a song',
      text: [
        `Now do that for every line of a song and take the average. This is ${by(example.song)}. Some of its lines are everywhere, others are almost its own.`,
        'Repeats within a song count once, and covers of it do not count at all.',
      ],
      points: Array.from(pointsOfSong(data, example.song)),
      lines: [...example.top, ...example.low],
    },
    {
      title: 'The first answer',
      text: ['These songs come out on top. Any of them could be called the most cliche hit ever written.'],
      points: leaders.flatMap((l) => Array.from(pointsOfSong(data, l.song))),
      ranking: leaders.map((l) => ({ song: l.song, note: `Somewhere between ${number(l.low)} and ${number(l.high)} of ${number(meta.ranked)}` })),
    },
    {
      title: 'Is that fair?',
      text: [
        `The leaders are short and plain: ${words.leaders} words a line, against ${words.all} for all songs. Is a song a cliche because it says “I need you”, or is that just how people talk?`,
        `So we tried a second score that forgives everyday speech. Then three AI readers compared ${meta.judged.pairs} pairs of songs, without seeing any scores. They sided with the simple count ${meta.judged.common} times and with the clever one ${meta.judged.stock} times. We kept the simple count.`,
      ],
      points: leaders.flatMap((l) => Array.from(pointsOfSong(data, l.song))),
    },
    {
      title: 'Who said it first?',
      text: [
        `Every cliche was new once. In these charts, the first to say it was ${by(phrases.eyes.first.song)}: ${said(phrases.eyes.first.point)}.`,
        'Watch the others follow. (Older songs surely said it too, but the chart begins in 1958.)',
      ],
      like: [phrases.eyes.point],
      focus: 'lit',
      playFrom: phrases.eyes.first.year,
      decades: phrases.eyes.decades,
      caption: 'Share of each decade’s hits with a line like it',
    },
    {
      title: 'The verdict',
      text: [
        `So which song is it? ${candidates} are fair candidates, but there is no honest single answer. When the songs are scored again and again with a random draw of their own lines, ${winners} different songs come first at least once in ${number(resamples)} tries.`,
        `The era is clearer. Hits of the ${top[0]}s share the most lines, and those of the ${latest[0]}s the fewest. Lines have grown longer, from ${wordsIn(top[0])} words to ${wordsIn(latest[0])}, and longer lines are harder to repeat. But plain love talk has faded too: ${love[0][1]}% of ${love[0][0]}s hits had a line like “I love you”, against ${love[love.length - 1][1]}% in the ${love[love.length - 1][0]}s.`,
        'If you think pop keeps getting more cliche, its lyrics disagree.',
      ],
    },
    {
      title: 'Your turn',
      text: ['Look up a song you love and see how many other hits say the same things. Or type a phrase and watch where it lights up.'],
    },
  ];
}
