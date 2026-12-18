"""Embed catalog chunks and search them by cosine similarity with FAISS."""

from __future__ import annotations

import re
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

import faiss
import numpy as np

from studio_concierge.catalog import Chunk


class Embedder(Protocol):
    name: str
    # Cosine scores are on a different scale for each embedder, so each one has its own cut-off.
    min_score: float

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        """Return a float32 array of shape (len(texts), dim)."""
        ...


class MiniLMEmbedder:
    """all-MiniLM-L6-v2 sentence embeddings (downloaded from Hugging Face on first use)."""

    name = "minilm"
    min_score = 0.30

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        # Imported here because it pulls in torch, which is slow to import.
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.asarray(self._model.encode(list(texts), convert_to_numpy=True), np.float32)


_STOPWORD_TEXT = """
a an and are as at be by can do does for from how i in is it its me my of on or our
the their this to we what when where which who will with you your
"""
_STOPWORDS = frozenset(_STOPWORD_TEXT.split())


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    # Crude plural folding so "timelines" matches "timeline"; applied to queries and chunks alike.
    return [t[:-1] if len(t) > 3 and t.endswith("s") else t for t in tokens if t not in _STOPWORDS]


class HashingEmbedder:
    """Bag of words hashed into fixed buckets. No download, so tests and CI can run offline.

    It only matches words that appear in both the question and the chunk, so it is much
    weaker than MiniLM on paraphrased questions.
    """

    name = "hashing"
    min_score = 0.15

    def __init__(self, dim: int = 2048) -> None:
        self.dim = dim

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row, text in enumerate(texts):
            for token in tokenize(text):
                # crc32 rather than hash(): Python salts str hashes per process.
                out[row, zlib.crc32(token.encode()) % self.dim] += 1.0
        return out


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


class CatalogRetriever:
    """Exact nearest-neighbour search over the catalog chunks."""

    def __init__(self, chunks: Sequence[Chunk], embedder: Embedder) -> None:
        if not chunks:
            raise ValueError("Cannot build a retriever with no chunks")
        self.chunks = list(chunks)
        self.embedder = embedder
        vectors = self._normalise(embedder.encode([c.embedding_text() for c in self.chunks]))
        # Inner product on unit vectors is cosine similarity. Flat = brute force, which is
        # exact and plenty fast for a few dozen chunks.
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)

    @staticmethod
    def _normalise(vectors: np.ndarray) -> np.ndarray:
        vectors = np.ascontiguousarray(vectors, dtype=np.float32)
        faiss.normalize_L2(vectors)
        return vectors

    def search(self, query: str, top_k: int = 2, min_score: float | None = None) -> list[Hit]:
        """Return up to `top_k` chunks scoring at least `min_score`, best first."""
        if not query.strip():
            return []
        threshold = self.embedder.min_score if min_score is None else min_score
        k = min(top_k, len(self.chunks))
        scores, ids = self.index.search(self._normalise(self.embedder.encode([query])), k)
        return [
            Hit(self.chunks[i], round(float(s), 3))
            for s, i in zip(scores[0], ids[0], strict=True)
            if i != -1 and s >= threshold
        ]


def make_embedder(name: str) -> Embedder:
    if name == "minilm":
        return MiniLMEmbedder()
    if name == "hashing":
        return HashingEmbedder()
    raise ValueError(f"Unknown embedder {name!r}; use 'minilm' or 'hashing'")
