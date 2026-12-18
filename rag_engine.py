import os
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

CATALOG_PATH = os.path.join("data", "duende_catalog.md")
MODEL_NAME = "all-MiniLM-L6-v2"


class DuendeRAGEngine:
    def __init__(self, catalog_path: str = CATALOG_PATH):
        self.catalog_path = catalog_path
        self.model = SentenceTransformer(MODEL_NAME)
        self.chunks = []
        self.index = None
        self._load_and_index()

    def _chunk_markdown(self, text: str):
        raw_sections = text.split("## ")
        chunks = []
        for section in raw_sections:
            section = section.strip()
            if not section:
                continue
            lines = section.split("\n", 1)
            title = lines[0].strip()
            body = lines[1].strip() if len(lines) > 1 else ""
            if body:
                chunks.append({"title": title, "content": body})
        return chunks

    def _load_and_index(self):
        with open(self.catalog_path, "r", encoding="utf-8") as f:
            raw_text = f.read()

        self.chunks = self._chunk_markdown(raw_text)
        texts = [f"{c['title']}. {c['content']}" for c in self.chunks]

        embeddings = self.model.encode(texts, convert_to_numpy=True).astype("float32")
        faiss.normalize_L2(embeddings)

        dim = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(embeddings)

    def search(self, query: str, top_k: int = 2, min_score: float = 0.25):
        q_vec = self.model.encode([query], convert_to_numpy=True).astype("float32")
        faiss.normalize_L2(q_vec)

        scores, indices = self.index.search(q_vec, top_k)
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx != -1 and float(score) >= min_score:
                item = self.chunks[idx].copy()
                item["score"] = round(float(score), 3)
                results.append(item)
        return results