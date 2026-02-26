from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.ai.gemini_client import GeminiClient
from app.core.conversation_context import ConversationContext
from app.core.keyword_router import KeywordRouter, build_default_mapping
from app.core.tree_engine import TreeEngine
from app.core.tree_repository import TreeRepository


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    links: list[str] = Field(default_factory=list)
    handoff: str | None = None
    useRag: bool = False
    debug: dict | None = None


router = APIRouter()
SESSIONS: dict[str, ConversationContext] = {}
RETRIEVER = None

# Carga unica del arbol al iniciar el modulo.
_TREE_PATH = Path(__file__).resolve().parents[2] / "data" / "tree.json"
_ROOT_ID, _NODES_BY_ID = TreeRepository(str(_TREE_PATH)).load()
ENGINE = TreeEngine(
    root_id=_ROOT_ID,
    nodes_by_id=_NODES_BY_ID,
    keyword_router=KeywordRouter(build_default_mapping()),
)
_GEMINI: GeminiClient | None = None
_GEMINI_CONFIG_ERROR = False

try:
    _GEMINI = GeminiClient()
except RuntimeError:
    _GEMINI_CONFIG_ERROR = True


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, debug: bool = Query(default=False)) -> ChatResponse:
    session_id = request.session_id

    if not session_id or session_id not in SESSIONS:
        session_id = str(uuid4())
        SESSIONS[session_id] = ENGINE.start_context(session_id)

    ctx = SESSIONS[session_id]
    result = ENGINE.handle_message(request.message, ctx)
    use_rag = bool(result.get("useRag", False))

    evidence: list[dict] = []
    final_reply = str(result.get("reply", ""))
    if RETRIEVER is not None:
        evidence = RETRIEVER.retrieve(
            query=request.message,
            top_k=4,
            topic=ctx.topic,
        )
        if not evidence:
            # Fallback: buscar sin filtro de tema para no perder evidencia util.
            evidence = RETRIEVER.retrieve(
                query=request.message,
                top_k=4,
                topic=None,
            )

    avg_score = (
        sum(float(item.get("score", 0.0)) for item in evidence) / len(evidence)
        if evidence
        else 0.0
    )

    # Modo conversacional: si Gemini esta disponible, intentar responder siempre
    # usando evidencia primero; cuando sea insuficiente, que haga repregunta guiada.
    if _GEMINI_CONFIG_ERROR or _GEMINI is None:
        if use_rag:
            final_reply = "Gemini no está configurado (falta GEMINI_API_KEY)."
    else:
        if evidence and avg_score >= 0.12:
            final_reply = _GEMINI.generate_answer(
                question=request.message,
                evidence=evidence,
            )
        elif use_rag or request.message.strip():
            final_reply = _GEMINI.generate_answer(
                question=request.message,
                evidence=evidence,
            )

    debug_payload = result.get("debug") if debug else None
    if debug and use_rag:
        if not isinstance(debug_payload, dict):
            debug_payload = {}
        debug_payload["evidence"] = evidence

    return ChatResponse(
        session_id=session_id,
        reply=final_reply,
        links=list(result.get("links", [])),
        handoff=result.get("handoff"),
        useRag=use_rag,
        debug=debug_payload,
    )
