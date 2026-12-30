"""Check that Python, the virtual environment and PyMuPDF work."""
import sys

import pymupdf


def make_and_read_pdf(message: str) -> str:
    """Create a one-page PDF in memory, then extract its text."""
    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_text((72, 72), message)
    pdf_bytes = pdf.tobytes()
    pdf.close()

    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as check:
        return check[0].get_text().strip()


def main() -> None:
    if sys.version_info[:2] != (3, 12):
        sys.exit(f"Need Python 3.12, found {sys.version.split()[0]}")
    if sys.prefix == sys.base_prefix:
        sys.exit("Virtual environment is not active")

    print("Python:", sys.version.split()[0])
    print(make_and_read_pdf("Groundtruth AI setup OK"))


if __name__ == "__main__":
    main()
