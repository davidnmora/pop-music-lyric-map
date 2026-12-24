<script lang="ts">
  import { LEGEND } from './colors';
</script>

<div class="legend">
  <span>Other hits with a similar line</span>
  <div class="bar" style:background="linear-gradient(to right, {LEGEND.map((s) => s.color).join(', ')})"></div>
  <div class="ends">
    {#each LEGEND as stop, i (stop.count)}<span>{stop.count}{i === LEGEND.length - 1 ? '+' : ''}</span>{/each}
  </div>
</div>

<style>
  .legend {
    width: 190px;
    font-size: 12px;
    color: var(--dim);
    pointer-events: none;
    text-shadow: 0 0 4px var(--bg);
  }
  .bar {
    height: 6px;
    margin: 4px 0 2px;
    border-radius: 3px;
  }
  .ends {
    display: flex;
    justify-content: space-between;
    font-variant-numeric: tabular-nums;
  }
</style>
