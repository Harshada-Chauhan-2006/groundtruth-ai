"""Usage: python process_pdf.py "C:\\path\\to\\file.pdf" """
import sys
from pathlib import Path

from backend.services.document_processor import DocumentError, process_document


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit('Usage: python process_pdf.py "path to file.pdf"')
    try:
        document = process_document(Path(sys.argv[1]))
    except DocumentError as error:
        sys.exit(f"ERROR: {error}")

    print(f"Processed: {document.name}")
    print(f"Document ID: {document.document_id}")
    print(f"Pages: {len(document.pages)}")
    if document.empty_pages:
        print(f"WARNING: no text on pages {document.empty_pages}")
    first = next(page for page in document.pages if page.text)
    preview = first.text[:300].encode("ascii", "replace").decode()
    print(f"\nPreview of page {first.page_number}:\n{preview}")


if __name__ == "__main__":
    main()
