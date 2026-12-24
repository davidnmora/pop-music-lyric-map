import { findPhrase, plain } from './phrase';

let keys: string[] = [];

self.onmessage = ({ data }: MessageEvent<{ texts: string[] } | { id: number; query: string }>) => {
  if ('texts' in data) {
    // Ad-libs in brackets stay searchable: what is shown can be found.
    keys = data.texts.map((text) => ' ' + plain(text));
    return;
  }
  const found = findPhrase(keys, data.query);
  self.postMessage({ id: data.id, found }, { transfer: [found.buffer] });
};
