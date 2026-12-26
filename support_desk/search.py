"""BM25 over the chunks, optionally mixed with embedding similarity."""
import math
from collections import Counter
from dataclasses import dataclass

from . import ollama
from .text import tokens


@dataclass
class Hit:
    chunk: object
    score: float        # ranking score
    coverage: float     # share of the question's informative words found in the chunk
    similarity: float   # cosine similarity, 0 when embeddings are off


def cosine(a, b):
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return sum(x * y for x, y in zip(a, b)) / norm if norm else 0.0


class Index:
    def __init__(self, chunks, settings):
        self.chunks, self.settings = chunks, settings
        texts = [f"{c.title}. {c.text}" if settings.normalize else c.text for c in chunks]
        self.counts = [Counter(tokens(t, settings.normalize)) for t in texts]
        self.avg_len = sum(sum(c.values()) for c in self.counts) / len(chunks)
        self.df = Counter(word for c in self.counts for word in c)
        self.vectors = None
        if settings.retrieval == "hybrid":
            self.vectors = ollama.embed(settings.ollama_url, settings.embed_model,
                                        [f"search_document: {t}" for t in texts])

    def idf(self, word):
        n, df = len(self.chunks), self.df.get(word, 0)
        return math.log(1 + (n - df + 0.5) / (df + 0.5))

    def bm25(self, words, i):
        counts, k1, b = self.counts[i], 1.5, 0.75
        length = sum(counts.values())
        return sum(self.idf(w) * counts[w] * (k1 + 1) /
                   (counts[w] + k1 * (1 - b + b * length / self.avg_len)) for w in words if w in counts)

    def search(self, question, limit=3):
        words = set(tokens(question, self.settings.normalize))
        total = sum(self.idf(w) for w in words) or 1.0
        lexical = [self.bm25(words, i) for i in range(len(self.chunks))]
        similar = [0.0] * len(self.chunks)
        if self.vectors:
            query = ollama.embed(self.settings.ollama_url, self.settings.embed_model,
                                 [f"search_query: {question}"])[0]
            similar = [cosine(query, v) for v in self.vectors]
        top = max(lexical) or 1.0
        hits = []
        for i, chunk in enumerate(self.chunks):
            coverage = sum(self.idf(w) for w in words if w in self.counts[i]) / total
            score = lexical[i] / top + 2 * similar[i] if self.vectors else lexical[i]
            hits.append(Hit(chunk, score, coverage, similar[i]))
        hits.sort(key=lambda h: -h.score)
        return hits[:limit]
