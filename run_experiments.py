"""Compare configurations on the golden set and write docs/results.md."""
from backend import config
from backend.database import db
from backend.services import app_service
from evaluation.dataset_manager import load
from evaluation.evaluator import evaluate

CONFIGS = [
    {"chunk_size": 800, "overlap": 150, "mode": "dense", "rerank": False},
    {"chunk_size": 400, "overlap": 80, "mode": "dense", "rerank": False},
    {"chunk_size": 800, "overlap": 150, "mode": "hybrid", "rerank": False},
    {"chunk_size": 800, "overlap": 150, "mode": "hybrid", "rerank": True},
]


def main() -> None:
    examples = load(config.GOLDEN_PATH)
    lines = ["| Size | Mode | Rerank | Recall@10 | MRR | nDCG | Seconds |",
             "|---|---|---|---|---|---|---|"]
    for c in CONFIGS:
        index = app_service.build_index(c["chunk_size"], c["overlap"])
        r = evaluate(index, examples, 10, c["mode"], c["rerank"])
        db.save_run({**c, "k": 10}, r)
        lines.append(f"| {c['chunk_size']} | {c['mode']} | {c['rerank']} | "
                     f"{r['recall']} | {r['mrr']} | {r['ndcg']} | {r['seconds']} |")
        print(lines[-1])
        for failure in r["failures"]:
            print("   failed:", failure["question"])
    with open("docs/results.md", "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
