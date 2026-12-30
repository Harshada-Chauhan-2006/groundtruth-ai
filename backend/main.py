import json

from fastapi import FastAPI

from backend import config
from backend.api import documents, evaluation, query
from backend.database import db
from backend.services.chunker import chunk_document

app = FastAPI(title="Groundtruth AI")
for module in (documents, query, evaluation):
    app.include_router(module.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/stats")
def stats():
    index_chunks = 0
    for d in config.PROCESSED_DIR.glob("*.json"):
        document = json.loads(d.read_text(encoding="utf-8"))
        index_chunks += len(chunk_document(
            document, config.CHUNK_SIZE, config.CHUNK_OVERLAP))
    return {"documents": len(db.list_documents()), "chunks": index_chunks,
            "runs": len(db.list_runs()), "queries": db.query_stats(),
            "embedding_model": config.EMBED_MODEL,
            "llm_model": config.OLLAMA_MODEL or "not configured",
            "s3": bool(config.S3_BUCKET)}
