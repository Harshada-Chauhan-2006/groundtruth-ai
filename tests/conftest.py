import hashlib

import numpy as np
import pytest

from backend import config


class FakeEmbedder:
    """Word-count vectors: tests run without downloading a model."""
    name = "fake"

    def encode(self, texts):
        out = np.zeros((len(texts), 256), dtype="float32")
        for row, text in enumerate(texts):
            for word in text.lower().split():
                out[row, int(hashlib.md5(word.encode()).hexdigest(), 16) % 256] += 1
        return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    from backend.services import app_service

    for name, value in {
        "UPLOAD_DIR": tmp_path / "up", "PROCESSED_DIR": tmp_path / "out",
        "DB_PATH": tmp_path / "db.sqlite", "VECTOR_DIR": tmp_path / "vec",
        "GOLDEN_PATH": tmp_path / "golden.json", "S3_BUCKET": "", "OLLAMA_MODEL": "",
    }.items():
        monkeypatch.setattr(config, name, value)
    monkeypatch.setattr(app_service, "get_embedder", lambda *a: FakeEmbedder())
