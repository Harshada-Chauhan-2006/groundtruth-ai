"""Run every verified question and average the retrieval metrics."""
import time

from evaluation.metrics import ndcg_at_k, recall_at_k, reciprocal_rank


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def find_hits(results: list[dict], relevant: list[dict]) -> list[int]:
    """Match on document, page and text span, so labels survive re-chunking."""
    found, hits = set(), []
    for result in results:
        new = {
            i for i, gold in enumerate(relevant)
            if i not in found and result["document"] == gold["document"]
            and result["page"] == gold["page"]
            and _norm(gold["text"]) in _norm(result["text"])
        }
        hit = 1 if new else 0
        if new:
            found.add(min(new))
        hits.append(hit)
    return hits


def evaluate(index, examples: list[dict], k=10, mode="dense", rerank=False) -> dict:
    verified = [e for e in examples if e["verified"]]
    if not verified:
        raise ValueError("No verified examples in the dataset")
    rows, started = [], time.perf_counter()
    for example in verified:
        results = index.search(example["question"], k, mode, rerank)
        hits, total = find_hits(results, example["relevant"]), len(example["relevant"])
        rows.append({
            "question": example["question"], "category": example["category"],
            "recall": recall_at_k(hits, total, k), "mrr": reciprocal_rank(hits),
            "ndcg": ndcg_at_k(hits, total, k),
        })

    def average(group):
        return {m: round(sum(r[m] for r in group) / len(group), 4)
                for m in ("recall", "mrr", "ndcg")}

    failures = sorted((r for r in rows if r["recall"] < 1),
                      key=lambda r: (r["recall"], r["mrr"]))[:5]
    return {
        **average(rows), "k": k, "questions": len(rows),
        "seconds": round(time.perf_counter() - started, 3),
        "categories": {c: average([r for r in rows if r["category"] == c])
                       for c in sorted({r["category"] for r in rows})},
        "failures": failures,
    }
