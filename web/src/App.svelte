<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import { loadMapData, pointsOfSong } from './lib/data/load';
  import type { MapData } from './lib/data/types';
  import { EraPlayer, Explorer } from './lib/filters/explorer.svelte';
  import Search from './lib/filters/Search.svelte';
  import Timeline from './lib/filters/Timeline.svelte';
  import Labels from './lib/map/Labels.svelte';
  import Legend from './lib/map/Legend.svelte';
  import { LyricMap, type Camera, type Insets } from './lib/map/lyric-map';
  import About from './lib/panels/About.svelte';
  import Rankings from './lib/panels/Rankings.svelte';
  import SongPanel from './lib/panels/SongPanel.svelte';
  import { StoryPlayer } from './lib/story/player.svelte';
  import Story from './lib/story/Story.svelte';
  import { loadSteps } from './lib/story/steps';
  import { applyParams, toParams } from './lib/url-state';

  let failed = $state(false);
  let explorer = $state.raw<Explorer | null>(null);
  let era = $state.raw<EraPlayer | null>(null);
  let story = $state.raw<StoryPlayer | null>(null);
  let map = $state.raw<LyricMap | null>(null);
  let camera = $state.raw<Camera | null>(null);
  let hover = $state.raw<{ point: number; x: number; y: number } | null>(null);
  /** A line pointed at in a panel, ringed on the map. */
  let pointed = $state<number | null>(null);
  let pickedLine = $state<number | null>(null);
  let about = $state(false);
  let width = $state(0);
  let height = $state(0);
  let topHeight = $state(0);
  let bottomHeight = $state(0);
  let canvas: HTMLDivElement;

  const phone = $derived(width > 0 && width < 760);
  const data = $derived(explorer?.data ?? null);
  const storyOn = $derived(story !== null && story.index !== null);
  const side = $derived(storyOn || (explorer !== null && (explorer.song !== null || explorer.ranking !== null)));
  const years = $derived<[number, number]>(explorer ? [explorer.start, explorer.end] : [0, 9999]);
  const lit = $derived(storyOn ? story!.lit : (explorer?.lit ?? null));
  const ringed = $derived(explorer && explorer.song !== null ? pointsOfSong(explorer.data, explorer.song) : null);
  const hoverSong = $derived(hover && data ? data.song[hover.point] : 0);
  const linesPerYear = $derived.by(() => {
    if (!data) return [];
    const { minYear, maxYear } = data.meta;
    const perYear = new Array<number>(maxYear - minYear + 1).fill(0);
    const only = lit ? new Set(lit) : null;
    for (let p = 0; p < data.points; p++) if (!only || only.has(p)) perYear[Math.floor(data.songs.time[data.song[p]]) - minYear]++;
    return perYear;
  });

  const covered = $derived<[number, number, number, number][]>([
    [0, 0, phone ? width : 350, topHeight + 14],
    [0, height - bottomHeight - 8, width, height],
    ...(side ? [(phone ? [0, height * 0.48, width, height] : [width - 420, 0, width, height]) as [number, number, number, number]] : []),
  ]);

  function insets(): Insets {
    if (phone) return { top: topHeight, left: 0, right: 0, bottom: side ? height * 0.52 : bottomHeight };
    return { top: 0, left: side ? 160 : 350, right: side ? 420 : 0, bottom: bottomHeight };
  }
  // Panels open in the same moment as the camera is asked to move, so wait for the layout.
  const look = (points: ArrayLike<number> | null, core = false) => requestAnimationFrame(() => map?.fit(points, insets(), { core }));

  onMount(() => {
    let gone = false;
    (async () => {
      let loaded: MapData;
      try {
        loaded = await loadMapData();
      } catch (error) {
        console.error(error);
        failed = true;
        return;
      }
      if (gone) return;
      const ex = new Explorer(loaded);
      const player = new EraPlayer(ex);
      const textsReady = ex.loadTexts();
      textsReady.catch(() => (failed = true));
      const asked = applyParams(new URLSearchParams(location.search), ex, textsReady);
      map = new LyricMap(canvas, loaded, {
        onhover: (point, x, y) => (hover = point === null ? null : { point, x, y }),
        onclick: (point) => point !== null && openSong(loaded.song[point], point),
        oncamera: (next) => (camera = next),
      });
      explorer = ex;
      era = player;
      // The first camera brings up the panels; two frames on they are measured, and the map can keep clear of them.
      map.fit(null, insets(), { milliseconds: 0 });
      await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
      map.fit(null, insets(), { milliseconds: 0 });
      if (ex.song !== null) look(pointsOfSong(loaded, ex.song));
      const steps = await loadSteps(loaded, textsReady.then(() => ex.textOf));
      story = new StoryPlayer(steps, ex, player, (points) => look(points, true));
      if (asked !== null) story.go(Math.min(asked, steps.length - 1));
    })();
    return () => {
      gone = true;
      map?.destroy();
    };
  });

  $effect(() => {
    map?.draw({ years, lit, ringed, hovered: pointed ?? hover?.point ?? null });
  });

  $effect(() => {
    if (!explorer || !story || era?.running) return;
    const query = toParams(explorer, story.index).toString();
    history.replaceState(null, '', query ? `?${query}` : location.pathname);
  });

  function openSong(song: number, line: number | null = null) {
    if (!explorer) return;
    if (storyOn) story!.close();
    explorer.song = song;
    pickedLine = line;
    pointed = null;
  }
  function closeSong() {
    explorer!.song = null;
    pointed = null;
  }
  async function showLike(point: number) {
    await explorer!.setLike(point);
    look(untrack(() => explorer!.lit), true);
  }
  function toggleRanking() {
    if (!explorer) return;
    story?.close();
    explorer.song = null;
    explorer.ranking = explorer.ranking ? null : 'phrases';
  }

  function key(e: KeyboardEvent) {
    if (!explorer || about || e.metaKey || e.ctrlKey || e.altKey) return;
    const target = e.target as HTMLElement;
    if (target.closest('input, [role="slider"]')) return;
    if (e.key === 'Escape') {
      if (storyOn) story!.close();
      else if (explorer.song !== null) closeSong();
      else if (explorer.ranking) explorer.ranking = null;
      else explorer.clear();
    } else if (storyOn && e.key === 'ArrowRight') story!.go(story!.index! + 1);
    else if (storyOn && e.key === 'ArrowLeft' && story!.index! > 0) story!.go(story!.index! - 1);
    else if (e.key === ' ' && !target.closest('button, a')) {
      e.preventDefault();
      era!.toggle();
    }
  }
</script>

<svelte:window onkeydown={key} bind:innerWidth={width} bind:innerHeight={height} />

<main class={{ phone, side }}>
  <div class="canvas" bind:this={canvas}></div>
  {#if data && explorer && camera}
    <Labels {data} {camera} {width} {height} {years} {lit} textOf={explorer.texts ? explorer.textOf : null} {covered} />

    <header class="panel" bind:clientHeight={topHeight}>
      <div class="title">
        <h1>Pop Music Lyric Map</h1>
        {#if !phone}<p>{data.meta.lines.toLocaleString('en-US')} lines from {data.meta.songs.toLocaleString('en-US')} Top 20 hits since {data.meta.minYear}, placed by meaning.</p>{/if}
      </div>
      <nav>
        <button aria-pressed={storyOn} disabled={!story} onclick={() => (storyOn ? story!.close() : story!.go(0))}>Story</button>
        <button aria-pressed={explorer.ranking !== null} onclick={toggleRanking}>Rankings</button>
        <button onclick={() => (about = true)}>About</button>
      </nav>
      {#if !storyOn}
        <Search {explorer} onsong={(s) => { openSong(s); look(pointsOfSong(explorer!.data, s)); }} onfilter={() => { era!.stop(); look(explorer!.lit); }} />
      {/if}
    </header>

    <div class="zoom">
      <button aria-label="Zoom in" onclick={() => map!.zoomBy(1)}>+</button>
      <button aria-label="Zoom out" onclick={() => map!.zoomBy(-1)}>−</button>
      <button aria-label="Show the whole map" title="Show the whole map" onclick={() => look(null)}>⤢</button>
    </div>

    {#if hover && !(phone && side)}
      <div class="tooltip panel" style:left="{Math.min(hover.x + 14, width - 300)}px" style:top="{hover.y + (hover.y > height - 190 ? -96 : 16)}px">
        <p>“{explorer.textOf(hover.point)}”</p>
        <p class="by">{data.songs.title[hoverSong]}, {data.songs.credit[hoverSong]}, {data.songs.debut[hoverSong].slice(0, 4)}</p>
        <p class="by">{data.count[hover.point] ? `${data.count[hover.point]} other ${data.count[hover.point] === 1 ? 'hit has' : 'hits have'} a line like it` : 'No other hit has a line like it'}</p>
      </div>
    {/if}

    {#if side}
      <div class={['sidebar', { story: storyOn }]}>
        {#if storyOn}
          <Story {explorer} steps={story!.steps} index={story!.index!} ongo={(i) => story!.go(i)} onclose={() => { story!.close(); look(null); }} onsong={(s) => openSong(s)} />
        {:else if explorer.song !== null}
          {#key explorer.song}
            <SongPanel
              {explorer}
              song={explorer.song}
              line={pickedLine}
              onclose={closeSong}
              onsong={openSong}
              onartist={(a) => { explorer!.toggleArtist(a); look(explorer!.lit); }}
              onlike={showLike}
              onhover={(p) => (pointed = p)}
            />
          {/key}
        {:else if explorer.ranking}
          <Rankings {explorer} tab={explorer.ranking} onclose={() => (explorer!.ranking = null)} onsong={(s) => { openSong(s); look(pointsOfSong(explorer!.data, s)); }} onlike={showLike} />
        {/if}
      </div>
    {/if}

    <footer bind:clientHeight={bottomHeight}>
      {#if !phone}<Legend />{/if}
      <div class="time">
        <button class="play" aria-label={era!.running ? 'Pause' : 'Play through the years'} onclick={() => era!.toggle()}>{era!.running ? '❚❚' : '▶'}</button>
        <span class="era">{Math.floor(explorer.start)}–{Math.ceil(explorer.end) - 1}</span>
        <Timeline minYear={data.meta.minYear} maxYear={data.meta.maxYear + 1} hist={linesPerYear} bind:start={explorer.start} bind:end={explorer.end} ontouch={() => era!.stop()} />
      </div>
    </footer>
    {#if about}<About meta={data.meta} onclose={() => (about = false)} />{/if}
  {:else if !failed}
    <p class="status">Loading the map…</p>
  {/if}
  {#if failed}
    <p class="status" role="alert">The map could not be loaded. Check your connection and reload the page.</p>
  {/if}
</main>

<style>
  main {
    position: relative;
    height: 100%;
    --side: 400px;
  }
  .canvas {
    position: absolute;
    inset: 0;
  }
  header {
    position: absolute;
    z-index: 3;
    top: 14px;
    left: 14px;
    width: 330px;
    padding: 12px 14px;
  }
  h1 {
    margin: 0;
    font: 400 22px/1.2 var(--serif);
  }
  .title p {
    margin: 4px 0 0;
    font-size: 13px;
    color: var(--dim);
  }
  nav {
    display: flex;
    gap: 6px;
    margin: 10px 0;
    font-size: 14px;
  }
  .zoom {
    position: absolute;
    left: 14px;
    bottom: 170px;
    display: grid;
    gap: 4px;
  }
  .zoom button {
    width: 32px;
    height: 32px;
    padding: 0;
    background: var(--panel);
  }
  .sidebar {
    position: absolute;
    z-index: 2;
    top: 14px;
    right: 14px;
    bottom: 122px;
    width: var(--side);
  }
  .tooltip {
    position: absolute;
    z-index: 4;
    max-width: 290px;
    padding: 8px 10px;
    pointer-events: none;
  }
  .tooltip p {
    margin: 0;
    font-size: 14px;
    line-height: 1.35;
  }
  .tooltip .by {
    margin-top: 3px;
    font-size: 12.5px;
    color: var(--dim);
  }
  footer {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    padding: 0 14px 8px;
    background: linear-gradient(transparent, rgba(8, 10, 20, 0.92) 45%);
    pointer-events: none;
  }
  .time {
    display: flex;
    align-items: center;
    gap: 10px;
    pointer-events: auto;
  }
  .play {
    flex: 0 0 38px;
    height: 34px;
    padding: 0;
  }
  .era {
    flex: 0 0 84px;
    font-size: 14px;
    font-variant-numeric: tabular-nums;
  }
  .status {
    position: absolute;
    top: 45%;
    width: 100%;
    text-align: center;
    color: var(--dim);
  }
  .phone header {
    top: 8px;
    left: 8px;
    right: 8px;
    width: auto;
    padding: 8px 10px;
  }
  .phone h1 {
    font-size: 18px;
  }
  .phone nav {
    margin: 6px 0 8px;
  }
  .phone .zoom {
    display: none;
  }
  .phone .sidebar {
    top: auto;
    left: 0;
    right: 0;
    bottom: 0;
    width: auto;
    height: 52%;
    z-index: 4;
  }
  .phone .sidebar.story {
    height: auto;
    max-height: 56%;
    display: flex;
  }
  .phone .sidebar :global(.panel) {
    border-radius: 14px 14px 0 0;
    background: #10142a;
    width: 100%;
  }
  .phone.side footer {
    display: none;
  }
  .phone .era {
    flex-basis: 78px;
    font-size: 13px;
  }
  .phone .play {
    height: 42px;
  }
</style>
