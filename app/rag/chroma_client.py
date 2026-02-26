from __future__ import annotations

import chromadb


class ChromaStore:
    """Cliente simple para ChromaDB con persistencia local."""

    def __init__(
        self,
        persist_dir: str = "data/vector_db",
        collection_name: str = "ingebot_docs",
    ):
        self.persist_dir = persist_dir
        self.collection_name = collection_name
        self.client = chromadb.PersistentClient(path=self.persist_dir)
        self.collection = self.get_or_create_collection()

    def get_or_create_collection(self):
        return self.client.get_or_create_collection(name=self.collection_name)

    def count(self) -> int:
        return self.collection.count()

    def upsert(
        self,
        ids: list[str],
        documents: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict],
    ):
        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def query(
        self,
        query_embedding: list[float],
        n_results: int = 4,
        where: dict | None = None,
    ) -> dict:
        kwargs = {
            "query_embeddings": [query_embedding],
            "n_results": n_results,
        }
        if where is not None:
            kwargs["where"] = where

        return self.collection.query(**kwargs)
