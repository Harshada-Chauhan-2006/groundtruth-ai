"""Golden dataset: a JSON list. Only examples you verified yourself are scored."""
import json
from pathlib import Path

REQUIRED = ("question", "category", "expected_answer", "relevant", "verified")


def validate(example: dict) -> None:
    missing = [key for key in REQUIRED if key not in example]
    if missing:
        raise ValueError(f"Missing fields: {missing}")
    if not isinstance(example["verified"], bool):
        raise ValueError("verified must be true or false")
    if not example["relevant"] or not all(
            r.get("document") and r.get("page") and r.get("text", "").strip()
            for r in example["relevant"]):
        raise ValueError("Each relevant item needs document, page and text")


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    examples = json.loads(path.read_text(encoding="utf-8"))
    for example in examples:
        validate(example)
    return examples


def add(path: Path, example: dict) -> None:
    validate(example)
    examples = load(path) + [example]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(examples, indent=2, ensure_ascii=False), encoding="utf-8")
