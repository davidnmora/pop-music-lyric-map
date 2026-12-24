<script lang="ts">
  import { number, type Placing } from './ranks';

  interface Props {
    placing: Placing;
    /** How many songs are ranked. */
    of: number;
  }

  let { placing, of }: Props = $props();
  // Square-root scale: the top of the table is where places matter.
  const x = (rank: number) => 100 * Math.sqrt((rank - 1) / (of - 1));
</script>

<div class="range">
  <div class="places">Between {number(placing.low)} and {number(placing.high)}</div>
  <div class="track" aria-hidden="true">
    <span class="span" style:left="{x(placing.low)}%" style:width="{Math.max(1, x(placing.high) - x(placing.low))}%"></span>
    <span class="mark" style:left="{x(placing.rank)}%"></span>
  </div>
</div>

<style>
  .range {
    font-size: 13px;
  }
  .places {
    color: var(--dim);
    font-variant-numeric: tabular-nums;
  }
  .track {
    position: relative;
    height: 6px;
    margin: 5px 0 2px;
    border-radius: 3px;
    background: rgba(255, 255, 255, 0.08);
  }
  .span {
    position: absolute;
    top: 0;
    height: 6px;
    border-radius: 3px;
    background: rgba(255, 214, 122, 0.45);
  }
  .mark {
    position: absolute;
    top: -2px;
    width: 3px;
    height: 10px;
    margin-left: -1.5px;
    border-radius: 2px;
    background: var(--accent);
  }
</style>
