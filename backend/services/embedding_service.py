"""Turn text into vectors (lists of numbers that represent meaning)."""
import numpy as np


class Embedder:
    def __init__(self, model_name: str):
        self.name = model_name
        self._model = None

    def encode(self, texts: list[str]) -> np.ndarray:
        if self._model is None:  # load once, only when first needed
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.name)
        vectors = self._model.encode(texts, normalize_embeddings=True)
        return np.asarray(vectors, dtype="float32")


class Reranker:
    """A slower, more careful model that re-sorts the best candidates."""

    def __init__(self, model_name: str):
        self.name = model_name
        self._model = None

    def scores(self, question: str, texts: list[str]) -> list[float]:
        if self._model is None:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(self.name)
        return [float(s) for s in self._model.predict([(question, t) for t in texts])]
