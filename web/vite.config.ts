import { readFileSync } from 'node:fs';
import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

/** Fill the totals in the page's description from the site's own data. */
const totals = {
  name: 'totals',
  transformIndexHtml(html: string) {
    const meta = JSON.parse(readFileSync(new URL('./public/data/meta.json', import.meta.url), 'utf8'));
    return html.replace('%LINES%', meta.lines.toLocaleString('en-US')).replace('%SONGS%', meta.songs.toLocaleString('en-US'));
  },
};

export default defineConfig({ base: './', plugins: [svelte(), totals] });
