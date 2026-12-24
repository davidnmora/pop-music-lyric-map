<script lang="ts">
  import { pointsOfSong, similarTo } from '../data/load';
  import type { Explorer } from '../filters/explorer.svelte';
  import { cssColor } from '../map/colors';
  import { number, placing } from './ranks';
  import RankRange from './RankRange.svelte';

  interface Props {
    explorer: Explorer;
    song: number;
    /** A line of this song to open first, when it was picked on the map. */
    line: number | null;
    onclose: () => void;
    onsong: (song: number, line: number | null) => void;
    onartist: (artist: number) => void;
    onlike: (point: number) => void;
    onhover: (point: number | null) => void;
  }

  let { explorer, song, line, onclose, onsong, onartist, onlike, onhover }: Props = $props();
  const data = $derived(explorer.data);
  const { songs, meta } = $derived(data);
  const EXAMPLES = 4;

  const lines = $derived(Array.from(pointsOfSong(data, song)).sort((a, b) => data.count[b] - data.count[a] || a - b));
  // Follows the picked line; opening another line by hand overrides it until the next pick.
  let open = $derived(line);
  const place = $derived(placing(songs, song));

  interface Examples {
    before: number[];
    after: number[];
    beforeCount: number;
    afterCount: number;
  }
  /** One line per other song, split by whether that song charted first. */
  async function examples(point: number): Promise<Examples> {
    const seen = new Set<number>();
    const groups: { before: number[]; after: number[] } = { before: [], after: [] };
    for (const p of await similarTo(data, point)) {
      const other = data.song[p];
      if (seen.has(other)) continue;
      seen.add(other);
      groups[songs.time[other] < songs.time[song] ? 'before' : 'after'].push(p);
    }
    return { before: groups.before.slice(0, EXAMPLES), after: groups.after.slice(0, EXAMPLES), beforeCount: groups.before.length, afterCount: groups.after.length };
  }
</script>

{#snippet group(when: string, points: number[], count: number)}
  {#if points.length}
    <h4>{number(count)} {when} {count === 1 ? 'hit has' : 'hits have'} it</h4>
    {#each points as p (p)}
      <button class="plain example" onclick={() => onsong(data.song[p], p)} onmouseenter={() => onhover(p)} onmouseleave={() => onhover(null)}>
        “{explorer.textOf(p)}” <span>{songs.title[data.song[p]]}, {songs.credit[data.song[p]]}, {songs.debut[data.song[p]].slice(0, 4)}</span>
      </button>
    {/each}
  {/if}
{/snippet}

<aside class="panel" aria-label="Song details">
  <button class="close plain" aria-label="Close song details" onclick={onclose}>×</button>
  <h2>{songs.title[song]}</h2>
  <p class="credit">
    {songs.credit[song]}<br />
    <span>Charted {songs.debut[song].slice(0, 4)}, peaked at #{songs.peak[song]}</span>
  </p>
  <div class="artists">
    {#each data.artistsOfSong[song] as a (a)}
      <button aria-pressed={explorer.artists.includes(a)} onclick={() => onartist(a)} title="Light every line by {data.artists[a].name}">{data.artists[a].name}</button>
    {/each}
  </div>

  {#if place}
    <section class="ranks" aria-label="How cliche is it">
      <p>Its place among {number(meta.ranked)} songs, 1 being the most cliche:</p>
      <RankRange placing={place} of={meta.ranked} />
      {#if songs.earlier[song] !== null}
        <p>{songs.earlier[song]} of its {lines.length} lines had already been sung in an earlier hit.</p>
      {/if}
    </section>
  {:else}
    <p class="note">Not ranked: {songs.language[song] ? 'only songs in English are' : 'it has too few different lines, or is two songs on one record'}.</p>
  {/if}

  <h3>Its lines, most shared first</h3>
  <ul>
    {#each lines as p (p)}
      <li class={{ open: open === p }}>
        <button class="plain line" aria-expanded={open === p} onclick={() => (open = open === p ? null : p)} onmouseenter={() => onhover(p)} onmouseleave={() => onhover(null)}>
          <span class="count" style:color={cssColor(data.count[p] + 2)}>{data.count[p]}</span>
          <span>{explorer.textOf(p)}</span>
        </button>
        {#if open === p}
          <div class="detail">
            {#if data.count[p]}
              {#await examples(p)}
                <p class="note">Loading…</p>
              {:then found}
                {@render group('earlier', found.before, found.beforeCount)}
                {@render group('later', found.after, found.afterCount)}
                <button onclick={() => onlike(p)}>Show all on the map</button>
              {:catch}
                <p class="note">Could not load the similar lines. Close this line and open it to try again.</p>
              {/await}
            {:else}
              <p class="note">No other hit has a line like this one.</p>
            {/if}
          </div>
        {/if}
      </li>
    {/each}
  </ul>
  <p class="note">The number is how many other hits have a similar line. Each line is listed once, not in the order it is sung.</p>
</aside>

<style>
  aside {
    position: relative;
    overflow: auto;
    padding: 14px 16px;
    height: 100%;
  }
  .close {
    position: absolute;
    top: 8px;
    right: 12px;
    font-size: 22px;
    line-height: 1;
  }
  h2 {
    margin: 0 28px 2px 0;
    font: 400 23px/1.2 var(--serif);
  }
  h3 {
    margin: 18px 0 4px;
    font-size: 14px;
    font-weight: 600;
  }
  h4 {
    margin: 8px 0 2px;
    font-size: 12.5px;
    font-weight: 500;
    color: var(--dim);
  }
  .credit {
    margin: 0 0 8px;
    font-size: 14.5px;
    line-height: 1.45;
  }
  .credit span,
  .note,
  .ranks p {
    color: var(--dim);
    font-size: 13px;
  }
  .ranks {
    display: grid;
    gap: 10px;
    margin-top: 14px;
  }
  .ranks p {
    margin: 0;
    line-height: 1.4;
  }
  .artists {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .artists button {
    font-size: 13px;
    border-radius: 99px;
  }
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  li.open {
    background: rgba(255, 255, 255, 0.04);
    border-radius: 6px;
  }
  .line {
    display: flex;
    gap: 10px;
    width: 100%;
    padding: 5px 4px;
    font-size: 14.5px;
    line-height: 1.35;
  }
  .count {
    flex: 0 0 32px;
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .detail {
    padding: 0 8px 10px 46px;
    font-size: 13.5px;
  }
  .example {
    display: block;
    padding: 3px 0;
    font-size: 13.5px;
    line-height: 1.35;
  }
  .example span {
    color: var(--dim);
  }
  .detail > button:not(.plain) {
    margin-top: 8px;
    font-size: 13px;
  }
</style>
