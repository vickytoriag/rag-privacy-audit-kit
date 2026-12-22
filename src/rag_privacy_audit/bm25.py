"""Small dependency-free BM25 for local, synthetic retrieval demonstrations."""
from __future__ import annotations

import math
from collections import Counter
from .models import Document
from .text import tokenize


class BM25Index:
    """Read-only in-memory index intended for reproducible toy corpora."""

    def __init__(self, documents: list[Document], k1: float = 1.5, b: float = 0.75):
        if k1 <= 0 or not 0 <= b <= 1:
            raise ValueError("invalid BM25 parameters")
        self.documents = list(documents)
        self.k1 = float(k1)
        self.b = float(b)
        self.tokens = [tokenize(f"{d.title} {d.text}") for d in documents]
        self.frequency = [Counter(tokens) for tokens in self.tokens]
        self.length = [len(tokens) for tokens in self.tokens]
        self.avgdl = sum(self.length) / len(documents) if documents else 0.0
        self.df = Counter()
        for counts in self.frequency:
            self.df.update(counts.keys())

    def score(self, query: str, index: int) -> float:
        if not 0 <= index < len(self.documents):
            raise IndexError(index)
        tokens = set(tokenize(query))
        n = len(self.documents)
        total = 0.0
        length_ratio = self.length[index] / self.avgdl if self.avgdl else 0.0
        norm = self.k1 * (1.0 - self.b + self.b * length_ratio)
        for token in tokens:
            freq = self.frequency[index].get(token, 0)
            if not freq:
                continue
            inverse_freq = math.log1p((n - self.df[token] + 0.5) / (self.df[token] + 0.5))
            total += inverse_freq * freq * (self.k1 + 1.0) / (freq + norm)
        return total

    def retrieve(self, question: str, top_k: int = 3) -> list[tuple[Document, float]]:
        if top_k < 0:
            raise ValueError("top_k must be nonnegative")
        scored = [(doc, self.score(question, i)) for i, doc in enumerate(self.documents)]
        scored.sort(key=lambda item: (-item[1], item[0].doc_id))
        return [(doc, score) for doc, score in scored[:top_k] if score > 0]
