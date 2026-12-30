import pytest
from conftest import FakeEmbedder

from backend.services.chunker import split_text
from backend.services.rag_service import NOT_FOUND, answer_question
from backend.services.retrieval_service import Index
from evaluation.evaluator import evaluate, find_hits
from evaluation.metrics import ndcg_at_k, recall_at_k, reciprocal_rank
from regression_check import is_regression

DOC = {"document_id": "d1", "name": "a.pdf", "uploaded_at": "now", "pages": [
    {"page_number": 1, "text": "cats drink milk"},
    {"page_number": 2, "text": "rockets burn fuel"}]}


def test_metrics():
    assert recall_at_k([0, 1, 0], 2, 3) == 0.5
    assert reciprocal_rank([0, 1]) == 0.5
    assert ndcg_at_k([1], 1, 1) == 1
    assert ndcg_at_k([0, 1], 1, 2) == pytest.approx(0.6309, abs=1e-4)


def test_chunks_overlap_and_bad_settings():
    chunks = split_text("abcdefghij", 4, 2)
    assert chunks == ["abcd", "cdef", "efgh", "ghij"]
    with pytest.raises(ValueError):
        split_text("x", 4, 4)


@pytest.mark.parametrize("mode", ["dense", "hybrid"])
def test_search_and_evaluate(tmp_path, mode):
    index = Index([DOC], FakeEmbedder(), 800, 100, tmp_path)
    assert index.search("rockets fuel", 1, mode)[0]["page"] == 2
    gold = [{"document": "a.pdf", "page": 2, "text": "burn fuel"}]
    example = {"question": "rockets fuel", "category": "c", "verified": True,
               "relevant": gold}
    assert evaluate(index, [example], 1, mode)["recall"] == 1
    assert find_hits(index.search("cats", 1, mode), gold) == [0]


def test_empty_index_and_no_passages(tmp_path):
    assert Index([], FakeEmbedder(), 800, 100, tmp_path).search("x") == []
    assert answer_question("q", [], None)["answer"] == NOT_FOUND


def test_invented_citations_are_dropped():
    passages = [{"text": "t", "document": "a.pdf", "page": 3}]
    result = answer_question("q", passages, lambda p: "Yes [1] [9]")
    assert [c["number"] for c in result["citations"]] == [1]


def test_regression_gate():
    assert is_regression(0.80, 0.85)
    assert not is_regression(0.84, 0.85)
