from __future__ import annotations

from pathlib import Path


def read_documents_from_dir(doc_dir: str) -> list[tuple[str, str]]:
    """Lee archivos .md y retorna (filename, text)."""
    base = Path(doc_dir)
    if not base.exists() or not base.is_dir():
        return []

    docs: list[tuple[str, str]] = []
    for path in sorted(base.glob("*.md")):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = path.read_text(encoding="latin-1")
        docs.append((path.name, text))
    return docs


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    """Chunking simple por caracteres con overlap."""
    text = (text or "").strip()
    if not text:
        return []

    if chunk_size <= 0:
        chunk_size = 800
    if overlap < 0:
        overlap = 0
    if overlap >= chunk_size:
        overlap = max(0, chunk_size // 4)

    chunks: list[str] = []
    step = chunk_size - overlap
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start += step

    return chunks


def guess_topic_from_filename(filename: str) -> str | None:
    name = (filename or "").strip().lower()
    stem = Path(name).stem

    if stem.startswith("academico") or stem.startswith("materias"):
        return "ACADEMICO"
    if stem.startswith("tramites") or stem.startswith("matricula") or stem.startswith(
        "certificado"
    ) or stem.startswith("retiro"):
        return "TRAMITES"
    if stem.startswith("ti") or stem.startswith("correo") or stem.startswith(
        "wifi"
    ) or stem.startswith("lms"):
        return "TI"
    return None


class Retriever:
    def __init__(self, store, embedder, doc_dir: str = "data/documents"):
        self.store = store
        self.embedder = embedder
        self.doc_dir = doc_dir

    def index_if_needed(self) -> None:
        """Indexa documentos si la coleccion esta vacia."""
        if self.store.count() > 0:
            return

        docs = read_documents_from_dir(self.doc_dir)
        if not docs:
            return

        ids: list[str] = []
        documents: list[str] = []
        embeddings: list[list[float]] = []
        metadatas: list[dict] = []

        for filename, text in docs:
            topic = guess_topic_from_filename(filename)
            chunks = chunk_text(text)
            if not chunks:
                continue

            chunk_embeddings = self.embedder.embed_texts(chunks)
            for i, (chunk, emb) in enumerate(zip(chunks, chunk_embeddings)):
                ids.append(f"{filename}::chunk::{i}")
                documents.append(chunk)
                embeddings.append(emb)
                metadatas.append(
                    {
                        "source": filename,
                        "topic": topic,
                        "chunk_index": i,
                    }
                )

        if not ids:
            return

        self.store.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def retrieve(self, query: str, top_k: int = 4, topic: str | None = None) -> list[dict]:
        """Recupera evidencia similar desde Chroma."""
        query = (query or "").strip()
        if not query:
            return []

        query_embedding = self.embedder.embed_query(query)
        where = {"topic": topic} if topic is not None else None
        result = self.store.query(query_embedding=query_embedding, n_results=top_k, where=where)

        docs = (result.get("documents") or [[]])[0]
        metas = (result.get("metadatas") or [[]])[0]
        dists = (result.get("distances") or [[]])[0]

        items: list[dict] = []
        for i, text in enumerate(docs):
            meta = metas[i] if i < len(metas) and isinstance(metas[i], dict) else {}
            distance = dists[i] if i < len(dists) else None
            score = 1.0 / (1.0 + float(distance)) if distance is not None else 0.0

            items.append(
                {
                    "text": text,
                    "source": meta.get("source"),
                    "topic": meta.get("topic"),
                    "score": score,
                }
            )

        return items
