"""Search: dense (meaning), hybrid (meaning + keywords) and optional reranking."""
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

import faiss
import numpy as np

from backend.services.chunker import chunk_document


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def bm25_scores(query: str, docs: list[list[str]], k1=1.5, b=0.75) -> list[float]:
    """Keyword scoring: rare query words that appear often in a chunk score high."""
    n = len(docs)
    average = sum(map(len, docs)) / n or 1
    df = Counter(word for doc in docs for word in set(doc))
    scores = []
    for doc in docs:
        tf, score = Counter(doc), 0.0
        for word in set(tokenize(query)):
            if tf[word]:
                idf = math.log(1 + (n - df[word] + 0.5) / (df[word] + 0.5))
                norm = tf[word] + k1 * (1 - b + b * len(doc) / average)
                score += idf * tf[word] * (k1 + 1) / norm
        scores.append(score)
    return scores


def load_documents(processed_dir: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(processed_dir.glob("*.json"))]


class Index:
    def __init__(self, documents, embedder, size, overlap, cache_dir: Path, reranker=None):
        self.embedder, self.reranker = embedder, reranker
        self.chunks = [c for d in documents for c in chunk_document(d, size, overlap)]
        self.tokens = [tokenize(c["text"]) for c in self.chunks]
        self.faiss = None
        if not self.chunks:
            return
        texts = [c["text"] for c in self.chunks]
        key = hashlib.sha256(json.dumps([embedder.name, texts]).encode()).hexdigest()[:20]
        cache = cache_dir / f"{key}.npy"
        if cache.exists():
            vectors = np.load(cache)
        else:
            vectors = embedder.encode(texts)
            cache_dir.mkdir(parents=True, exist_ok=True)
            np.save(cache, vectors)
        self.faiss = faiss.IndexFlatIP(vectors.shape[1])
        self.faiss.add(vectors)

    def search(self, question, top_k=5, mode="dense", rerank=False,
               document_id=None, min_score=None) -> list[dict]:
        if mode not in ("dense", "hybrid"):
            raise ValueError("mode must be dense or hybrid")
        if not self.faiss or not question.strip() or top_k < 1:
            return []
        scores, ids = self.faiss.search(self.embedder.encode([question]), len(self.chunks))
        similarity = {int(i): float(s) for s, i in zip(scores[0], ids[0])}
        allowed = [
            i for i in similarity
            if (document_id is None or self.chunks[i]["document_id"] == document_id)
            and (min_score is None or similarity[i] >= min_score)
        ]
        ranked = sorted(allowed, key=lambda i: -similarity[i])
        final = {i: similarity[i] for i in ranked}
        if mode == "hybrid" and ranked:
            keyword = bm25_scores(question, self.tokens)
            by_keyword = sorted((i for i in allowed if keyword[i] > 0),
                                key=lambda i: -keyword[i])
            fused = Counter()  # Reciprocal Rank Fusion: combine the two rankings
            for ranking in (ranked, by_keyword):
                for position, i in enumerate(ranking, start=1):
                    fused[i] += 1 / (60 + position)
            ranked = sorted(fused, key=lambda i: -fused[i])
            final = dict(fused)
        if rerank and ranked:
            if self.reranker is None:
                raise ValueError("No reranker configured")
            head = ranked[: max(20, top_k)]
            new = self.reranker.scores(question, [self.chunks[i]["text"] for i in head])
            final = dict(zip(head, new))
            ranked = sorted(head, key=lambda i: -final[i])
        return [{**self.chunks[i], "score": round(final[i], 4)} for i in ranked[:top_k]]
