import time
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend import config
from backend.database import db
from backend.services import app_service
from backend.services.rag_service import LLMUnavailable, answer_question, ask_ollama

router = APIRouter(tags=["query"])


class Query(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    top_k: int = Field(5, ge=1, le=50)
    mode: Literal["dense", "hybrid"] = "dense"
    rerank: bool = False
    document_id: str | None = None
    min_score: float | None = Field(None, ge=-1, le=1)


def _search(q: Query):
    return app_service.build_index().search(
        q.question, q.top_k, q.mode, q.rerank, q.document_id, q.min_score)


@router.post("/retrieve")
def retrieve(q: Query):
    started = time.perf_counter()
    passages = _search(q)
    seconds = time.perf_counter() - started
    db.log_query(seconds)
    return {"passages": passages, "seconds": round(seconds, 3)}


@router.post("/ask")
def ask(q: Query):
    started = time.perf_counter()
    passages = _search(q)
    try:
        result = answer_question(
            q.question, passages,
            lambda p: ask_ollama(p, config.OLLAMA_URL, config.OLLAMA_MODEL))
    except LLMUnavailable as error:
        raise HTTPException(503, str(error)) from error
    db.log_query(time.perf_counter() - started)
    return {**result, "passages": passages}
