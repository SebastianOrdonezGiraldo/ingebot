from __future__ import annotations

from dataclasses import dataclass, field
import re
import unicodedata


@dataclass
class ConversationContext:
    session_id: str
    current_node_id: str
    topic: str | None = None
    last_question: str | None = None
    data: dict[str, str] = field(default_factory=dict)

    def reset(self, root_id: str) -> None:
        """Reinicia el estado de conversacion al nodo raiz."""
        self.current_node_id = root_id
        self.topic = None
        self.last_question = None
        self.data.clear()

    def set_topic_from_text(self, user_text: str) -> None:
        """Actualiza topic si el texto contiene una etiqueta de macrotema."""
        text = self._normalize_text(user_text)
        tokens = set(text.split())

        if "academico" in tokens:
            self.topic = "ACADEMICO"
            return

        if "tramites" in tokens or "tramite" in tokens:
            self.topic = "TRAMITES"
            return

        if "ti" in tokens:
            self.topic = "TI"

    def _normalize_text(self, text: str) -> str:
        text = (text or "").lower().strip()
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if not unicodedata.combining(ch))
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text
