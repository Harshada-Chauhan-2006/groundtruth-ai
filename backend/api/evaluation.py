from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from backend import config
from backend.database import db
from backend.services import app_service
from evaluation import dataset_manager
from evaluation.evaluator import evaluate

router = APIRouter(tags=["evaluation"])


class Passage(BaseModel):
    document: str = Field(min_length=1)
    page: int = Field(ge=1)
    text: str = Field(min_length=3)


class Example(BaseModel):
    question: str = Field(min_length=3)
    category: str = Field(min_length=1)
    expected_answer: str
    relevant: list[Passage] = Field(min_length=1)
    verified: bool = False


class Settings(BaseModel):
    chunk_size: int = Field(800, ge=100, le=4000)
    overlap: int = Field(150, ge=0)
    k: int = Field(10, ge=1, le=50)
    mode: Literal["dense", "hybrid"] = "dense"
    rerank: bool = False

    @model_validator(mode="after")
    def check(self):
        if self.overlap >= self.chunk_size:
            raise ValueError("overlap must be smaller than chunk_size")
        return self


@router.get("/dataset")
def dataset():
    return dataset_manager.load(config.GOLDEN_PATH)


@router.post("/dataset", status_code=201)
def add_example(example: Example):
    dataset_manager.add(config.GOLDEN_PATH, example.model_dump())
    return example


@router.post("/runs", status_code=201)
def run(settings: Settings):
    try:
        index = app_service.build_index(settings.chunk_size, settings.overlap)
        results = evaluate(index, dataset_manager.load(config.GOLDEN_PATH),
                           settings.k, settings.mode, settings.rerank)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    db.save_run(settings.model_dump(), results)
    return results


@router.get("/runs")
def history():
    return db.list_runs()
