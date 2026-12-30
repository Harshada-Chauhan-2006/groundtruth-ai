"""Business logic shared by the API and the command-line scripts."""
from functools import lru_cache
from pathlib import Path

from backend import config
from backend.database import db
from backend.services import storage
from backend.services.document_processor import process_document
from backend.services.embedding_service import Embedder, Reranker
from backend.services.retrieval_service import Index, load_documents


@lru_cache
def get_embedder(name: str = config.EMBED_MODEL):
    return Embedder(name)


@lru_cache
def get_reranker():
    return Reranker(config.RERANK_MODEL)


def build_index(size=config.CHUNK_SIZE, overlap=config.CHUNK_OVERLAP,
                documents=None) -> Index:
    if documents is None:
        documents = load_documents(config.PROCESSED_DIR)
    return Index(documents, get_embedder(), size, overlap, config.VECTOR_DIR,
                 get_reranker())


def add_document(path: Path):
    document = process_document(path, config.UPLOAD_DIR, config.PROCESSED_DIR)
    db.save_document(document)
    storage.backup(config.UPLOAD_DIR / f"{document.document_id}.pdf")
    return document


def delete_document(document_id: str) -> bool:
    if document_id not in {d["id"] for d in db.list_documents()}:
        return False
    storage.remove(f"{document_id}.pdf")
    (config.UPLOAD_DIR / f"{document_id}.pdf").unlink(missing_ok=True)
    (config.PROCESSED_DIR / f"{document_id}.json").unlink(missing_ok=True)
    db.delete_document(document_id)
    return True
