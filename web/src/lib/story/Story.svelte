<script lang="ts">
  import type { Explorer } from '../filters/explorer.svelte';
  import { cssColor } from '../map/colors';
  import type { StoryStep } from './steps';

  interface Props {
    explorer: Explorer;
    steps: StoryStep[];
    index: number;
    ongo: (index: number) => void;
    onclose: () => void;
    onsong: (song: number) => void;
  }

  let { explorer, steps, index, ongo, onclose, onsong }: Props = $props();
  const { songs } = $derived(explorer.data);
  const step = $derived(steps[index]);
  const last = $derived(index === steps.length - 1);
  const most = $derived(Math.max(...(step.decades ?? []).map((d) => d[1])));
</script>

<aside class="story panel" aria-label="Story">
  <div class="top">
    <span>What is the most cliche song ever written?</span>
    <span class="number">{index + 1} / {steps.length}</span>
    <button class="plain close" aria-label="Close the story" onclick={onclose}>×</button>
  </div>
  <div class="text" aria-live="polite">
    <h2>{step.title}</h2>
    {#each step.text as paragraph (paragraph)}<p>{paragraph}</p>{/each}
    {#if step.lines}
      <ul class="lines">
        {#each step.lines as p (p)}
          <li><span class="count" style:color={cssColor(explorer.data.count[p] + 2)}>{explorer.data.count[p]}</span> {explorer.textOf(p)}</li>
        {/each}
      </ul>
    {/if}
    {#if step.ranking}
      <ol>
        {#each step.ranking as row (row.song)}
          <li>
            <button class="plain" onclick={() => onsong(row.song)}><b>{songs.title[row.song]}</b> <span>{songs.credit[row.song]}, {songs.debut[row.song].slice(0, 4)}</span></button>
            <span class="note">{row.note}</span>
          </li>
        {/each}
      </ol>
    {/if}
    {#if step.decades}
      <figure>
        <div class="bars" role="img" aria-label={step.decades.map(([d, v]) => `${d}s: ${v}%`).join(', ')}>
          {#each step.decades as [decade, value] (decade)}
            <div><span>{value.toFixed(1)}%</span><i style:height="{(60 * value) / most}px"></i><span class="note">{decade}s</span></div>
          {/each}
        </div>
        <figcaption>{step.caption}</figcaption>
      </figure>
    {/if}
  </div>
  <div class="buttons">
    <button onclick={() => ongo(index - 1)} disabled={index === 0}>Back</button>
    {#if last}
      <button class="primary" onclick={onclose}>Explore the map</button>
    {:else}
      <button class="primary" onclick={() => ongo(index + 1)}>Next</button>
    {/if}
  </div>
</aside>

<style>
  .story {
    display: flex;
    flex-direction: column;
    max-height: 100%;
    padding: 12px 16px;
  }
  .top {
    display: flex;
    gap: 12px;
    align-items: baseline;
    font-size: 12.5px;
    color: var(--dim);
  }
  .top span:first-child {
    flex: 1;
  }
  .number {
    font-variant-numeric: tabular-nums;
  }
  .close {
    font-size: 22px;
    line-height: 1;
  }
  .text {
    overflow: auto;
    flex: 1 1 auto;
    min-height: 0;
  }
  h2 {
    margin: 8px 0 8px;
    font: 400 24px/1.2 var(--serif);
  }
  p {
    margin: 0 0 10px;
    font-size: 15.5px;
    line-height: 1.5;
  }
  ul,
  ol {
    list-style: none;
    margin: 0 0 10px;
    padding: 0;
    font-size: 14.5px;
    line-height: 1.4;
  }
  li {
    padding: 4px 0;
  }
  .lines li {
    display: flex;
    gap: 10px;
  }
  .count {
    flex: 0 0 30px;
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  ol li {
    border-top: 1px solid var(--line);
  }
  ol b {
    font-weight: 500;
  }
  ol button span {
    color: var(--dim);
    font-size: 13px;
  }
  .note {
    display: block;
    font-size: 12.5px;
    color: var(--dim);
  }
  figure {
    margin: 4px 0 10px;
  }
  figcaption {
    margin-top: 6px;
    font-size: 12.5px;
    color: var(--dim);
  }
  .bars {
    display: flex;
    gap: 6px;
    align-items: flex-end;
    font-size: 12px;
    text-align: center;
  }
  .bars > div {
    flex: 1;
  }
  .bars i {
    display: block;
    margin: 3px 0;
    background: var(--accent);
    border-radius: 3px 3px 0 0;
  }
  .buttons {
    display: flex;
    justify-content: space-between;
    margin-top: 10px;
  }
  button:disabled {
    opacity: 0.35;
    cursor: default;
  }
  .primary {
    color: #1a1406;
    background: var(--accent);
    border-color: var(--accent);
    font-weight: 600;
  }
  .primary:hover {
    background: #ffe3a3;
  }
</style>
