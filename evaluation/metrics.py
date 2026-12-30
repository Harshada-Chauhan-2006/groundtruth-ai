"""Retrieval metrics. `hits` has one entry per result, best first:
1 if it finds a correct passage not found higher up, otherwise 0."""
import math


def recall_at_k(hits: list[int], total_relevant: int, k: int) -> float:
    return sum(hits[:k]) / total_relevant if total_relevant else 0.0


def reciprocal_rank(hits: list[int]) -> float:
    return next((1 / rank for rank, hit in enumerate(hits, 1) if hit), 0.0)


def ndcg_at_k(hits: list[int], total_relevant: int, k: int) -> float:
    dcg = sum(hit / math.log2(rank + 1) for rank, hit in enumerate(hits[:k], 1))
    ideal = sum(1 / math.log2(rank + 1)
                for rank in range(1, min(total_relevant, k) + 1))
    return dcg / ideal if ideal else 0.0
