/** The words of a text without case or punctuation. */
export function plain(text: string): string {
  return text
    .toLowerCase()
    .replaceAll('’', "'")
    .replace(/[^\p{L}\p{M}\p{N}_' ]+/gu, ' ')
    .split(/\s+/)
    .filter(Boolean)
    .join(' ');
}

/** Texts holding the phrase, starting at a word; the last word may be unfinished. */
export function findPhrase(keys: string[], query: string): Uint32Array {
  const phrase = ' ' + plain(query);
  if (phrase.length < 3) return new Uint32Array();
  const found: number[] = [];
  for (let i = 0; i < keys.length; i++) if (keys[i].includes(phrase)) found.push(i);
  return Uint32Array.from(found);
}
