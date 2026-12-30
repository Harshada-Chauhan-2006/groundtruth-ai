"""Split page text into overlapping pieces (chunks). Pages are never mixed."""


def split_text(text: str, size: int, overlap: int) -> list[str]:
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("Need size > 0 and 0 <= overlap < size")
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):  # try not to cut a word in half
            space = text.rfind(" ", start + overlap + 1, end)
            if space != -1:
                end = space
        chunks.append(text[start:end].strip())
        if end == len(text):
            break
        start = end - overlap
    return [c for c in chunks if c]


def chunk_document(document: dict, size: int, overlap: int) -> list[dict]:
    chunks = []
    for page in document["pages"]:
        for i, text in enumerate(split_text(page["text"], size, overlap)):
            chunks.append({
                "chunk_id": f"{document['document_id']}-p{page['page_number']}-{i}",
                "document_id": document["document_id"],
                "document": document["name"],
                "page": page["page_number"],
                "uploaded_at": document["uploaded_at"],
                "text": text,
            })
    return chunks
