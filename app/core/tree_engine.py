from __future__ import annotations

import re
import unicodedata

from app.core.conversation_context import ConversationContext
from app.core.keyword_router import KeywordRouter
from app.core.rule_evaluator import RuleEvaluator
from app.core.tree_repository import AnswerNode, DecisionNode


class TreeEngine:
    KEYWORD_JUMP_NODES = {"d_root", "d_macro_proc", "d_macro_ti"}

    MENU_REPLY = (
        "Menú: Académico | Trámites | Soporte TI. "
        "Escribe una opción o describe tu consulta."
    )

    def __init__(
        self,
        root_id: str,
        nodes_by_id: dict,
        rule_evaluator: RuleEvaluator | None = None,
        keyword_router: KeywordRouter | None = None,
    ):
        self.root_id = root_id
        self.nodes_by_id = nodes_by_id
        self.rule_evaluator = rule_evaluator or RuleEvaluator()
        self.keyword_router = keyword_router
        self.max_steps = 25

    def start_context(self, session_id: str) -> ConversationContext:
        return ConversationContext(session_id=session_id, current_node_id=self.root_id)

    def handle_message(self, user_text: str, ctx: ConversationContext) -> dict:
        command = self._extract_command(user_text)
        if command in {"/start", "/menu"}:
            ctx.reset(self.root_id)
            return {
                "reply": self.MENU_REPLY,
                "links": [],
                "useRag": False,
                "debug": {"visited": [self.root_id], "finalNode": self.root_id},
            }

        # Permite fijar macrotema por texto directo del usuario.
        ctx.set_topic_from_text(user_text)

        visited: list[str] = []
        keyword_jump: str | None = None
        steps = 0

        can_jump_from_keyword = (
            ctx.current_node_id == self.root_id
            or ctx.current_node_id in self.KEYWORD_JUMP_NODES
        )
        if self.keyword_router is not None and can_jump_from_keyword:
            matched_node_id = self.keyword_router.match(user_text)
            if matched_node_id:
                keyword_jump = matched_node_id
                ctx.current_node_id = matched_node_id
                jumped_node = self.nodes_by_id.get(matched_node_id)
                if isinstance(jumped_node, AnswerNode):
                    visited.append(jumped_node.id)
                    ctx.current_node_id = self.root_id
                    result = {
                        "reply": jumped_node.text,
                        "links": list(jumped_node.links),
                        "useRag": bool(jumped_node.useRag),
                        "debug": {
                            "visited": visited,
                            "finalNode": jumped_node.id,
                            "keywordJump": keyword_jump,
                        },
                    }
                    if jumped_node.handoff:
                        result["handoff"] = jumped_node.handoff
                    return result

        while steps < self.max_steps:
            node = self.nodes_by_id.get(ctx.current_node_id)
            if node is None:
                ctx.reset(self.root_id)
                return {
                    "reply": "Ocurrió un problema al navegar el árbol. Reinicié el menú.",
                    "links": [],
                    "useRag": False,
                    "debug": {
                        "visited": visited,
                        "finalNode": self.root_id,
                        "keywordJump": keyword_jump,
                    },
                }

            visited.append(node.id)

            if isinstance(node, AnswerNode):
                ctx.current_node_id = self.root_id
                result = {
                    "reply": node.text,
                    "links": list(node.links),
                    "useRag": bool(node.useRag),
                    "debug": {
                        "visited": visited,
                        "finalNode": node.id,
                        "keywordJump": keyword_jump,
                    },
                }
                if node.handoff:
                    result["handoff"] = node.handoff
                return result

            if not isinstance(node, DecisionNode):
                ctx.reset(self.root_id)
                return {
                    "reply": "Encontré un nodo inválido en el árbol. Reinicié el menú.",
                    "links": [],
                    "useRag": False,
                    "debug": {
                        "visited": visited,
                        "finalNode": self.root_id,
                        "keywordJump": keyword_jump,
                    },
                }

            ctx.last_question = node.text
            context_dict = {"topic": ctx.topic, "last_question": ctx.last_question}
            rule_ok = self.rule_evaluator.eval(node.rule, user_text, context_dict)

            next_id = node.yes if rule_ok else node.no
            ctx.current_node_id = next_id
            steps += 1

        ctx.reset(self.root_id)
        return {
            "reply": "No pude resolver tu consulta en este momento. Reinicié el menú para continuar.",
            "links": [],
            "useRag": False,
            "debug": {
                "visited": visited,
                "finalNode": self.root_id,
                "keywordJump": keyword_jump,
            },
        }

    def _extract_command(self, text: str) -> str:
        normalized = self._normalize_text(text or "")
        if not normalized.startswith("/"):
            return ""
        return normalized.split()[0]

    def _normalize_text(self, text: str) -> str:
        text = (text or "").lower().strip()
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if not unicodedata.combining(ch))
        text = re.sub(r"[^a-z0-9/\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text
