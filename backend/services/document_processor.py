"""Validate a PDF, extract its text page by page, and save the result."""
import hashlib
import json
import re
import shutil
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import pymupdf

MAX_SIZE_MB = 20


class DocumentError(Exception):
    """A problem with a document, with a message the user can understand."""


@dataclass
class PageText:
    page_number: int  # starts at 1, like a PDF viewer
    text: str


@dataclass
class ProcessedDocument:
    document_id: str
    name: str
    size_bytes: int
    uploaded_at: str
    pages: list[PageText]
    empty_pages: list[int]


def validate_file(path: Path, max_size_mb: float = MAX_SIZE_MB) -> None:
    """Cheap checks that run before we try to read the PDF."""
    if not path.is_file():
        raise DocumentError(f"File not found: {path}")
    if path.suffix.lower() != ".pdf":
        raise DocumentError("Only PDF files are supported")
    size = path.stat().st_size
    if size == 0:
        raise DocumentError("The file is empty")
    if size > max_size_mb * 1024 * 1024:
        raise DocumentError(f"The file is larger than {max_size_mb} MB")
    with path.open("rb") as file:
        if b"%PDF-" not in file.read(1024):
            raise DocumentError("This is not a real PDF file")


def clean_text(text: str) -> str:
    """Remove extra spaces and blank lines, but keep paragraph breaks."""
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def extract_pages(path: Path) -> list[PageText]:
    try:
        with pymupdf.open(path, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise DocumentError("The PDF is password protected")
            if pdf.page_count == 0:
                raise DocumentError("The PDF has no pages or is corrupted")
            pages = [
                PageText(number, clean_text(page.get_text()))
                for number, page in enumerate(pdf, start=1)
            ]
    except DocumentError:
        raise
    except Exception as error:
        raise DocumentError(f"Could not read the PDF: {error}") from error

    if not any(page.text for page in pages):
        raise DocumentError("No text found. It may be a scanned or blank PDF")
    return pages


def process_document(
    source: Path,
    upload_dir: Path = Path("data/uploads"),
    processed_dir: Path = Path("data/processed"),
) -> ProcessedDocument:
    """Run all steps. Nothing is saved if any check fails."""
    validate_file(source)
    pages = extract_pages(source)

    # The ID comes from the file contents, so the same file gets the same ID.
    document_id = hashlib.sha256(source.read_bytes()).hexdigest()[:16]
    document = ProcessedDocument(
        document_id=document_id,
        name=source.name,
        size_bytes=source.stat().st_size,
        uploaded_at=datetime.now(timezone.utc).isoformat(),
        pages=pages,
        empty_pages=[page.page_number for page in pages if not page.text],
    )

    upload_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, upload_dir / f"{document_id}.pdf")
    (processed_dir / f"{document_id}.json").write_text(
        json.dumps(asdict(document), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return document
