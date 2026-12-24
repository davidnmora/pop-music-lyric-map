<script lang="ts">
  import type { Meta } from '../data/types';
  import { number } from './ranks';

  let { meta, onclose }: { meta: Meta; onclose: () => void } = $props();
  let dialog: HTMLDialogElement;
  $effect(() => dialog.showModal());
</script>

<dialog bind:this={dialog} {onclose} onclick={(e) => e.target === dialog && dialog.close()} aria-labelledby="about-title">
  <div class="body">
    <button class="close plain" aria-label="Close" onclick={() => dialog.close()}>×</button>
    <h2 id="about-title">About this map</h2>
    <p>
      Each dot is one line of a song that reached the Billboard Top 20 between {meta.minYear} and {meta.maxYear}: {number(meta.lines)} lines from
      {number(meta.songs)} songs. Lines that mean similar things sit close together. A brighter dot is a line that more songs share.
    </p>
    <h3>When are two lines similar?</h3>
    <p>
      A language model turns each line into a list of numbers that stands for its meaning, and two lines are similar when their lists are close enough.
      The bar was set with {meta.judged.linePairs} pairs of lines that three AI readers judged without seeing the numbers; {meta.judged.precision}% of the pairs above it
      were judged similar. So some lines are joined that you would keep apart, and others are missed.
    </p>
    <h3>How a song is scored</h3>
    <p>
      For every line, count the other songs with a similar line. A song’s score is the average of its lines, with very large counts tamed by a logarithm. Lines that nearly repeat
      each other count once, and covers of the same song do not count at all.
    </p>
    <p>
      This favours short, plain lines. A second score that corrects for that was tried and dropped: {meta.judged.pairs} pairs of songs were compared blind by three AI readers, who agreed
      with the simple score on {meta.judged.common} and with the corrected one on {meta.judged.stock}.
    </p>
    <p>
      Only songs in English with at least 12 different lines are ranked, {number(meta.ranked)} in all. Records with two songs on them are left out.
    </p>
    <h3>How sure is it?</h3>
    <p>
      Not sure enough to name one winner. Each song was scored 400 times, with two different models and its lines redrawn at random. The site shows the range of places
      a song lands in nine times out of ten.
    </p>
    <h3>What the map cannot tell you</h3>
    <ul>
      <li>Directions and distances across the whole map mean little. Only close neighbours are reliable.</li>
      <li>Common is not the same as bad, and a line can be fresh in 1960 and tired by 1990.</li>
      <li>It covers hits, not all songs. Some lyrics could not be found, and transcriptions contain mistakes.</li>
    </ul>
    <p>
      Lyrics belong to their rights holders. The site shows single lines, never a song’s text in order. Code and method are on
      <a href="https://github.com/davidnmora/pop-music-lyric-map">GitHub</a>. See also the
      <a href="https://davidnmora.github.io/pop-music-collaboration-network/">Pop Music Collaboration Network</a>.
    </p>
  </div>
</dialog>

<style>
  dialog {
    max-width: 620px;
    width: calc(100% - 24px);
    max-height: 86vh;
    padding: 0;
    color: var(--ink);
    background: #10142a;
    border: 1px solid var(--line);
    border-radius: 12px;
  }
  dialog::backdrop {
    background: rgba(3, 4, 10, 0.6);
  }
  .body {
    position: relative;
    padding: 20px 24px;
    font-size: 15px;
    line-height: 1.55;
  }
  .close {
    position: absolute;
    top: 14px;
    right: 18px;
    font-size: 24px;
    line-height: 1;
  }
  h2 {
    margin: 0 30px 8px 0;
    font: 400 25px/1.2 var(--serif);
  }
  h3 {
    margin: 18px 0 4px;
    font-size: 15px;
  }
  p {
    margin: 0 0 10px;
  }
  ul {
    margin: 0 0 12px;
    padding-left: 20px;
  }
  a {
    color: var(--accent);
  }
</style>
