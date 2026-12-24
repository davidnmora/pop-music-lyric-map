/** Dark to bright with the number of other songs that share a line, on a log scale. */
const STOPS: [number, number, number][] = [
  [58, 72, 128],
  [98, 88, 176],
  [178, 92, 164],
  [240, 132, 98],
  [255, 214, 122],
];
/** Counts at which each stop is reached. */
const AT = [0, 3, 15, 70, 300];

export function countColor(count: number): [number, number, number] {
  const value = Math.log1p(count);
  let i = 0;
  while (i < AT.length - 2 && count >= AT[i + 1]) i++;
  const from = Math.log1p(AT[i]);
  const t = Math.min(1, (value - from) / (Math.log1p(AT[i + 1]) - from));
  return STOPS[i].map((c, k) => Math.round(c + (STOPS[i + 1][k] - c) * t)) as [number, number, number];
}

export const cssColor = (count: number) => `rgb(${countColor(count).join(' ')})`;
export const LEGEND = AT.map((count) => ({ count, color: cssColor(count) }));
