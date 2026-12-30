import pymupdf
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def pdf_bytes(text):
    pdf = pymupdf.open()
    pdf.new_page().insert_text((72, 72), text)
    return pdf.tobytes()


def test_full_flow(isolated):
    reply = client.post("/documents", files={"file": ("a.pdf", pdf_bytes("cats drink milk"))})
    assert reply.status_code == 201
    document_id = reply.json()["document_id"]
    found = client.post("/retrieve", json={"question": "cats milk"}).json()["passages"]
    assert found[0]["page"] == 1
    assert client.post("/ask", json={"question": "cats milk"}).status_code == 503
    example = {"question": "cats milk", "category": "c", "expected_answer": "milk",
               "relevant": [{"document": "a.pdf", "page": 1, "text": "drink milk"}],
               "verified": True}
    assert client.post("/dataset", json=example).status_code == 201
    assert client.post("/runs", json={}).json()["recall"] == 1
    assert len(client.get("/runs").json()) == 1
    assert client.get("/stats").json()["chunks"] == 1
    assert client.delete(f"/documents/{document_id}").status_code == 204
    assert client.delete(f"/documents/{document_id}").status_code == 404


def test_invalid_upload_and_settings(isolated):
    assert client.post("/documents", files={"file": ("a.txt", b"x")}).status_code == 422
    assert client.post("/runs", json={"chunk_size": 100, "overlap": 100}).status_code == 422
    assert client.post("/runs", json={}).status_code == 422
