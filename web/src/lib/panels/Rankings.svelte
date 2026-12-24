<script lang="ts">
  import type { Ranking } from '../data/types';
  import type { Explorer } from '../filters/explorer.svelte';
  import { number, placing, ranked } from './ranks';
  import RankRange from './RankRange.svelte';

  interface Props {
    explorer: Explorer;
    tab: Ranking;
    onclose: () => void;
    onsong: (song: number) => void;
    onlike: (point: number) => void;
  }

  let { explorer, tab, onclose, onsong, onlike }: Props = $props();
  const data = $derived(explorer.data);
  const { songs, meta } = $derived(data);
  const TABS = [
    ['phrases', 'Phrases'],
    ['songs', 'Songs'],
  ] as const;
  const PAGE = 50;
  let shown = $state(PAGE);

  const rows = $derived.by(() => {
    if (tab === 'phrases') return [];
    const members = new Set(explorer.artists.flatMap((a) => data.artists[a].songs));
    return ranked(songs).filter((s) => songs.time[s] >= explorer.start && songs.time[s] < explorer.end && (!members.size || members.has(s)));
  });
</script>

<aside class="panel" aria-label="Rankings">
  <button class="close plain" aria-label="Close rankings" onclick={onclose}>×</button>
  <h2>The most cliche</h2>
  <div class="tabs" role="group" aria-label="Rank by">
    {#each TABS as [id, label] (id)}
      <button aria-pressed={tab === id} onclick={() => { explorer.ranking = id; shown = PAGE; }}>{label}</button>
    {/each}
  </div>
  {#if tab === 'phrases'}
    <p class="note">The lines most hits share, each standing for every line that means the same. The number is how many hits have one, covers counted once. Choose a line to light them all.</p>
    <ol>
      {#each data.families.slice(0, shown) as family (family.point)}
        <li>
          <button class="plain idea" aria-pressed={explorer.like === family.point} onclick={() => onlike(family.point)}>
            <span class="count">{number(family.songs)}</span> “{explorer.textOf(family.point)}”
          </button>
        </li>
      {/each}
    </ol>
    {#if shown < data.families.length}<button onclick={() => (shown += PAGE)}>Show more</button>{/if}
  {:else}
    <p class="note">Songs whose lines the most other hits also have. The bar shows the places a song could take: it was scored 400 times, by two language models, with its lines redrawn at random. No song is a clear first.</p>
    {#if explorer.artists.length || explorer.start > meta.minYear || explorer.end <= meta.maxYear}
      <p class="note">Showing the {number(rows.length)} songs that match your years and artists. Places are still among all {number(meta.ranked)}.</p>
    {/if}
    <ol>
      {#each rows.slice(0, shown) as s (s)}
        <li>
          <button class="plain song" onclick={() => onsong(s)}>
            <b>{songs.title[s]}</b> <span>{songs.credit[s]}, {songs.debut[s].slice(0, 4)}</span>
          </button>
          <RankRange placing={placing(songs, s)!} of={meta.ranked} />
        </li>
      {/each}
    </ol>
    {#if shown < rows.length}<button onclick={() => (shown += PAGE)}>Show more</button>{/if}
  {/if}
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
    margin: 0 28px 10px 0;
    font: 400 23px/1.2 var(--serif);
  }
  .tabs {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    font-size: 13.5px;
  }
  .note {
    color: var(--dim);
    font-size: 13px;
    line-height: 1.45;
  }
  ol {
    list-style: none;
    margin: 0 0 12px;
    padding: 0;
  }
  li {
    padding: 7px 0;
    border-top: 1px solid var(--line);
  }
  .song,
  .idea {
    width: 100%;
    font-size: 14.5px;
    line-height: 1.35;
  }
  .song b {
    font-weight: 500;
  }
  .song span {
    color: var(--dim);
    font-size: 13px;
  }
  .idea[aria-pressed='true'] {
    color: var(--accent);
  }
  .count {
    display: inline-block;
    min-width: 34px;
    color: var(--accent);
    font-variant-numeric: tabular-nums;
  }
</style>
