from __future__ import annotations

from sentence_transformers import SentenceTransformer


class EmbeddingModel:
    """Wrapper simple para generar embeddings con sentence-transformers."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        # El modelo se carga una sola vez por instancia.
        self.model = SentenceTransformer(model_name)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        # Limpieza basica para evitar entradas vacias con espacios.
        normalized = [(t or "").strip() for t in texts]
        vectors = self.model.encode(normalized, convert_to_numpy=True)
        return vectors.tolist()

    def embed_query(self, text: str) -> list[float]:
        normalized = (text or "").strip()
        vector = self.model.encode(normalized, convert_to_numpy=True)
        return vector.tolist()
