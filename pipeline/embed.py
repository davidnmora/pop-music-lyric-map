"""Turn every distinct wording into a vector with both models, on this machine. Cached: only new ones are embedded.

    python -m pipeline.embed

What is embedded is the match_key: the words without case, punctuation or ad-libs. So the same words always count as the
same, and on the judged pairs this told similar lines from others better than the text as written (see PLAN.md).
"""
import sys

import numpy as np
import pandas as pd

from pipeline import config


def paths(model):
    return config.WORK / f"embedding-{model}.npy", config.WORK / f"embedding-{model}.parquet"


def encode(model, texts):
    import torch
    from sentence_transformers import SentenceTransformer

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    encoder = SentenceTransformer(config.MODELS[model], device=device)
    encoder.max_seq_length = config.EMBED_MAX_TOKENS
    # Shortest first keeps the padding, and so the time, down.
    order = np.argsort([len(t) for t in texts], kind="stable")
    vectors = encoder.encode([texts[i] for i in order], prompt_name=config.PROMPTS[model], batch_size=256, normalize_embeddings=True, show_progress_bar=False)
    out = np.empty_like(vectors, dtype=np.float16)
    out[order] = vectors
    return out


def update(model, texts):
    """Embed the texts not in the cache yet, and drop those no longer used."""
    vector_path, text_path = paths(model)
    old = pd.read_parquet(text_path)["text"] if text_path.exists() else pd.Series([], dtype=str)
    known = pd.Series(np.arange(len(old)), index=old.to_numpy())
    where = known.reindex(texts).to_numpy()
    new = np.isnan(where)
    if not new.any() and len(old) == len(texts):
        return 0
    old_vectors = np.load(vector_path) if len(old) else None
    fresh = encode(model, [t for t, n in zip(texts, new) if n]) if new.any() else None
    width = (fresh if fresh is not None else old_vectors).shape[1]
    vectors = np.empty((len(texts), width), dtype=np.float16)
    if old_vectors is not None:
        vectors[~new] = old_vectors[where[~new].astype(int)]
    if fresh is not None:
        vectors[new] = fresh
    np.save(vector_path, vectors)
    pd.DataFrame({"text": texts}).to_parquet(text_path, index=False)
    return int(new.sum())


def load(model, texts):
    """The vectors for these texts, in this order."""
    vector_path, text_path = paths(model)
    cached = pd.read_parquet(text_path)["text"]
    where = pd.Series(np.arange(len(cached)), index=cached.to_numpy()).reindex(list(texts))
    if where.isna().any():
        sys.exit("Some lines have no embedding: run `make embed`.")
    return np.load(vector_path)[where.to_numpy().astype(int)]


def main():
    texts = sorted(pd.read_parquet(config.LINES_PARQUET)["match_key"].unique())
    for model in config.MODELS:
        print(f"{model}: {update(model, texts)} of {len(texts)} texts embedded, the rest cached")


if __name__ == "__main__":
    main()
