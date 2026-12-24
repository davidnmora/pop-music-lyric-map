<script lang="ts">
  import { plain } from './phrase';
  import type { Explorer } from './explorer.svelte';

  interface Props {
    explorer: Explorer;
    onsong: (song: number) => void;
    /** Called when a filter changes, so a running play can stop and the camera can follow. */
    onfilter: () => void;
  }

  let { explorer, onsong, onfilter }: Props = $props();
  const data = $derived(explorer.data);

  let open = $state(false);
  let input: HTMLInputElement;

  const artistKeys = $derived(data.artists.map((a) => ' ' + plain(a.name)));
  const songKeys = $derived(data.songs.title.map((title) => ' ' + plain(title)));

  const wanted = $derived(plain(explorer.phrase));
  /** Matches at the start of a name come first, then the longest careers or the highest peaks. */
  function find(keys: string[], weight: (i: number) => number, limit: number): number[] {
    if (!wanted) return [];
    const found: number[] = [];
    keys.forEach((key, i) => key.includes(' ' + wanted) && found.push(i));
    const first = (i: number) => (keys[i] === ' ' + wanted ? 2 : keys[i].startsWith(' ' + wanted) ? 1 : 0);
    return found.sort((a, b) => first(b) - first(a) || weight(b) - weight(a)).slice(0, limit);
  }
  const artists = $derived(find(artistKeys, (i) => data.artists[i].songs.length, 5));
  const songs = $derived(find(songKeys, (i) => -data.songs.peak[i], 6));

  function pickArtist(artist: number) {
    explorer.setPhrase('');
    if (!explorer.artists.includes(artist)) explorer.toggleArtist(artist);
    open = false;
    onfilter();
  }
  function pickSong(song: number) {
    explorer.setPhrase('');
    open = false;
    onsong(song);
  }
  function key(e: KeyboardEvent) {
    if (e.key === 'Escape' && open) {
      e.stopPropagation();
      open = false;
      input.focus();
    }
    if (e.key === 'Enter' && e.target === input) {
      open = false;
      onfilter();
    }
  }
  const clip = (text: string) => (text.length > 42 ? text.slice(0, 40) + '…' : text);
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions: Escape and leaving close the list from any row -->
<div class="search" role="search" onkeydown={key} onfocusout={(e) => !e.currentTarget.contains(e.relatedTarget as Node) && (open = false)}>
  <input
    bind:this={input}
    type="search"
    placeholder="Search a lyric, artist or song"
    aria-label="Search a lyric, artist or song"
    value={explorer.phrase}
    oninput={(e) => {
      explorer.setPhrase(e.currentTarget.value);
      open = true;
    }}
    onfocus={() => (open = true)}
  />
  {#if open && wanted.length > 1}
    <div class="results panel" tabindex="-1">
      {#if explorer.matches?.lines}
        <button class="row lyric" onclick={() => { open = false; onfilter(); }}>
          Lyrics with “{clip(explorer.phrase.trim())}”
          <span>{explorer.matches.lines.toLocaleString('en')} {explorer.matches.lines === 1 ? 'line' : 'lines'}</span>
        </button>
      {/if}
      {#if artists.length}
        <h3>Artists</h3>
        {#each artists as a (a)}
          <button class="row" onclick={() => pickArtist(a)}>
            {data.artists[a].name} <span>{data.artists[a].songs.length} {data.artists[a].songs.length === 1 ? 'song' : 'songs'}</span>
          </button>
        {/each}
      {/if}
      {#if songs.length}
        <h3>Songs</h3>
        {#each songs as s (s)}
          <button class="row" onclick={() => pickSong(s)}>
            <b>{data.songs.title[s]}</b> <span>{data.songs.credit[s]}, {data.songs.debut[s].slice(0, 4)}</span>
          </button>
        {/each}
      {/if}
    </div>
  {/if}
</div>

{#if explorer.artists.length || explorer.like !== null || explorer.phrase.trim()}
  <div class="chips">
    {#if explorer.phrase.trim()}
      <button onclick={() => explorer.setPhrase('')} aria-label="Remove filter: lyrics with {explorer.phrase}">“{clip(explorer.phrase.trim())}” <i>×</i></button>
    {/if}
    {#each explorer.artists as a (a)}
      <button onclick={() => explorer.toggleArtist(a)} aria-label="Remove filter: {data.artists[a].name}">{data.artists[a].name} <i>×</i></button>
    {/each}
    {#if explorer.like !== null}
      <button onclick={() => explorer.setLike(null)} aria-label="Remove filter: lines like this one">Like “{clip(explorer.textOf(explorer.like))}” <i>×</i></button>
    {/if}
  </div>
{/if}
{#if explorer.matches}
  <p class="count" aria-live="polite">
    {explorer.matches.lines.toLocaleString('en')} {explorer.matches.lines === 1 ? 'line' : 'lines'} in {explorer.matches.songs.toLocaleString('en')}
    {explorer.matches.songs === 1 ? 'song' : 'songs'}
  </p>
{/if}

<style>
  .search {
    position: relative;
  }
  input {
    width: 100%;
    font: inherit;
    font-size: 15px;
    color: var(--ink);
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid var(--line);
    border-radius: 8px;
    padding: 8px 10px;
  }
  .results {
    position: absolute;
    z-index: 5;
    left: 0;
    right: 0;
    top: calc(100% + 4px);
    max-height: min(420px, 55vh);
    overflow: auto;
    padding: 6px;
    background: #10142a;
  }
  h3 {
    margin: 8px 8px 2px;
    font-size: 12px;
    font-weight: 500;
    color: var(--dim);
  }
  .row {
    display: block;
    width: 100%;
    text-align: left;
    background: none;
    border: none;
    padding: 6px 8px;
    font-size: 14px;
  }
  .row b {
    font-weight: 500;
  }
  .row span {
    color: var(--dim);
    font-size: 13px;
    margin-left: 4px;
  }
  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 8px;
  }
  .chips button {
    border-color: rgba(255, 214, 122, 0.5);
    border-radius: 99px;
    font-size: 13px;
    padding: 3px 10px;
    text-align: left;
  }
  i {
    font-style: normal;
    color: var(--dim);
  }
  .count {
    margin: 8px 2px 0;
    font-size: 13px;
    color: var(--dim);
  }
</style>
