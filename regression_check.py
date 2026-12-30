"""Fail if Recall@10 falls more than 0.01 below the saved baseline.
Uses the PDFs in evaluation/datasets/corpus so that CI can repeat it.
Run with --update-baseline to accept the current score."""
import json
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

from backend import config
from backend.services import app_service
from backend.services.document_processor import process_document
from evaluation.dataset_manager import load
from evaluation.evaluator import evaluate

BASELINE = Path("evaluation/datasets/baseline.json")
CORPUS = Path("evaluation/datasets/corpus")
TOLERANCE = 0.01


def is_regression(current: float, baseline: float) -> bool:
    return baseline - current > TOLERANCE + 1e-9


def main() -> None:
    examples = load(config.GOLDEN_PATH)
    if not examples:
        print("WARNING: GATE NOT ACTIVE - there is no golden dataset yet")
        return
    with tempfile.TemporaryDirectory() as folder:
        documents = [asdict(process_document(p, Path(folder) / "u", Path(folder) / "p"))
                     for p in sorted(CORPUS.glob("*.pdf"))]
        index = app_service.build_index(documents=documents)
        recall = evaluate(index, examples, 10)["recall"]
    if "--update-baseline" in sys.argv:
        BASELINE.write_text(json.dumps({"recall_at_10": recall}), encoding="utf-8")
        print("Baseline saved:", recall)
        return
    if not BASELINE.exists():
        sys.exit("FAIL: no baseline. Run: python regression_check.py --update-baseline")
    old = json.loads(BASELINE.read_text(encoding="utf-8"))["recall_at_10"]
    print(f"Recall@10 now {recall}, baseline {old}")
    if is_regression(recall, old):
        sys.exit("FAIL: retrieval regression")
    print("PASS")


if __name__ == "__main__":
    main()
