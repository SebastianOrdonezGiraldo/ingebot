from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class DecisionNode:
    id: str
    type: str
    text: str
    rule: str
    yes: str
    no: str


@dataclass
class AnswerNode:
    id: str
    type: str
    text: str
    links: list[str] = field(default_factory=list)
    handoff: str | None = None
    useRag: bool = False


class TreeRepository:
    def __init__(self, path: str):
        self.path = path

    def load(self) -> tuple[str, dict[str, object]]:
        """Carga el arbol y valida su estructura basica."""
        raw = self._read_json()

        root_id = raw.get("rootId")
        nodes_raw = raw.get("nodes")

        if not isinstance(root_id, str) or not root_id.strip():
            raise ValueError("Invalid tree: 'rootId' must be a non-empty string")
        if not isinstance(nodes_raw, list):
            raise ValueError("Invalid tree: 'nodes' must be a list")

        nodes_by_id: dict[str, object] = {}

        for i, node_raw in enumerate(nodes_raw):
            if not isinstance(node_raw, dict):
                raise ValueError(f"Invalid tree: node at index {i} is not an object")

            node_id = node_raw.get("id")
            if not isinstance(node_id, str) or not node_id.strip():
                raise ValueError(f"Invalid tree: node at index {i} has invalid 'id'")
            if node_id in nodes_by_id:
                raise ValueError(f"Invalid tree: duplicate node id '{node_id}'")

            node_type = node_raw.get("type")
            if node_type not in {"decision", "answer"}:
                raise ValueError(
                    f"Invalid tree: node '{node_id}' has invalid type '{node_type}'"
                )

            if node_type == "decision":
                node = self._build_decision(node_raw)
            else:
                node = self._build_answer(node_raw)

            nodes_by_id[node_id] = node

        if root_id not in nodes_by_id:
            raise ValueError(f"Invalid tree: rootId '{root_id}' is not present in nodes")

        for node in nodes_by_id.values():
            if isinstance(node, DecisionNode):
                if node.yes not in nodes_by_id:
                    raise ValueError(
                        f"Invalid tree: decision '{node.id}' yes='{node.yes}' does not exist"
                    )
                if node.no not in nodes_by_id:
                    raise ValueError(
                        f"Invalid tree: decision '{node.id}' no='{node.no}' does not exist"
                    )

        self._validate_no_cycles(nodes_by_id)
        return root_id, nodes_by_id

    def _read_json(self) -> dict:
        try:
            with open(self.path, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
        except FileNotFoundError as exc:
            raise ValueError(f"Tree file not found: {self.path}") from exc
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in tree file '{self.path}': {exc.msg}") from exc

        if not isinstance(data, dict):
            raise ValueError("Invalid tree: root JSON must be an object")
        return data

    def _build_decision(self, raw: dict) -> DecisionNode:
        required = ("id", "type", "text", "rule", "yes", "no")
        for key in required:
            if key not in raw:
                raise ValueError(f"Invalid tree: decision node missing '{key}'")

        node_id = self._require_str(raw, "id", "decision")
        text = self._require_str(raw, "text", f"decision '{node_id}'")
        rule = self._require_str(raw, "rule", f"decision '{node_id}'")
        yes = self._require_str(raw, "yes", f"decision '{node_id}'")
        no = self._require_str(raw, "no", f"decision '{node_id}'")

        return DecisionNode(
            id=node_id,
            type="decision",
            text=text,
            rule=rule,
            yes=yes,
            no=no,
        )

    def _build_answer(self, raw: dict) -> AnswerNode:
        node_id = self._require_str(raw, "id", "answer")
        text = self._require_str(raw, "text", f"answer '{node_id}'")

        links_raw = raw.get("links", [])
        if links_raw is None:
            links_raw = []
        if not isinstance(links_raw, list) or not all(isinstance(x, str) for x in links_raw):
            raise ValueError(
                f"Invalid tree: answer '{node_id}' has invalid 'links' (must be list[str])"
            )

        handoff_raw = raw.get("handoff", None)
        if handoff_raw is not None and not isinstance(handoff_raw, str):
            raise ValueError(
                f"Invalid tree: answer '{node_id}' has invalid 'handoff' (must be str|null)"
            )

        use_rag_raw = raw.get("useRag", False)
        if not isinstance(use_rag_raw, bool):
            raise ValueError(
                f"Invalid tree: answer '{node_id}' has invalid 'useRag' (must be bool)"
            )

        return AnswerNode(
            id=node_id,
            type="answer",
            text=text,
            links=links_raw,
            handoff=handoff_raw,
            useRag=use_rag_raw,
        )

    def _require_str(self, raw: dict, key: str, where: str) -> str:
        value = raw.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Invalid tree: {where} has invalid '{key}'")
        return value

    def _validate_no_cycles(self, nodes_by_id: dict[str, object]) -> None:
        """Valida que el grafo de decisiones no tenga ciclos."""
        state: dict[str, int] = {}

        def dfs(node_id: str) -> None:
            mark = state.get(node_id, 0)
            if mark == 1:
                raise ValueError(f"Invalid tree: cycle detected at node '{node_id}'")
            if mark == 2:
                return

            state[node_id] = 1
            node = nodes_by_id[node_id]
            if isinstance(node, DecisionNode):
                dfs(node.yes)
                dfs(node.no)
            state[node_id] = 2

        for node_id in nodes_by_id:
            if state.get(node_id, 0) == 0:
                dfs(node_id)
