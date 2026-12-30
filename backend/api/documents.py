import tempfile
from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile

from backend.database import db
from backend.services import app_service
from backend.services.document_processor import MAX_SIZE_MB, DocumentError

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", status_code=201)
def upload(file: UploadFile):
    name = Path((file.filename or "").replace("\\", "/")).name
    if not name:
        raise HTTPException(422, "The file needs a name")
    data = file.file.read(MAX_SIZE_MB * 1024 * 1024 + 1)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / name
        path.write_bytes(data)
        try:
            return asdict(app_service.add_document(path))
        except DocumentError as error:
            raise HTTPException(422, str(error)) from error


@router.get("")
def list_all():
    return db.list_documents()


@router.delete("/{document_id}", status_code=204)
def delete(document_id: str):
    if not app_service.delete_document(document_id):
        raise HTTPException(404, "Document not found")
