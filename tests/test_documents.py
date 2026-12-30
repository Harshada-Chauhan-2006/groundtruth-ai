import pymupdf
import pytest

from backend.services.document_processor import (
    DocumentError,
    clean_text,
    process_document,
    validate_file,
)


def make_pdf(path, page_texts):
    pdf = pymupdf.open()
    for text in page_texts:
        page = pdf.new_page()
        if text:
            page.insert_text((72, 72), text)
    pdf.save(path)
    pdf.close()
    return path


def run(tmp_path, source):
    return process_document(source, tmp_path / "up", tmp_path / "out")


def test_text_and_page_numbers_are_kept(tmp_path):
    source = make_pdf(tmp_path / "a.pdf", ["First page", "", "Third page"])
    document = run(tmp_path, source)
    assert [p.page_number for p in document.pages] == [1, 2, 3]
    assert document.pages[2].text == "Third page"
    assert document.empty_pages == [2]
    assert (tmp_path / "out" / f"{document.document_id}.json").exists()


def test_clean_text():
    assert clean_text("  a   b \n\n\n\n c ") == "a b\n\nc"


@pytest.mark.parametrize(
    "name, content, message",
    [
        ("notes.txt", b"hello", "Only PDF"),
        ("empty.pdf", b"", "empty"),
        ("fake.pdf", b"hello", "not a real PDF"),
        ("broken.pdf", b"%PDF-1.7\ngarbage", "PDF"),
    ],
)
def test_bad_files_are_rejected(tmp_path, name, content, message):
    source = tmp_path / name
    source.write_bytes(content)
    with pytest.raises(DocumentError, match=message):
        run(tmp_path, source)
    assert not (tmp_path / "up").exists()


def test_blank_pdf_is_rejected(tmp_path):
    source = make_pdf(tmp_path / "blank.pdf", [""])
    with pytest.raises(DocumentError, match="No text"):
        run(tmp_path, source)


def test_large_file_is_rejected(tmp_path):
    source = make_pdf(tmp_path / "a.pdf", ["text"])
    with pytest.raises(DocumentError, match="larger"):
        validate_file(source, max_size_mb=0.0001)


def test_missing_file_is_rejected(tmp_path):
    with pytest.raises(DocumentError, match="not found"):
        run(tmp_path, tmp_path / "nope.pdf")
