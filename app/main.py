from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from starlette.staticfiles import StaticFiles

from app.api import chat_routes
from app.core.rule_evaluator import RuleEvaluator
from app.core.keyword_router import KeywordRouter, build_default_mapping
from app.core.tree_engine import TreeEngine
from app.core.tree_repository import TreeRepository
from app.rag.chroma_client import ChromaStore
from app.rag.embedding_model import EmbeddingModel
from app.rag.retriever import Retriever


app = FastAPI(title="IngeBot API")

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = BASE_DIR / "data" / "tree.json"
FRONTEND_DIR = BASE_DIR / "frontend"
INDEX_PATH = FRONTEND_DIR / "index.html"

# Instancias globales de RAG (sin Gemini por ahora).
embedder = EmbeddingModel()
store = ChromaStore(persist_dir="data/vector_db", collection_name="ingebot_docs")
retriever = Retriever(store, embedder, doc_dir="data/documents")
keyword_router = KeywordRouter(build_default_mapping())


@app.on_event("startup")
def startup_event() -> None:
    # Forma simple: compartir engine por variable global en chat_routes.
    root_id, nodes_by_id = TreeRepository(str(DATA_PATH)).load()
    evaluator = RuleEvaluator()
    chat_routes.ENGINE = TreeEngine(
        root_id=root_id,
        nodes_by_id=nodes_by_id,
        rule_evaluator=evaluator,
        keyword_router=keyword_router,
    )
    chat_routes.RETRIEVER = retriever
    retriever.index_if_needed()


app.include_router(chat_routes.router)

app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def index() -> FileResponse:
    return FileResponse(str(INDEX_PATH))
